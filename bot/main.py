import asyncio
import logging
import os
import shutil
from collections import defaultdict
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import FSInputFile, KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove
from dotenv import load_dotenv

from report.brand import load_brand
from report.pdf import build_pdf

from . import flow

WORK_DIR = Path("out/bot")
MAX_FILE = 20 * 1024 * 1024
HELLO = ("Привет! Собираю фотоотчёт для клиента в один PDF: объект, этап, фото до и после, комментарий.\n\n"
         "/new - новый отчёт\n/cancel - отменить текущий")

dp = Dispatcher()
drafts: dict[int, flow.Draft] = {}
# альбом приходит пачкой апдейтов, которые идут параллельно. Замок держит порядок: первое фото - до, второе - после
locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
brand = None


def keyboard(buttons):
    if not buttons:
        return ReplyKeyboardRemove()
    rows = [[KeyboardButton(text=b)] for b in buttons]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def chat_dir(chat_id):
    return WORK_DIR / str(chat_id)


def clean(chat_id):
    shutil.rmtree(chat_dir(chat_id), ignore_errors=True)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(HELLO, reply_markup=ReplyKeyboardRemove())


@dp.message(Command("new"))
async def cmd_new(message: Message):
    clean(message.chat.id)
    draft, reply = flow.start()
    drafts[message.chat.id] = draft
    await message.answer(reply.text, reply_markup=keyboard(reply.buttons))


@dp.message(Command("cancel"))
async def cmd_cancel(message: Message):
    drafts.pop(message.chat.id, None)
    clean(message.chat.id)
    await message.answer("Отменил. Новый отчёт - /new", reply_markup=ReplyKeyboardRemove())


@dp.message(F.photo | F.document.mime_type.startswith("image/"))
async def on_photo(message: Message, bot: Bot):
    async with locks[message.chat.id]:
        await _on_photo(message, bot)


async def _on_photo(message: Message, bot: Bot):
    draft = drafts.get(message.chat.id)
    if draft is None:
        await message.answer("Сначала начни отчёт: /new")
        return
    # фото файлом приходит без сжатия, бывает и так удобнее
    file = message.photo[-1] if message.photo else message.document
    if file.file_size and file.file_size > MAX_FILE:
        await message.answer("Файл больше 20 МБ, телеграм такой боту не отдаст. Пришли обычным фото")
        return
    folder = chat_dir(message.chat.id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{message.message_id}.img"
    await bot.download(file, destination=path)
    await process(message, flow.handle_photo(draft, str(path)))


@dp.message(F.text)
async def on_text(message: Message):
    async with locks[message.chat.id]:
        draft = drafts.get(message.chat.id)
        if draft is None:
            await message.answer(HELLO)
            return
        await process(message, flow.handle_text(draft, message.text))


async def process(message: Message, reply: flow.Reply):
    await message.answer(reply.text, reply_markup=keyboard(reply.buttons))
    if not reply.build:
        return
    chat_id = message.chat.id
    draft = drafts[chat_id]
    report = draft.to_report()
    pdf_path = chat_dir(chat_id) / "otchet.pdf"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        await asyncio.to_thread(build_pdf, report, brand, str(pdf_path))
        await message.answer_document(FSInputFile(pdf_path, filename=flow.filename(report)),
                                      caption="Готово, можно пересылать клиенту. Новый отчёт - /new")
    except Exception:
        logging.exception("не собрался pdf")
        # черновик не выкидываю, чтобы не собирать фото заново
        draft.step = flow.Step.COMMENT
        await message.answer("Не получилось собрать PDF( Пришли комментарий ещё раз, попробую снова. "
                             "Или /cancel", reply_markup=keyboard([flow.SKIP]))
        return
    drafts.pop(chat_id, None)
    clean(chat_id)


async def main():
    global brand
    load_dotenv()
    logging.basicConfig(level=logging.INFO)
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("нет BOT_TOKEN, скопируй .env.example в .env и впиши токен")
    brand = load_brand(os.getenv("BRAND_FILE", "brand.json"))
    bot = Bot(token)
    await dp.start_polling(bot)

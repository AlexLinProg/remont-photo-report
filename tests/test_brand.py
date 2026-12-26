import json

import pytest

from report.brand import BrandError, load_brand


def write(tmp_path, data):
    path = tmp_path / "brand.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_example_loads():
    brand = load_brand("brand.example.json")
    assert brand.name
    assert brand.logo is None


def test_logo_relative_to_file(tmp_path):
    (tmp_path / "logo.png").write_bytes(b"x")
    brand = load_brand(write(tmp_path, {"name": "Б", "logo": "logo.png"}))
    assert brand.logo == str(tmp_path / "logo.png")


@pytest.mark.parametrize("data, text", [
    ({"name": ""}, "название"),
    ({"name": "Б", "color": "синий"}, "цвет"),
    ({"name": "Б", "logo": "nope.png"}, "логотип"),
])
def test_bad_brand(tmp_path, data, text):
    with pytest.raises(BrandError, match=text):
        load_brand(write(tmp_path, data))


def test_no_file(tmp_path):
    with pytest.raises(BrandError, match="brand.example.json"):
        load_brand(tmp_path / "brand.json")


def test_broken_json(tmp_path):
    path = tmp_path / "brand.json"
    path.write_text("{name: ", encoding="utf-8")
    with pytest.raises(BrandError, match="json"):
        load_brand(path)

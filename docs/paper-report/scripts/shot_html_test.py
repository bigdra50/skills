"""shot_html.py の仕様のうち、スマホの幅での検査。ブラウザーが要るので、playwright が無ければ飛ばす。

実行: uv run --with pytest --with playwright --with pillow pytest docs/paper-report/scripts/shot_html_test.py
"""

from __future__ import annotations

import pytest

pytest.importorskip("playwright")
pytest.importorskip("PIL")

from shot_html import main

PAGE = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{margin:0}{extra}</style></head><body><p>{body}</p></body></html>"""
URL = "https://example.com/" + "a" * 80


def run(tmp_path, body: str, extra: str = "") -> tuple[int, str]:
    page = tmp_path / "index.html"
    page.write_text(PAGE.replace("{extra}", extra).replace("{body}", body), encoding="utf-8")
    code = main(["shot_html.py", str(page), str(tmp_path / "shots")])
    return code, ""


def test_unbreakable_word_wider_than_a_phone_fails(tmp_path, capsys):
    code, _ = run(tmp_path, URL)
    out = capsys.readouterr().out
    assert code == 1
    assert "aaaa" in out


def test_wrapping_word_passes_and_writes_phone_slices(tmp_path, capsys):
    code, _ = run(tmp_path, URL, "p{overflow-wrap:anywhere}")
    assert code == 0, capsys.readouterr().out
    assert (tmp_path / "shots" / "phone-01.png").exists()


TWO_COL = """<!DOCTYPE html><html><head><style>body{margin:0}.measure{columns:2;column-gap:40px;max-width:1000px}
h2{column-span:all}</style></head><body><div class="measure"><h2>1</h2>{body}</div></body></html>"""


def test_table_wider_than_its_column_fails(tmp_path, capsys):
    page = tmp_path / "index.html"
    page.write_text(TWO_COL.replace("{body}", '<table style="width:700px"><tr><td>x</td></tr></table>'),
                    encoding="utf-8")
    code = main(["shot_html.py", str(page), str(tmp_path / "shots")])
    out = capsys.readouterr().out
    assert code == 1
    assert "wider than a column" in out


def test_long_two_column_run_is_a_warning_only(tmp_path, capsys):
    page = tmp_path / "index.html"
    page.write_text(TWO_COL.replace("{body}", "<p>あ</p>" * 200), encoding="utf-8")
    code = main(["shot_html.py", str(page), str(tmp_path / "shots")])
    out = capsys.readouterr().out
    assert code == 0, out
    assert "taller than the window" in out

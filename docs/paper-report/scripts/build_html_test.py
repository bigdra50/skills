"""build_html.py の仕様。HTML 版の本文に図を差し込み、読み手に届く前に機械で分かる誤りを止める。

実行: uv run --with pytest pytest docs/paper-report/scripts/build_html_test.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from build_html import main

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "templates" / "paper.html"

HEAD = "<!DOCTYPE html><html><head><style>body{}</style></head><body>"
TAIL = "</body></html>"


def page(body: str, style: str = "body{}") -> str:
    return HEAD.replace("body{}", style) + body + TAIL


FIG1 = '<p>図 1 に示す。</p><figure><!--svg:a--><figcaption><b>図 1.</b>　主張。</figcaption></figure>'
SVG = '<svg viewBox="0 0 10 10"><text font-size="12">x</text></svg>'


def write(tmp: Path, body: str, figs: dict[str, str] | None = None, style: str = "body{}") -> Path:
    src = tmp / "src.html"
    src.write_text(page(body, style), encoding="utf-8")
    (tmp / "fig").mkdir(exist_ok=True)
    for name, svg in (figs or {}).items():
        (tmp / "fig" / f"{name}.svg").write_text(svg, encoding="utf-8")
    return src


def run(tmp: Path, src: Path, capsys) -> tuple[int, str, str]:
    out = tmp / "index.html"
    code = main(["build_html.py", str(src), str(out), "--assets", str(tmp / "assets.json")])
    captured = capsys.readouterr()
    return code, captured.out, (out.read_text(encoding="utf-8") if out.exists() else "")


# ---- 差し込み


def test_inlines_each_placeholder_with_its_svg(tmp_path, capsys):
    src = write(tmp_path, FIG1, {"a": SVG})
    code, out, html = run(tmp_path, src, capsys)
    assert code == 0, out
    assert SVG in html
    assert "<!--svg:" not in html


def test_missing_svg_fails_and_names_it(tmp_path, capsys):
    src = write(tmp_path, FIG1)
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "fig/a.svg" in out


# ---- 素材


def test_lists_local_assets_for_publishing(tmp_path, capsys):
    (tmp_path / "img").mkdir()
    (tmp_path / "img" / "p.jpg").write_bytes(b"x")
    (tmp_path / "videos").mkdir()
    (tmp_path / "videos" / "v.mp4").write_bytes(b"x")
    body = FIG1 + (
        '<p>図 2 を見る。</p><figure><video src="videos/v.mp4" poster="img/p.jpg" controls muted '
        'playsinline preload="none"></video><figcaption><b>図 2.</b>　動画。</figcaption></figure>'
        '<a href="https://example.com">外</a><a href="#s1">内</a>'
    )
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 0, out
    assets = json.loads((tmp_path / "assets.json").read_text())
    assert [a["as"] for a in assets] == ["index.html", "img/p.jpg", "videos/v.mp4"]
    assert all(Path(a["path"]).is_absolute() and Path(a["path"]).exists() for a in assets)


def test_missing_asset_fails(tmp_path, capsys):
    body = FIG1 + '<p>図 2。</p><figure><img src="img/none.jpg"><figcaption><b>図 2.</b>　x</figcaption></figure>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "img/none.jpg" in out


# ---- 番号と参照


def test_figure_numbers_must_run_without_gaps(tmp_path, capsys):
    body = FIG1 + '<p>図 3 を見る。</p><figure><!--svg:a--><figcaption><b>図 3.</b>　x</figcaption></figure>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "図 3" in out


def test_figure_must_be_referenced_before_it_appears(tmp_path, capsys):
    body = '<figure><!--svg:a--><figcaption><b>図 1.</b>　x</figcaption></figure><p>図 1 に示した。</p>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "図 1" in out


def test_reference_with_panel_letter_counts(tmp_path, capsys):
    body = '<p>（図 1b）</p><figure><!--svg:a--><figcaption><b>図 1.</b>　x</figcaption></figure>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 0, out


def test_mention_inside_a_caption_does_not_count(tmp_path, capsys):
    body = (FIG1 + '<figure><!--svg:a--><figcaption><b>図 2.</b>　図 2 は x</figcaption></figure>')
    src = write(tmp_path, body, {"a": SVG})
    code, _, _ = run(tmp_path, src, capsys)
    assert code == 1


def test_tables_follow_the_same_rules(tmp_path, capsys):
    body = FIG1 + '<table><caption>表 1.　x</caption><tbody><tr><td>1</td></tr></tbody></table>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "表 1" in out


def test_unnumbered_appendix_tables_are_allowed(tmp_path, capsys):
    body = FIG1 + '<table><thead><tr><th>語</th></tr></thead><tbody><tr><td>札</td></tr></tbody></table>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 0, out


# ---- 表、文字、太字


def test_sentence_in_table_cell_fails(tmp_path, capsys):
    body = FIG1 + '<p>表 1。</p><table><caption>表 1.　x</caption><tbody><tr><td>読めた。次へ進む</td></tr></tbody></table>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "読めた" in out


def test_svg_text_below_11px_fails(tmp_path, capsys):
    small = '<svg viewBox="0 0 10 10"><text font-size="9">x</text></svg>'
    src = write(tmp_path, FIG1, {"a": small})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "font-size" in out


def test_bold_only_for_the_caption_number(tmp_path, capsys):
    src = write(tmp_path, FIG1 + "<p>これは<b>大事</b>である。</p>", {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "大事" in out


# ---- 2 段組み


def test_drawing_wider_than_a_column_must_be_a_wide_figure(tmp_path, capsys):
    wide = '<svg viewBox="0 0 720 200"><text font-size="12">x</text></svg>'
    src = write(tmp_path, FIG1, {"a": wide})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "図 1" in out and "720" in out


def test_wide_drawing_in_a_wide_figure_passes(tmp_path, capsys):
    wide = '<svg viewBox="0 0 900 200"><text font-size="12">x</text></svg>'
    body = FIG1.replace("<figure>", '<figure class="wide">')
    src = write(tmp_path, body, {"a": wide})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 0, out


# ---- 動画と動き


def test_video_needs_poster_controls_and_lazy_loading(tmp_path, capsys):
    (tmp_path / "videos").mkdir()
    (tmp_path / "videos" / "v.mp4").write_bytes(b"x")
    body = FIG1 + '<p>図 2。</p><figure><video src="videos/v.mp4" controls></video><figcaption><b>図 2.</b>　x</figcaption></figure>'
    src = write(tmp_path, body, {"a": SVG})
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    for attr in ("poster", "preload", "muted", "playsinline"):
        assert attr in out


def test_animation_needs_a_reduced_motion_fallback(tmp_path, capsys):
    style = "@keyframes draw{from{opacity:0}to{opacity:1}}"
    src = write(tmp_path, FIG1, {"a": SVG}, style=style)
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 1
    assert "prefers-reduced-motion" in out


def test_animation_with_fallback_passes(tmp_path, capsys):
    style = ("@keyframes draw{from{opacity:0}to{opacity:1}}"
             "@media (prefers-reduced-motion:reduce){.ray{animation:none}}")
    src = write(tmp_path, FIG1, {"a": SVG}, style=style)
    code, out, _ = run(tmp_path, src, capsys)
    assert code == 0, out


# ---- 雛形


def test_template_builds_cleanly(tmp_path, capsys):
    out = tmp_path / "index.html"
    code = main(["build_html.py", str(TEMPLATE), str(out), "--assets", str(tmp_path / "a.json")])
    report = capsys.readouterr().out
    assert code == 0, report
    assert "<!--svg:" not in out.read_text(encoding="utf-8")


def test_usage_error_without_arguments(capsys):
    assert main(["build_html.py"]) == 2


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))

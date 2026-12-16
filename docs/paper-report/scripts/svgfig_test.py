"""svgfig.py の仕様。HTML 版のグラフを、文字の大きさとラベルの重なりの規則を守って描く。

実行: uv run --with pytest pytest docs/paper-report/scripts/svgfig_test.py
"""

from __future__ import annotations

import re

from svgfig import MIN_PX, bars, ranges

SIZE = re.compile(r'font-size="([\d.]+)"')
TEXT = re.compile(r'<text x="([\d.-]+)" y="([\d.-]+)"[^>]*>([^<]*)</text>')


def texts(svg: str) -> dict[str, tuple[float, float]]:
    return {t: (float(x), float(y)) for x, y, t in TEXT.findall(svg)}


def test_no_text_below_minimum():
    svg = bars([("a", [1, 2])], [("x", "#888"), ("y", "#1f5fa6")], 3, "値", ref=1.5, ref_label="基準")
    assert all(float(s) >= MIN_PX for s in SIZE.findall(svg))


def test_width_is_capped_at_the_drawing_size():
    svg = bars([("a", [1])], [("x", "#888")], 2, "値", W=420)
    assert 'style="max-width:420px' in svg


def test_reference_label_sits_right_of_the_plot():
    svg = bars([("a", [1, 2]), ("b", [3, 4])], [("x", "#888"), ("y", "#1f5fa6")], 5, "値",
               ref=2.5, ref_label="基準 2.5")
    label_x = texts(svg)["基準 2.5"][0]
    bar_right = max(float(x) + float(w) for x, w in
                    re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height', svg))
    assert label_x > bar_right


def test_value_label_moves_inside_the_bar_when_it_would_touch_the_reference():
    svg = bars([("a", [2.65, 5.29])], [("x", "#888"), ("y", "#1f5fa6")], 6.5, "画素", ref=3,
               ref_label="下限 3")
    assert re.search(r'fill="#fff"[^>]*>2\.65<', svg)


def test_negative_values_use_a_minus_sign():
    svg = bars([("a", [-0.161])], [("x", "#1f5fa6")], 0.02, "m", ymin=-0.2, fmt="{:+.3f}")
    assert "−0.161" in svg and "-0.161" not in svg


def test_ranges_label_column_fits_long_names():
    svg = ranges([("LiDAR に写らない障害物への最小距離", [(0.12, 0.23)])], 0.6, "距離 [m]",
                 [("今のマスク", "#888")])
    x, _ = texts(svg)["LiDAR に写らない障害物への最小距離"]
    assert x - 13 * len("LiDAR に写らない障害物への最小距離") * 0.62 >= 0

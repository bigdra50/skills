"""Charts for the HTML version of a paper-report, as SVG strings.

Import it from the report's own figure script (gen.py) and write each chart to fig/NAME.svg:

    sys.path.insert(0, "<skill>/scripts")
    from svgfig import ACC, G2, bars, ranges
    Path("fig/rate.svg").write_text(bars([("1.5 m", [100]), ("1.0 m", [75])], [("読めた率", ACC)],
                                         110, "読めた率 [%]", ref=95, ref_label="基準 95 %"))

The rules it encodes: text is never smaller than 11 px, a chart never grows past its drawing
size, reference and band labels sit in the right margin clear of the bars, and a value label
that would touch the reference line moves inside its bar.
"""

from __future__ import annotations

MIN_PX = 11
ACC, ACC_L = "#1f5fa6", "#d6e3f3"     # the element the claim is about
WARN, WARN_L = "#b8432f", "#f4d3cc"   # failures, no-go areas
INK, G1, G2, G3, G4 = "#222", "#555", "#888", "#c8c8c8", "#eeeeee"


def esc(t: object) -> str:
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x: float, y: float, t: object, size: float = 12, anchor: str = "start", fill: str = INK,
         weight: int = 400) -> str:
    size = max(size, MIN_PX)
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:g}" text-anchor="{anchor}" '
            f'fill="{fill}" font-weight="{weight}">{esc(t)}</text>')


def _open(W: int, H: int, label: str) -> str:
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}" '
            f'style="max-width:{W}px;margin:0 auto">')


def bars(groups, series, ymax, ylabel, ref=None, ref_label="", fmt="{:g}", W=540, H=280,
         band=None, band_label="", ymin=0.0) -> str:
    """Grouped bars. groups: [(name, [value per series])], series: [(name, color)].

    ref draws a dashed line (a pass threshold), band a shaded range. None values are skipped.
    """
    ml, mr, mt, mb = 56, (150 if (ref is not None or band) else 16), 34, 46
    pw, ph = W - ml - mr, H - mt - mb

    def Y(v):
        return mt + (ymax - v) / (ymax - ymin) * ph

    o = [_open(W, H, ylabel)]
    if band:
        o.append(f'<rect x="{ml}" y="{Y(band[1]):.1f}" width="{pw}" height="{Y(band[0]) - Y(band[1]):.1f}" '
                 f'fill="{ACC_L}" opacity="0.7"/>')
        o.append(text(ml + pw + 8, (Y(band[0]) + Y(band[1])) / 2 + 4, band_label, 11, "start", ACC))
    o.append(f'<line x1="{ml}" y1="{Y(0):.1f}" x2="{ml + pw}" y2="{Y(0):.1f}" stroke="{G1}" stroke-width="1"/>')
    o.append(text(ml - 8, mt - 14, ylabel, 11, "start", G1))
    gw = pw / len(groups)
    ns = len(series)
    bw = min(34, gw * 0.7 / ns)
    for gi, (gname, vals) in enumerate(groups):
        gx = ml + gi * gw + gw / 2
        o.append(text(gx, H - mb + 18, gname, 11.5, "middle"))
        for si, ((_, col), v) in enumerate(zip(series, vals)):
            if v is None:
                continue
            bx = gx - ns * bw / 2 + si * bw
            yv, y0 = Y(v), Y(0)
            top, h = min(yv, y0), abs(y0 - yv)
            o.append(f'<rect x="{bx + 1:.1f}" y="{top:.1f}" width="{bw - 2:.1f}" height="{max(h, 0.8):.1f}" fill="{col}"/>')
            ly, fill = ((yv - 5) if v >= 0 else (yv + 14)), INK
            if ref is not None and abs(ly - 4 - Y(ref)) < 9 and h > 24:
                ly, fill = ((yv + 15) if v >= 0 else (yv - 6)), "#fff"
            o.append(text(bx + bw / 2, ly, fmt.format(v).replace("-", "−"), 11, "middle", fill))
    if ref is not None:
        o.append(f'<line x1="{ml}" y1="{Y(ref):.1f}" x2="{ml + pw}" y2="{Y(ref):.1f}" stroke="{INK}" '
                 'stroke-width="1" stroke-dasharray="5 4"/>')
        o.append(text(ml + pw + 8, Y(ref) + 4, ref_label, 11, "start"))
    lx = ml
    for sname, col in series:
        o.append(f'<rect x="{lx}" y="{H - 16}" width="12" height="10" fill="{col}"/>')
        o.append(text(lx + 17, H - 7, sname, 11, "start", G1))
        lx += 26 + len(sname) * 11.5
    o.append("</svg>")
    return "\n".join(o)


def ranges(rows, xmax, xlabel, series, W=540, H=170) -> str:
    """Horizontal min-max ranges, one line per series in each row. rows: [(name, [(lo, hi)])]."""
    longest = max(len(name) for name, _ in rows)
    ml, mr, mt, mb = max(120, int(longest * 13 * 0.62) + 30), 20, 20, 50
    pw = W - ml - mr
    rh = (H - mt - mb) / len(rows)

    def X(v):
        return ml + v / xmax * pw

    o = [_open(W, H, xlabel)]
    for i in range(round(xmax * 10) + 1):
        t = i / 10
        o.append(f'<line x1="{X(t):.1f}" y1="{mt}" x2="{X(t):.1f}" y2="{H - mb}" stroke="{G4}" stroke-width="1"/>')
        o.append(text(X(t), H - mb + 14, f"{t:.1f}", 11, "middle", G1))
    o.append(text(ml + pw, H - mb + 30, xlabel, 11, "end", G1))
    for ri, (name, vals) in enumerate(rows):
        cy = mt + ri * rh + rh / 2
        o.append(text(ml - 10, cy + 4, name, 11.5, "end"))
        for si, ((_, col), (lo, hi)) in enumerate(zip(series, vals)):
            yy = cy - 7 + si * 14
            o.append(f'<line x1="{X(lo):.1f}" y1="{yy:.1f}" x2="{X(hi):.1f}" y2="{yy:.1f}" stroke="{col}" '
                     'stroke-width="7" stroke-linecap="round"/>')
            o.append(text(X(hi) + 9, yy + 4, f"{lo:.2f}〜{hi:.2f}", 11, "start", G1 if col == G2 else col))
    lx = ml
    for sname, col in series:
        o.append(f'<rect x="{lx}" y="{H - 14}" width="12" height="8" fill="{col}"/>')
        o.append(text(lx + 17, H - 6, sname, 11, "start", G1))
        lx += 30 + len(sname) * 11.5
    o.append("</svg>")
    return "\n".join(o)

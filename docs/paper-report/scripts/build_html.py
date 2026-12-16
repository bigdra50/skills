#!/usr/bin/env python3
"""Build the HTML version of a paper-report and check the rules that can be read off the page.

    build_html.py <src.html> <out.html> [--assets assets.json]

- Replaces each <!--svg:NAME--> in src.html with fig/NAME.svg beside it
- Writes out.html, and with --assets a JSON list of {"as", "path"} for every local file the
  page loads (out.html first, as index.html), ready for a page-publishing tool
- Fails on: a missing SVG or asset, figure or table numbers with a gap, a figure or table the
  text does not mention before it appears, a sentence in a table cell, SVG text below 11 px,
  bold outside the caption number, an SVG wider than a column (540) in a figure that is not
  class="wide", a video without poster/controls/muted/playsinline/
  preload="none", and an animation without a prefers-reduced-motion fallback

Prints one summary line, then one line per problem. Exit status 1 when any check fails.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MIN_PX = 11.0
# Width of one column in the two-column layout at a 1440 px screen, with a little slack
COLUMN_PX = 560
PLACEHOLDER = re.compile(r"<!--svg:([\w.-]+)-->")
HEAD = re.compile(r"<head\b.*?</head>", re.DOTALL | re.IGNORECASE)
STYLE = re.compile(r"<style\b.*?</style>", re.DOTALL | re.IGNORECASE)
FIGURE = re.compile(r"<figure\b.*?</figure>", re.DOTALL | re.IGNORECASE)
TABLE = re.compile(r"<table\b.*?</table>", re.DOTALL | re.IGNORECASE)
FIGCAPTION = re.compile(r"<figcaption\b[^>]*>(.*?)</figcaption>", re.DOTALL | re.IGNORECASE)
TCAPTION = re.compile(r"<caption\b[^>]*>(.*?)</caption>", re.DOTALL | re.IGNORECASE)
NUMBER = {"図": re.compile(r"^\s*(?:<b>)?\s*図\s*(\d+)\."), "表": re.compile(r"^\s*(?:<b>)?\s*表\s*(\d+)\.")}
MENTION = {"図": re.compile(r"図\s*(\d+)[a-z]?"), "表": re.compile(r"表\s*(\d+)")}
BOLD = re.compile(r"<(b|strong)\b[^>]*>(.*?)</\1>", re.DOTALL | re.IGNORECASE)
CAPTION_NUMBER = re.compile(r"^\s*[図表]\s*\d+\.\s*$")
TD = re.compile(r"<td\b[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
TAGS = re.compile(r"<[^>]+>")
SVG = re.compile(r"<svg\b.*?</svg>", re.DOTALL | re.IGNORECASE)
FONT_ATTR = re.compile(r'font-size="([\d.]+)(?:px)?"')
FONT_CSS = re.compile(r"font-size:\s*([\d.]+)px")
VIDEO = re.compile(r"<video\b([^>]*)>", re.IGNORECASE)
VIDEO_NEEDS = {"poster": r"\bposter=", "controls": r"\bcontrols\b", "muted": r"\bmuted\b",
               "playsinline": r"\bplaysinline\b", "preload": r'\bpreload="none"'}
URL_ATTR = re.compile(r'\b(?:src|poster|href)="([^"]+)"')
EXTERNAL = re.compile(r"^(?:[a-z]+:|//|#)", re.IGNORECASE)


def blank(text: str, pattern: re.Pattern[str]) -> str:
    """Replace each match with spaces of the same length, so later positions stay valid."""
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def inline(src: str, figdir: Path) -> tuple[str, list[str]]:
    missing: list[str] = []

    def put(m: re.Match[str]) -> str:
        path = figdir / f"{m.group(1)}.svg"
        if not path.exists():
            missing.append(f"missing svg: fig/{m.group(1)}.svg")
            return m.group(0)
        return path.read_text(encoding="utf-8")

    return PLACEHOLDER.sub(put, src), missing


def numbered(html: str, kind: str) -> list[tuple[int, int]]:
    """(number, start of its figure or table) for each numbered caption, in page order."""
    block, caption = (FIGURE, FIGCAPTION) if kind == "図" else (TABLE, TCAPTION)
    out = []
    for b in block.finditer(html):
        c = caption.search(b.group(0))
        n = NUMBER[kind].match(c.group(1)) if c else None
        if n:
            out.append((int(n.group(1)), b.start()))
    return out


def numbering(html: str) -> list[str]:
    problems = []
    body = blank(blank(blank(html, HEAD), FIGCAPTION), TCAPTION)
    for kind in ("図", "表"):
        items = numbered(html, kind)
        for want, (n, _) in enumerate(items, start=1):
            if n != want:
                problems.append(f"numbering: {kind} {n} appears where {kind} {want} is expected")
                break
        for n, start in items:
            first = next((m.start() for m in MENTION[kind].finditer(body) if int(m.group(1)) == n), None)
            if first is None or first > start:
                problems.append(f"reference: {kind} {n} is not mentioned in the text before it appears")
    return problems


def assets(html: str, base: Path) -> tuple[list[tuple[str, Path]], list[str]]:
    found, missing = [], []
    for url in sorted(set(URL_ATTR.findall(blank(html, HEAD)))):
        if EXTERNAL.match(url):
            continue
        path = base / url
        if path.exists():
            found.append((url, path.resolve()))
        else:
            missing.append(f"missing asset: {url}")
    return found, missing


def table_sentences(html: str) -> list[str]:
    return [f"table cell sentence: {TAGS.sub('', c).strip()[:60]}"
            for c in TD.findall(html) if "。" in c]


def small_text(html: str) -> list[str]:
    out = []
    for svg in SVG.findall(html):
        for size in FONT_ATTR.findall(svg) + FONT_CSS.findall(svg):
            if float(size) < MIN_PX:
                out.append(f"svg font-size {size} is below {MIN_PX:g} px")
    return out


def bold(html: str) -> list[str]:
    body = blank(html, HEAD)
    return [f"bold in running text: {TAGS.sub('', m.group(2)).strip()[:40]}"
            for m in BOLD.finditer(body) if not CAPTION_NUMBER.match(TAGS.sub("", m.group(2)))]


def column_width(html: str) -> list[str]:
    """A figure that sits in a column shrinks its drawing to the column, and its text with it."""
    out = []
    for b in FIGURE.finditer(html):
        tag = b.group(0)[: b.group(0).index(">")]
        if re.search(r'class="[^"]*\bwide\b', tag):
            continue
        c = FIGCAPTION.search(b.group(0))
        n = NUMBER["図"].match(c.group(1)) if c else None
        name = f"図 {n.group(1)}" if n else "a figure"
        for w in re.findall(r'<svg\b[^>]*viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ', b.group(0)):
            if float(w) > COLUMN_PX:
                out.append(f"column: {name} draws {w} wide, more than a column ({COLUMN_PX}); "
                           'draw it narrower or use <figure class="wide">')
    return out


def videos(html: str) -> list[str]:
    out = []
    for attrs in VIDEO.findall(html):
        lacking = [name for name, pat in VIDEO_NEEDS.items() if not re.search(pat, attrs)]
        if lacking:
            src = re.search(r'src="([^"]+)"', attrs)
            out.append(f"video {src.group(1) if src else '?'} lacks: {', '.join(lacking)}")
    return out


def motion(html: str) -> list[str]:
    if "@keyframes" in html and "prefers-reduced-motion" not in html:
        return ["animation without a prefers-reduced-motion fallback"]
    return []


def main(argv: list[str]) -> int:
    args = argv[1:]
    manifest = None
    if "--assets" in args:
        i = args.index("--assets")
        if i + 1 >= len(args):
            print(__doc__, file=sys.stderr)
            return 2
        manifest = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    src, out = Path(args[0]), Path(args[1])
    html, problems = inline(src.read_text(encoding="utf-8"), src.parent / "fig")
    out.write_text(html, encoding="utf-8")
    files, missing = assets(html, src.parent)
    problems += missing
    problems += numbering(html)
    problems += table_sentences(html) + small_text(html) + bold(html) + column_width(html) + videos(html) + motion(html)
    if manifest:
        listing = [{"as": "index.html", "path": str(out.resolve())}]
        listing += [{"as": url, "path": str(path)} for url, path in files]
        manifest.write_text(json.dumps(listing, ensure_ascii=False, indent=1), encoding="utf-8")
    figs, tabs = len(numbered(html, "図")), len(numbered(html, "表"))
    print(f"figures {figs}, tables {tabs}, assets {len(files)}, problems {len(problems)}")
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

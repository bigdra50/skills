#!/usr/bin/env python3
"""Render the HTML version of a paper-report for review.

    uv run --with playwright --with pillow python shot_html.py <index.html> <shots-dir>

Writes to <shots-dir>:
- fig-NN.png: every inline SVG figure with motion reduced, so animated figures show their end state
- anim-NN-early.png and anim-NN-late.png: each animated SVG (class "anim") at 0.6 s and 2.4 s
- page-NN.png: the page in 900 px slices, at a 1200 px wide window
- sheet.png: all fig-NN.png stacked, for one look at every figure
- phone-NN.png: the page in 844 px slices, at a 390 px wide window

Fails when, at 1200 px where the text runs in two columns, an element in a column is wider than
the column and runs into the next one. Warns about a run of two-column text taller than the
window, which makes the reader scroll back up from the foot of the left column.

Fails when, at 390 px, anything reaches past the right edge: the page then scrolls sideways on a
phone. Prints the offending elements with the start of their text. Also prints the smallest SVG
text size each figure renders at on the phone, since a wide drawing shrinks with the screen.

Uses the Chromium that Playwright installed, or the local Chrome when that is missing.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright


async def launch(p):
    try:
        return await p.chromium.launch()
    except PlaywrightError:
        return await p.chromium.launch(channel="chrome")


PHONE = {"width": 390, "height": 844}

# The innermost elements that reach past the viewport or whose content spills out of them,
# with the start of their text. A box that spills on purpose sets overflow-x (a scrolling <pre>)
OVERFLOW = """() => {
  const W = document.documentElement.clientWidth;
  const bad = (el) => {
    const r = el.getBoundingClientRect();
    if (r.right > W + 0.5 || r.left < -0.5) return true;
    return getComputedStyle(el).overflowX === 'visible' && el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 1;
  };
  const all = [...document.querySelectorAll('body *')].filter(bad);
  const inner = all.filter((el) => !all.some((o) => o !== el && el.contains(o)));
  if (!inner.length && document.documentElement.scrollWidth > W) inner.push(document.body);
  return inner.map((el) => `${el.tagName.toLowerCase()} ${(el.textContent || '').trim().slice(0, 60)}`);
}"""

# In the two-column layout: elements wider than their column, and runs of column text (between
# elements that span both columns) taller than the window
COLUMNS = """() => {
  const m = document.querySelector('.measure');
  if (!m || getComputedStyle(m).columnCount === 'auto') return {wide: [], tall: []};
  const cs = getComputedStyle(m);
  const col = (m.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
               - parseFloat(cs.columnGap)) / 2;
  const label = (el) => `${el.tagName.toLowerCase()} ${(el.textContent || '').trim().slice(0, 50)}`;
  // A paragraph split across the columns has one box per column; measure each box, not the union
  const boxes = (el) => [...el.getClientRects()];
  const wide = [], runs = [[]];
  for (const el of m.children) {
    if (getComputedStyle(el).columnSpan === 'all') { runs.push([]); continue; }
    runs[runs.length - 1].push(el);
    const w = Math.max(...boxes(el).map((r) => r.width), el.scrollWidth);
    if (w > col + 1) wide.push(`${label(el)} (${Math.round(w)} px in a ${Math.round(col)} px column)`);
  }
  const tall = runs.filter((r) => r.length).map((r) => {
    const rs = r.flatMap(boxes);
    return {h: Math.max(...rs.map((x) => x.bottom)) - Math.min(...rs.map((x) => x.top)), start: label(r[0])};
  }).filter((x) => x.h > innerHeight).map((x) => `${Math.round(x.h)} px from ${x.start}`);
  return {wide, tall};
}"""

# Smallest rendered SVG text size per figure, in CSS px
SVG_TEXT = """() => [...document.querySelectorAll('figure svg')].map((svg) => {
  const sizes = [...svg.querySelectorAll('text')].map((t) => t.getBoundingClientRect().height);
  return sizes.length ? Math.min(...sizes) : null;
})"""


async def phone(browser, page_path: Path, out: Path) -> tuple[list[str], list[float | None]]:
    page = await browser.new_page(viewport=PHONE)
    await page.emulate_media(reduced_motion="reduce")
    await page.goto(page_path.resolve().as_uri())
    await page.wait_for_timeout(500)
    overflow = await page.evaluate(OVERFLOW)
    text = await page.evaluate(SVG_TEXT)
    height = await page.evaluate("document.documentElement.scrollHeight")
    for i, y in enumerate(range(0, height, PHONE["height"]), start=1):
        await page.evaluate(f"window.scrollTo(0, {y})")
        await page.screenshot(path=str(out / f"phone-{i:02d}.png"))
    await page.close()
    return overflow, text


async def render(page_path: Path, out: Path) -> tuple[list[Path], dict, list[str], list[float | None]]:
    async with async_playwright() as p:
        browser = await launch(p)
        page = await browser.new_page(viewport={"width": 1200, "height": 900})
        await page.emulate_media(reduced_motion="reduce")
        await page.goto(page_path.resolve().as_uri())
        await page.wait_for_timeout(500)
        columns = await page.evaluate(COLUMNS)
        figs = []
        for i, el in enumerate(await page.query_selector_all("figure svg"), start=1):
            path = out / f"fig-{i:02d}.png"
            await el.screenshot(path=str(path))
            figs.append(path)
        height = await page.evaluate("document.documentElement.scrollHeight")
        for i, y in enumerate(range(0, height, 900), start=1):
            await page.evaluate(f"window.scrollTo(0, {y})")
            await page.screenshot(path=str(out / f"page-{i:02d}.png"))
        await page.emulate_media(reduced_motion="no-preference")
        await page.reload()
        for i, el in enumerate(await page.query_selector_all("svg.anim"), start=1):
            await el.scroll_into_view_if_needed()
            await page.wait_for_timeout(600)
            await el.screenshot(path=str(out / f"anim-{i:02d}-early.png"))
            await page.wait_for_timeout(1800)
            await el.screenshot(path=str(out / f"anim-{i:02d}-late.png"))
        overflow, text = await phone(browser, page_path, out)
        await browser.close()
        return figs, columns, overflow, text


def sheet(figs: list[Path], out: Path) -> None:
    if not figs:
        return
    ims = [Image.open(f) for f in figs]
    canvas = Image.new("RGB", (max(i.width for i in ims), sum(i.height + 12 for i in ims)), "white")
    y = 0
    for im in ims:
        canvas.paste(im, (0, y))
        y += im.height + 12
    canvas.save(out / "sheet.png")


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    figs, columns, overflow, text = asyncio.run(render(Path(argv[1]), out))
    sheet(figs, out)
    for item in columns["wide"]:
        print(f"wider than a column at 1200 px: {item}")
    for item in columns["tall"]:
        print(f"warning: two-column run taller than the window at 1200 px: {item}")
    print(f"svg figures {len(figs)}, written to {out}, past the right edge at 390 px: {len(overflow)}")
    for item in overflow:
        print(f"overflow at 390 px: {item}")
    for i, px in enumerate(text, start=1):
        if px is not None:
            print(f"fig-{i:02d} smallest text at 390 px: {px:.1f} px")
    return 1 if overflow or columns["wide"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

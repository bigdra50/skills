# HTML version

The HTML version keeps the paper's chapter structure and adds what a PDF cannot carry: videos of the runs and figures that move.
Choose it when the material includes recorded runs, when a mechanism unfolds in time (a ray sweep, a state sequence), or when the user asks for a web page.
Everything in [structure.md](structure.md) and [figures.md](figures.md) still applies; this file covers what differs.

## Layout

| Screen width | Layout |
| --- | --- |
| 1180 px or more | Two columns, as in the PDF. Text, section headings (h3), figures, and tables run in the columns. Chapter headings (h2), the title block, `figure.wide`, and `table.wide` span both columns |
| 861 to 1179 px | One 720 px column |
| 860 px or less | One column the width of the screen |

- A column is about 540 px wide on a 1440 px screen. Draw an SVG that sits in a column at a width of 540 or less, so its text keeps its size; `svgfig.py` draws at 540 by default
- Make a figure `wide` when its drawing needs more width: a plan, a block diagram, a chart with many groups, two photos or videos side by side
- A run of column text between two spanning elements that is taller than the window makes the reader scroll back up to the top of the right column. Break a long run by making a figure in it `wide`, when that figure is wide by nature

## Files

| Path | Holds |
| --- | --- |
| `src.html` | The text, copied from [templates/paper.html](../templates/paper.html). A figure is a `<!--svg:NAME-->` comment where it goes |
| `fig/NAME.svg` | One SVG per figure, written by `gen.py` or by hand |
| `gen.py` | The report's figure script: drawings from the project's own model, charts from measured values |
| `img/`, `videos/` | Raster images, poster frames, and videos the page loads |
| `index.html` | The built page, written by `scripts/build_html.py` |
| `assets.json` | Every local file the page loads, as `{"as", "path"}`, for the publishing tool |

## Build and check

```bash
python3 <skill>/scripts/build_html.py src.html index.html --assets assets.json
uv run --with playwright --with pillow python <skill>/scripts/shot_html.py index.html shots
```

`build_html.py` inlines the SVGs and fails on:

- a missing SVG or a missing image, poster, or video
- figure or table numbers with a gap, and a figure or table the text does not mention before it appears (mentions inside captions do not count; `図 9b` counts for 図 9)
- a sentence inside a table cell, SVG text below 11 px, bold anywhere but the caption number
- an SVG wider than 560 in a figure that is not `wide`, since it shrinks to the column
- a `<video>` without `poster`, `controls`, `muted`, `playsinline`, and `preload="none"`
- `@keyframes` without a `prefers-reduced-motion` rule

`shot_html.py` also renders the page at 1200 px, where the text runs in two columns. It fails on an element wider than its column, and warns about a run of column text taller than the window.
It writes each figure as an image with motion reduced, each animated SVG at 0.6 s and 2.4 s, the page in 900 px slices, the page at a 390 px phone width in `phone-NN.png`, and `sheet.png` with every figure.
It fails when anything reaches past the right edge at 390 px, because the whole page then scrolls sideways on a phone, and it prints the smallest text size each figure renders at on the phone.
Check `sheet.png` against the figure-page list in [figures.md](figures.md), and also:

- Nothing is clipped at the edge of the `viewBox`: a label under the last row, the last legend entry
- A narrow chart does not grow past its drawing size; text in it stays at the size of the body's captions
- Reference-line labels and value labels do not touch the bars or the line
- An animated figure makes its claim in its end state, so a reader who never sees it move still gets it

## Figures

- Draw to-scale drawings from the project's model with the project's own code. Import its parser in `gen.py` and draw from the parsed objects, so the figure cannot drift from the model
- Draw charts with [scripts/svgfig.py](../scripts/svgfig.py): `bars` for grouped values with a pass line or band, `ranges` for min-max ranges over repeated runs. It keeps text at 11 px or more, caps the width at the drawing size, and keeps labels clear of the bars
- Write schematics as SVG on a 10-unit grid, the same way as the TikZ pixel grid in [figures.md](figures.md). Give each `<marker>` and `<pattern>` an id unique on the page; the SVGs share one document
- Colors: `#1f5fa6` for the element the claim is about, `#b8432f` for failures and no-go areas, grays for context, as in `svgfig.py`

## Videos

```html
<figure class="wide">
<div class="pair">
<div><video src="videos/a.mp4" poster="img/a.jpg" controls muted playsinline preload="none"></video><p class="sub">(a) 〈variant A〉（sim の時刻の 2 倍）</p></div>
<div><video src="videos/b.mp4" poster="img/b.jpg" controls muted playsinline preload="none"></video><p class="sub">(b) 〈variant B〉（sim の時刻の 2 倍）</p></div>
</div>
<figcaption><b>図 N.</b>　〈What differs between (a) and (b), in one sentence.〉</figcaption>
</figure>
```

- Put a video in the section of the result it shows. Two variants of one comparison go side by side in one figure, with the same speed and framing
- State the playback speed against real time or sim time in the caption or the panel label
- When a video was recorded after the decision, say so, and do not quote numbers read off it as results. Numbers that differ from the judged run belong to that video only
- Make the poster from a frame that shows the difference: `ffmpeg -ss <s> -i a.mp4 -frames:v 1 img/a.jpg`
- Name what each color in the video means, as for a raster image

## Animated figures

Animate a figure only when the claim is a sequence: rays leaving a sensor, a state machine stepping, a value filling a buffer.
One animated figure per mechanism; charts and plans stay still.

- Draw the SVG to scale as for a still figure, and add `class="anim"` to the `<svg>`
- Draw lines with the dash-offset pattern: each `<line>` gets `class="ray"` and `style="--len:<length>;animation-delay:<s>"`. The template's CSS draws it, holds it, fades it, and loops every 9 s
- Stagger the delays in the order of the sequence (0.1 to 0.2 s apart) so the eye follows it
- Under `prefers-reduced-motion` the template shows the end state; the claim must hold there
- The caption states the claim of the end state, then what the motion shows

## Publishing

Publish with the host's page-publishing tool when it has one, passing the files in `assets.json`.
The page starts private; say so when giving the link.
Videos are the bulk of the upload, so keep each one short and encoded at the size it is shown.

## Pitfalls seen so far

| Symptom | Cause | Fix |
| --- | --- | --- |
| The top of the page renders as text | A `<!--svg:NAME-->` placeholder inside another HTML comment closes the outer comment | Describe the placeholder in words inside comments |
| A small chart's text is twice the body size | The SVG is 100 % wide and its `viewBox` is narrow | `style="max-width:<W>px"` on the `<svg>` (`svgfig.py` does this) |
| The reference label covers the last bar's value | The label sits at the right end inside the plot | Put it in the right margin (`svgfig.py` does this) |
| A row label is cut at the left | The label column is narrower than the label | Size the column from the longest label (`ranges` does this) |
| A value label sits on the pass line | The value is just below the threshold | Move the label inside the bar in white (`bars` does this) |
| `-0.161` in a chart | Python formats with a hyphen | Replace it with the minus sign `−` |
| The page scrolls sideways on a phone | A long URL or identifier cannot break, so its line is wider than the screen | `overflow-wrap:anywhere` on text blocks (the template sets it) |

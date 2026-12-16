---
name: paper-report
description: |
  Turn a body of work (an experiment series, a system, a research spike) into a human-facing
  document in technical-paper form: title block, abstract, numbered chapters from background
  and a primer through method, results, discussion, and current status, figures drawn from the
  real mechanism, tables of measured values, references, and appendices.
  A work report, which records what happened and what was done, uses a shorter chapter set:
  what happened, cause, fix, verification, and what remains.
  Output is LaTeX compiled to PDF with Tectonic (A4 two-column, Hiragino with the Source font
  family, TikZ and pgfplots figures), checked by rendering every page. When the work has recorded
  runs or a mechanism that unfolds in time, the output is an HTML page with the same chapters,
  inline SVG figures, embedded videos, and animated figures, checked by rendering every figure.
  Use when the user wants to catch up on, explain, or hand over work to a reader who does not
  know the domain yet: 「論文形式でまとめて」「論文っぽく」「技術報告にまとめて」「LaTeX で書いて」
  「PDF の資料にして」「実験内容を解説して」「キャッチアップ用の資料」「作業報告にまとめて」
  「論文形式の HTML で」「動画を入れた報告」, or "write it up as a paper".
  Not for slides, not for docs that live in a repository (docs-architect),
  and not for polishing one Markdown file (yomiyasu).
user-invocable: true
---

# Paper-format report

A paper's fixed skeleton lets a cold reader find what they need without reading everything.
The abstract gives the outcome and the primer gives the concepts.
The method explains how, the results hold the numbers, and the status chapter says what exists now.
This skill produces that document from project sources and typesets it as a PDF, or as an HTML page when videos or motion carry part of the result.

## Settle before writing

- Reader and goal: one sentence such as "a reader who has never used ROS 2 understands the current deliverables". Ask only when the request does not imply it
- Sources: repositories, design notes, experiment logs, `git log`, and the uncommitted diff
- Kind: decide by why the reader will come back to the document
  - Paper: explains a mechanism or argues a plan. It is revised when the system or the plan changes
  - Work report: records what happened on a date and what was done about it (an incident, a setup, a migration). It stays as written; only errors are corrected
  - The two kinds use different chapter sets in [references/structure.md](references/structure.md)
- Format: PDF by default. HTML when the work has recorded runs to show, when a mechanism unfolds in time, or when the user asks for a web page. The HTML version keeps the same chapters; [references/html.md](references/html.md) covers what differs
- Location: follow the repository's rule for reports when it has one (an index file, or a document that says where reports go). Without one, put a paper in `reports/papers/<topic>/` and a work report in `reports/work/<topic>-<YYYYMMDD>/`. Add the new report to any index
  - A paper's directory carries no date, because the paper is revised in place. Before starting a paper, look for one on the same topic and revise it instead of adding a second
  - A work report's directory carries the date of the events it records, and each new event gets its own directory
- Committing: ask first, and follow the repository's rule on what to commit, such as whether the PDF goes in with the `.tex`. If the repository is public, point out any private details (room layouts, names) before it is committed

## Workflow

1. Gather facts.
   Read the README and design docs, experiment notes, the code that implements each claim, `git log` for the timeline, and `git status` for work in progress.
   Delegate long notes to sub-agents and ask them for claims with their numbers and `file:line`.
   Keep a fact sheet: claim, value, source, and status.
   Status is one of: verified on the real system, implemented without a recorded result, uncommitted, not recorded.
   For a number computed from data the repository keeps, write a script that prints it instead of copying the value.
   [references/facts.md](references/facts.md) shows how the .tex quotes it.
2. Outline with the chapter skeleton for the kind in [references/structure.md](references/structure.md).
   Drop chapters the material cannot fill.
3. Plan the figures with [references/figures.md](references/figures.md).
   List the mechanisms the reader must see; each figure makes one claim.
   Start from the real artifact.
   Measured comparisons become charts, and the project's own models are rendered; schematics cover the rest.
4. Copy [templates/paper.tex](templates/paper.tex) into the report's directory and write the report into it.
   For the HTML version, copy [templates/paper.html](templates/paper.html) as `src.html` and follow [references/html.md](references/html.md) for steps 4 and 5.
   To revise a paper, edit its `.tex` where it is; the directory keeps its name.
   Copy any raster data image into `fig/` beside the `.tex`.
5. Build and check with `scripts/build.sh <file.tex> <pages-dir>`.
   It compiles and renders every page with a contact sheet.
   It fails on overfull boxes, missing glyphs, undefined references, sentences inside table cells, and text below 7 pt.
   When `facts.json` sits beside the .tex, it first reruns the scripts and stops if a quoted value has moved.
   Run `scripts/facts.py update`, then reread the lines it lists, since the sentence around a number may no longer hold.
   Fix what it reports, then check each figure page at 150 dpi against the list in [references/figures.md](references/figures.md).
   Label collisions, hidden overlays, and squeezed table columns only show up this way.
   [references/latex-pitfalls.md](references/latex-pitfalls.md) lists the failures seen so far and their fixes.
6. Check the text against the sources with a fresh sub-agent.
   Give it the report and the sources, not your notes, and ask for the sentences that differ from the sources: numbers, a hedge (〜とみられる, not checked) written as a fact, a cause stated more strongly than the source does, a claim about some runs written as if it held for all, and facts the sources do not contain.
   Ask for each problem with the sentence, its kind, and the source's file and line, and no rewrites.
   Fix every confirmed problem, then rebuild.
   Writing a report compresses and retells the sources, and that is where hedges drop and causal glue appears.
7. Deliver.
   Open the PDF (`open` on macOS) and send it with the host's file-sending tool when there is one.
   Publish the HTML version with the host's page-publishing tool and the files in `assets.json`.
   When the repository keeps an index of reports, add the new report to it, or update the revised paper's row.
   Report in a few lines: where the files are, the build command, and what could not be verified from the sources.

## Writing rules

- Every number traces to a source. Numbers computed from data the repository keeps are quoted with `\fact{key}`; the rest are typed, with their source in the fact sheet. When a result was not recorded, say so in the text instead of leaving the topic out
- The report stands on its own. Leave out account names, commit hashes, who or what assembled it, and paths to the Markdown files it was built from (README, notes)
- The status chapter (現状と今後 in a paper, 残り in a work report) separates verified, implemented-only, and uncommitted work
- Define every term and abbreviation at first use. The primer uses the project's real names so it doubles as a map
- When the sources use coined or informal terms, keep standard terms in the text and add an appendix that maps the two
- Restructure notes and agent output into short sentences and lists; never paste them
- Tables hold numbers and short labels. Explanations go in the text or the caption, not in the cells
- Cite papers with authors, title, venue, and year. When the authors are unknown, cite only the title and identifier
- Leave out photos of private spaces, personal names, device IDs, and credentials; a map or a diagram carries the same information
- Japanese prose: plain form (である調), one claim per sentence, no bold in running text, no em dashes. Follow japanese-tech-writing when it is installed

## Typesetting defaults

The template encodes these; change them only when the user asks.

| Item | Default |
| --- | --- |
| Class | `bxjsarticle` with `xelatex,ja=standard,a4paper,twocolumn,10pt` |
| Japanese | Body Hiragino Mincho ProN W3 and W6; headings and figures Hiragino Sans W3 and W6 |
| Latin | Source Serif Pro at 94 %, Source Sans Pro, Source Code Pro at 88 % |
| Math | STIX Two Math at 96 % |
| Tables | booktabs and tabularx, caption above, siunitx `S` columns align the decimal points, units in the header |
| Figures | TikZ and pgfplots, caption below, `figure*` for wide diagrams, text at 7 pt or larger |
| Identifiers | `\code{}`, a robust url-style command that breaks long names; ASCII only |
| Computed numbers | `\fact{key}`, read from the `facts.tex` that `scripts/facts.py` writes |

Hiragino ships with macOS, so the default build needs macOS.
Elsewhere, replace the two `\setja...font` lines with installed Japanese fonts.
Latin and math fonts come from the Tectonic bundle on every platform.

The HTML template carries the same choices for the screen: Hiragino Mincho for the body, Hiragino Sans for headings, captions, tables, and figures, two columns on a screen 1180 px or wider and one column below that, with wide figures spanning both columns, and SVG text at 11 px or larger.

## Resources

- [templates/paper.tex](templates/paper.tex): preamble with `\fact`, title block, abstract, chapter skeleton, a wide TikZ diagram, a signed bar chart, a numeric table, a status table, references. Builds as is
- [scripts/build.sh](scripts/build.sh): the facts check, build, log and source checks, page images, contact sheet
- [templates/paper.html](templates/paper.html): the HTML version's styles, title block, abstract, chapter skeleton, a figure placeholder, tables, and the animation CSS. Builds as is
- [scripts/build_html.py](scripts/build_html.py): inlines the SVG figures, writes the asset list for publishing, and checks numbering, references, table cells, text size, bold, videos, and motion
- [scripts/shot_html.py](scripts/shot_html.py): renders every figure, each animated figure at two moments, and the page, with a sheet of all figures
- [scripts/svgfig.py](scripts/svgfig.py): bar and range charts as SVG that keep the size and label rules
- [references/html.md](references/html.md): files, build and check, figures, videos, animated figures, publishing, and the pitfalls seen so far
- [scripts/facts.py](scripts/facts.py): runs the commands in `facts.json`, writes `facts.tex`, and checks that the quoted numbers still match the data
- [references/structure.md](references/structure.md): what each chapter holds, and the pre-build checklist
- [references/figures.md](references/figures.md): which figures to draw, the style rules, the figure-page checklist, and the TikZ and pgfplots patterns
- [references/latex-pitfalls.md](references/latex-pitfalls.md): symptoms, causes, and fixes
- [references/facts.md](references/facts.md): how a script's output becomes a number in the .tex, and what the check reports

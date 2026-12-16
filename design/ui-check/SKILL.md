---
name: ui-check
description: "Use after building or changing a UI, dashboard, operator console, or HTML mockup, before showing it to anyone. Renders every listed state at each listed screen size, saves screenshots, and fails on leaked internal values ([], null, enum names), alert colour over budget, one issue explained in several places, status labels outside the project glossary, and pages wider than the screen. Then reviews the rules a script cannot check."
---

# UI check

Prove the UI against the rules below before you call it done.
Project values (alert colours, budget, glossary, states) come from the project's `ui.toml`, which the `ui-brief` skill writes.
With no `ui.toml`, run ui-brief first.
If the user declines, write a `ui.toml` from [references/ui.toml](references/ui.toml) with the states and alert colours you can read from the code.
Fill the glossary with the labels the code shows today, and say in the reply that the glossary is provisional.

## Mark the UI

- Put `data-ui-label` on every element that shows a state or status name.
- Put `data-ui-issue="<id>"` on every element that shows an alert or issue.
  Add `data-ui-issue-role="detail"` to the one view that explains it.
  Counts, badges, and links get `data-ui-issue-role="ref"`.
- Put `data-ui-raw` around views that show raw values on purpose (a developer log, a JSON panel). The leaked-value rule skips them.
- Make every state in `ui.toml` reachable by URL or by `select` values.

## Run

```bash
uv run --with playwright ${CLAUDE_SKILL_DIR}/scripts/ui_check.py <ui.toml> --out <dir>
```

`${CLAUDE_SKILL_DIR}` is this skill's folder. If it is not substituted, use the absolute path of the folder that holds this file.
Exit code 0 means no errors, 1 means errors, 2 means a config or browser problem.
The script renders every state at every size in `[render] viewports` and writes `<dir>/report.json` and one PNG for each.
With one size the PNG is `<dir>/<state>.png`; with several it is `<dir>/<state>@<width>x<height>.png`.

- Fix every error. Keep a warning only with a reason in the reply.
- `state-unreachable` means the URL or a `select` value is wrong in `ui.toml`, or the state no longer exists. Fix the config or the UI, not the check.
- `no-labels-marked` and `no-issues-marked` mean a rule had nothing to check. Mark the UI and rerun before you claim those rules pass.
- On a browser error, the script found neither Playwright's Chromium nor Google Chrome. Ask the user before installing a browser. Do not report the UI as checked.
- A pass covers only the states listed. Add a state before you claim it is covered.

## Rules

| Rule | Enforced by |
| --- | --- |
| Visible text holds no internal value: `[]`, `{}`, `null`, `undefined`, `NaN`, `None`, `[object Object]`, or a glossary key (an enum name) | script `raw-value` |
| Alert colours appear at most `max_per_state` times in one state. Reserve them for alerts | script `accent-budget` |
| The page fits the screen width at every listed size | script `horizontal-overflow` |
| One issue is explained in one place per screen. Elsewhere it is a count, a badge, or a link | script `duplicate-detail` |
| Status labels come from the glossary only. One name per state, the same on every screen | script `unknown-label` |
| Status labels are noun phrases (停止中, 印刷待ち, 送信済み), not verbs or sentences (止まっている, 取り消した) | script `sentence-label` (warning), glossary review |
| Each screen has one primary part, named in the brief. Other parts are visibly smaller | review against the brief |
| Template parts (KPI tiles, a large clock, a grid of identical cards, a "view all" link on every card) appear only where the brief names the decision they serve | review against the brief |
| Colour never carries a state alone. Each coloured state also has text or a symbol | review |
| Every state (empty, loading, error, stale, normal) is rendered and looked at | screenshots |
| Colours, type sizes, and layout follow the brief's Look section | review against the brief |

## Labels are not prose

Prose style rules and prose rewriters (writing-style rules, yomiyasu, unslop) do not apply to status labels, button text, or the glossary.
The glossary wins over them.
Messages that explain an event are prose. Write what happened, then what to do.

## Review

Open every screenshot.
For each screen, check the review rules against the brief's per-screen priority list.
When the brief and the screen disagree, change the screen, or ask the user to change the brief.
When the brief is provisional (users, place, or decisions unanswered), say that the primary-part and template-part rules could not be judged.

## Reply

- The command, its exit code, and the report path.
- Errors fixed, and warnings kept with their reasons.
- Review findings per screen.
- States the run did not cover.

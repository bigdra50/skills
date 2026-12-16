---
name: ui-brief
description: "Use before designing or redesigning a UI, dashboard, operator console, or mockup when nobody has written down who reads it, where, and what they decide on it, or when the UI stands in for a real product category (warehouse console, HMI, fleet monitor, admin panel). Researches real counterparts, asks the user with sourced options, and writes a brief plus the ui.toml that the ui-check skill enforces."
---

# UI brief

A UI built without these decisions shows every value with the same weight.
Write the decisions down first, so the agent that builds the UI works from them instead of guessing.

## 1. Read the repo before asking

Answer from the repo what you can observe:

- The purpose of the project and of this UI (README, design docs).
- The internal state names (types, enums, message definitions). Each one needs a display label.
- Existing screens or mockups, and the alert colours their CSS uses.
- Research notes the project already has.

## 2. Research real counterparts

When the UI stands in for a product category, find three to five real products or standards.
Prefer vendor manuals, product screenshots, and standards over blog summaries.
Examples of standards: ISA-101 for process HMIs, ISA-18.2 for alarm handling.
For each source, record:

- Who uses it, and what they do on it.
- The primary view, and what it leaves out.
- The words it uses for states and actions.
- How it shows an alert, and how a person acknowledges or closes one.

Run the research with a research skill when the session has one (`survey`). Otherwise spawn a general-purpose subagent with web search.
Tag each fact with its source URL. A fact without a source stays out of the brief.

### Look and motion references

Keep these apart from the real counterparts above. Counterparts decide users, decisions, and words. Look and motion references only decide taste.

- Read `${XDG_CONFIG_HOME:-~/.config}/ui-brief/references.md` when it exists. It is the user's own list.
- Add the references the user names in the conversation.
- Never apply a reference whole. For each one you use, write in the brief what to take, what to leave out, and why, in terms of the brief's users and place.
- Build the options of look and motion questions from these references.

## 3. Ask the user

Ask what the repo and the research cannot answer.

- Ask with options when the repo or the research gives concrete candidates. Otherwise ask in free text.
- Build each option from a real product, a standard, or the repo, and name that source in the option's description. Do not invent options to fill the list.
- Mark no option as recommended for questions 1 to 3. They describe the user's world, which you cannot know. For a value (an alert budget, a staleness limit, a target size) you may recommend one, with its reason.
- Offer "not decided yet" on every question.
- Record how each answer was decided: picked from options (name the source), took your recommendation, or written by the user.

1. Who looks at this UI? Their role, how many there are, and how much they know about the system's internals.
2. Where, and on what? Device, screen size, viewing distance, standing or seated.
3. What do they decide or do on it, and how often? Name the top three tasks.
4. What goes wrong if they miss something on it? What is the worst confusion?
5. What do they use today instead?
6. Whose words should the labels use: a real site's, a vendor's, or the codebase's?

Write 未規定 (unspecified) for a question the user does not answer or answers "not decided yet". Do not invent a persona to fill the gap.
If questions 1 to 3 all stay 未規定, mark the brief provisional at the top. A provisional brief cannot rank parts on a screen, so say that the screens will be ranked by guess until the user answers.
When an answer contradicts the research, record both and ask the user which one wins.

## 4. Write the brief and ui.toml

Write `brief.md` from [references/brief-template.md](references/brief-template.md) next to the project's design docs. Use the project's language.
Write `ui.toml` next to it from the `ui-check` skill's `references/ui.toml`, with every screen size the brief names in `[render] viewports`.
The glossary lives only in `ui.toml`. The brief explains where each label came from and does not repeat the list.
Every rule in the brief names a screen, a state, or a number. Drop a sentence that a reader cannot check.

## 5. Plan the look

Add a Look section to `brief.md` before anything is built.

- Style: when the user or their references name a design system or a company's look (Material 3, a Google product, Apple's Human Interface Guidelines, the client's own brand), follow it as written: its colour roles, tonal surfaces, type, corner radii, and components such as filled pill buttons and chips. Record which system and which parts you took.
- Colour: four to six named hex values with their roles. Tell states apart with filled colour, icon, and word together; a named system's state and container colours do this job. Alert colours come from `ui.toml` and nothing else uses them.
- Type: the typefaces, their roles, and a size scale with few steps, chosen for the reading distance in the brief.
- Layout: one sentence and an ASCII wireframe per screen, with the primary part drawn biggest. Say how content aligns.
- Principles: two or three sentences on what makes this UI fit its users and place.

Then review the plan against the brief.
For each screen, ask whether any similar brief would get the same layout (a row of KPI tiles, identical rounded cards in a grid, a sidebar with a chart).
When no style was named, ask the same of colour and type (a cream background with a serif, a dark theme with one bright accent).
If so, choose again from the brief's users, place, and references, and record in the brief what you changed and why.
This review does not remove colours, shapes, or components that come from a named style, and does not mute state colours to white or grey.
When it replaces a layout, it keeps the state colours: in the new layout, each item whose state the user acts on still sits on an area filled with that state's colour (its container colour in a named system), not only on a chip or a coloured word.
Record in the brief which areas carry which state colour.

## 6. Hand off

Build from the brief and its Look section with the UI or mockup skill the session has, or by hand.
Mark labels and issue views with the `ui-check` markup while you build.
Then run the `ui-check` skill.

## Reply

- The paths of `brief.md` and `ui.toml`.
- What the user decided, and what stays 未規定.
- The sources used, and each conflict between the research and the user's answers.

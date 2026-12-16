# UI brief: <UI name>

<If questions 1 to 3 are unanswered, write here: Provisional. Screens are ranked by guess until the user answers.>

Glossary, alert colours, and states to check: [ui.toml](ui.toml)

## Decisions

| Question | Answer | How it was decided |
| --- | --- | --- |
| <who looks at it> | <answer, or 未規定> | <picked an option from <source> / took the recommendation / written by the user> |

## Users and places

| User | Count | Place and device | What they know |
| --- | --- | --- | --- |
| <role> | <n> | <office PC, tablet next to the printer, wall screen at 3 m> | <knows the machines, not the software> |

## Scenarios

One row per task from the user's top three, plus each alert that needs a person.

| Trigger | What they look at first | What they do | Done when |
| --- | --- | --- | --- |
| <a print job fails> | <the alert list, newest unresolved first> | <check the printer, choose retry or cancel> | <the alert closes and the queue moves on> |

## Screens

One block per screen.

### <screen name>

- Primary: <the one part that is the biggest thing on the screen>
- Then, in order: <part 2>, <part 3>
- Not shown: <values that stay on another screen or in the log, and where they go>
- Decisions served: <which scenario rows this screen serves>

## Labels

- Source of the vocabulary: <real site, vendor manual, codebase>, with links.
- Words chosen against the source, and why.

## Values

| Value | Setting | Reason |
| --- | --- | --- |
| Alert colours | <#d92d20> | <reserved for states that need a person> |
| Alert regions per state | <3> | <one list, one count, one badge> |
| Data counts as stale after | <3 s> | |
| Smallest touch target | <44 px> | <tablet use while standing> |

## Look

| Colour | Hex | Role |
| --- | --- | --- |
| <name> | <#rrggbb> | <background, text, alert only, ...> |

- Style: <named design system or brand, and the parts taken from it; or none named>
- State areas: <which area each state fills with its colour, for example the whole machine row in the error container colour>
- Type: <typefaces and roles>. Sizes: <for example 14 / 18 / 28 px, chosen for 3 m viewing>
- Principles: <two or three sentences>
- Changed after review: <what looked generic, and what replaced it>

Per screen:

```
<ASCII wireframe, primary part biggest>
```

## Look and motion references

| Reference | Take | Leave out | Why, for these users and this place |
| --- | --- | --- | --- |
| <URL> | <type scale with few steps, thin rules> | <dark background, 12 px text> | <read on a tablet at arm's length in a bright room> |

## Standards and references

- <ISA-101, ISA-18.2, vendor manuals>: <what this UI takes from each>

## 未規定 (unspecified)

- <questions the user did not answer>

## Sources

- <URL>: <the fact taken from it>

# Templates

Write both files in the language the user works in.

## CLAUDE.md

```markdown
# <repository name>

<What this repository makes and for whom, in two sentences.>

## Layout

| Path | Contents |
| --- | --- |
| `src/...` | ... |
| `<generated>/` | Output of `<command>`. Not tracked |

## Commands

<build, run, test commands>

## Facts

<Values the work depends on, each with where it came from: upstream source, measurement, physical test.>

## Properties

<Predicates every output must satisfy. Mark which ones are not yet tests.>

## Verification status

| Item | Status |
| --- | --- |
| ... | tested physically / checked by code / not checked |

## Decisions

<Policies and choices with a one-line reason each.>

## Known issues

<Sandbox paths left in code, instructions that no longer match the repository.>

## References

<Upstream sources, related repositories, the original chat (private repositories only).>
```

## .claude/handoff.md

```markdown
# First request

This repository continues work from a claude.ai chat. CLAUDE.md has the background.
Work in this order and report briefly after each step.

1. <Rebuild the outputs and check them against CLAUDE.md>
2. <Turn the properties in CLAUDE.md into tests>
3. <Fix the known issues>
4. <Ask the user before creating a remote, pushing, or publishing>
```

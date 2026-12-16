# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Check a rendered UI against the ui-check rules, one state at a time.

Usage: uv run ui_check.py <ui.toml> [--out DIR]

Exit code: 0 no errors, 1 errors found, 2 config or browser problem.
Writes DIR/report.json and one PNG per state and screen size (default DIR: ui-check-out).
With one size the PNG is DIR/<state>.png; with several it is DIR/<state>@<width>x<height>.png.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

Severity = Literal["error", "warning"]
Role = Literal["detail", "ref"]

RAW_TOKENS = ("[object Object]", "[]", "{}", "undefined", "null", "NaN", "None")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
DEFAULT_VIEWPORT = (1440, 900)
# Japanese predicate endings: dictionary form, past, negative, polite, progressive.
# A label ending this way reads as a sentence, not a state name.
SENTENCE_END = re.compile(r"(?:[ぁ-ん一-龥][うくぐすつぬぶむる]|た|だ|ない|ます|です|ている|ていない)$")


@dataclass(frozen=True)
class State:
    name: str
    url: str
    select: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Config:
    accent_colors: tuple[tuple[int, int, int], ...]
    max_accent_per_state: int
    label_selector: str
    glossary: tuple[tuple[str, str], ...]
    states: tuple[State, ...]  # never empty
    viewports: tuple[tuple[int, int], ...] = (DEFAULT_VIEWPORT,)  # never empty; width and height >= 1


@dataclass(frozen=True)
class ConfigError:
    message: str


@dataclass(frozen=True, order=True)
class Issue:
    id: str
    role: Role


@dataclass(frozen=True)
class PageFacts:
    texts: tuple[str, ...]
    accent_regions: int
    issues: tuple[Issue, ...]
    labels: tuple[str, ...]
    overflow_px: int = 0  # how far the page runs past the right edge of the screen, >= 0


@dataclass(frozen=True)
class Unreachable:
    reason: str


@dataclass(frozen=True)
class Finding:
    state: str
    rule: str
    severity: Severity
    message: str


# --- config (boundary: raw TOML -> Config) ---


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))


def _resolve_url(url: str, base: Path) -> str:
    parts = urlsplit(url)
    if parts.scheme in ("http", "https", "file"):
        return url
    # Only the path is a file name; the query and fragment pass through untouched.
    uri = (base / parts.path).resolve().as_uri()
    query = f"?{parts.query}" if parts.query else ""
    fragment = f"#{parts.fragment}" if parts.fragment else ""
    return uri + query + fragment


def _parse_viewports(raw: object) -> tuple[tuple[int, int], ...] | ConfigError:
    def size(v: object) -> bool:
        return isinstance(v, int) and not isinstance(v, bool) and v >= 1

    if not isinstance(raw, list) or not raw or not all(
        isinstance(vp, list) and len(vp) == 2 and all(size(v) for v in vp) for vp in raw
    ):
        return ConfigError("render.viewports must be a non-empty list of [width, height] integer pairs")
    return tuple((w, h) for w, h in raw)


def parse_config(raw: dict, base: Path) -> Config | ConfigError:
    accent = raw.get("accent", {})
    colors = accent.get("colors", [])
    if not isinstance(colors, list) or not all(isinstance(c, str) and HEX.match(c) for c in colors):
        return ConfigError("accent.colors must be a list of #rrggbb strings")
    budget = accent.get("max_per_state", 0)
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        return ConfigError("accent.max_per_state must be an integer >= 0")

    glossary = raw.get("glossary", {})
    if not isinstance(glossary, dict) or not all(
        isinstance(v, str) and v.strip() for v in glossary.values()
    ):
        return ConfigError("glossary values must be non-empty strings")

    selector = raw.get("labels", {}).get("selector", "[data-ui-label]")
    if not isinstance(selector, str) or not selector:
        return ConfigError("labels.selector must be a non-empty string")

    viewports = _parse_viewports(raw.get("render", {}).get("viewports", [list(DEFAULT_VIEWPORT)]))
    if isinstance(viewports, ConfigError):
        return viewports

    raw_states = raw.get("states", [])
    if not isinstance(raw_states, list) or not raw_states:
        return ConfigError("at least one [[states]] entry is required")
    states: list[State] = []
    for entry in raw_states:
        name, url = entry.get("name"), entry.get("url")
        if not isinstance(name, str) or not name or not isinstance(url, str) or not url:
            return ConfigError(f"each state needs name and url: {entry!r}")
        select = entry.get("select", {})
        if not isinstance(select, dict) or not all(isinstance(v, str) for v in select.values()):
            return ConfigError(f"state {name}: select must map selectors to option values")
        states.append(State(name, _resolve_url(url, base), tuple(select.items())))
    if len({s.name for s in states}) != len(states):
        return ConfigError("state names must be unique")

    return Config(
        accent_colors=tuple(_hex_to_rgb(c) for c in colors),
        max_accent_per_state=budget,
        label_selector=selector,
        glossary=tuple(glossary.items()),
        states=tuple(states),
        viewports=viewports,
    )


def load_config(path: Path) -> Config | ConfigError:
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ConfigError(f"config not found: {path}")
    except tomllib.TOMLDecodeError as e:
        return ConfigError(f"{path}: {e}")
    return parse_config(raw, path.parent)


# --- rules (pure) ---


def _token_pattern(token: str) -> re.Pattern[str]:
    # Word-like tokens must stand alone so "nullable" or "Stalledness" do not match.
    if token[0].isalnum():
        return re.compile(rf"(?<![A-Za-z0-9_]){re.escape(token)}(?![A-Za-z0-9_])")
    return re.compile(re.escape(token))


def _raw_value_findings(state: str, f: PageFacts, cfg: Config) -> list[Finding]:
    tokens = RAW_TOKENS + tuple(k for k, _ in cfg.glossary)
    patterns = [(t, _token_pattern(t)) for t in tokens]
    out = []
    for text in f.texts:
        hits = [t for t, p in patterns if p.search(text)]
        if hits:
            out.append(Finding(state, "raw-value", "error", f"internal value {hits} shown in {text!r}"))
    return out


def _accent_findings(state: str, f: PageFacts, cfg: Config) -> list[Finding]:
    if f.accent_regions <= cfg.max_accent_per_state:
        return []
    msg = f"{f.accent_regions} accent regions, budget is {cfg.max_accent_per_state}"
    return [Finding(state, "accent-budget", "error", msg)]


def _detail_findings(state: str, f: PageFacts) -> list[Finding]:
    counts: dict[str, int] = {}
    for issue in f.issues:
        if issue.role == "detail":
            counts[issue.id] = counts.get(issue.id, 0) + 1
    return [
        Finding(state, "duplicate-detail", "error", f"issue {i} has {n} detail views; keep one and link the rest")
        for i, n in sorted(counts.items())
        if n > 1
    ]


def _label_findings(state: str, f: PageFacts, cfg: Config) -> list[Finding]:
    allowed = {v for _, v in cfg.glossary}
    out = [
        Finding(state, "unknown-label", "error", f"label {label!r} is not a glossary value")
        for label in f.labels
        if label not in allowed
    ]
    out += [
        Finding(state, "sentence-label", "warning", f"label {label!r} reads as a sentence; use a noun phrase")
        for label in dict.fromkeys(f.labels)
        if label in allowed and SENTENCE_END.search(label)
    ]
    return out


def _overflow_findings(state: str, f: PageFacts) -> list[Finding]:
    if f.overflow_px <= 0:
        return []
    return [Finding(state, "horizontal-overflow", "error", f"page runs {f.overflow_px}px past the right edge")]


def check_facts(state: str, f: PageFacts, cfg: Config) -> tuple[Finding, ...]:
    return tuple(
        _overflow_findings(state, f)
        + _raw_value_findings(state, f, cfg)
        + _accent_findings(state, f, cfg)
        + _detail_findings(state, f)
        + _label_findings(state, f, cfg)
    )


def coverage_findings(collected: list[tuple[str, PageFacts]]) -> tuple[Finding, ...]:
    """Warn when a rule had nothing to check in any state, so a pass is not mistaken for coverage."""
    out = []
    if not any(f.labels for _, f in collected):
        out.append(Finding("*", "no-labels-marked", "warning", "no element matched the label selector; unknown-label and sentence-label checked nothing"))
    if not any(f.issues for _, f in collected):
        out.append(Finding("*", "no-issues-marked", "warning", "no element has data-ui-issue; duplicate-detail checked nothing"))
    return tuple(out)


# --- browser (collects PageFacts) ---

COLLECT_JS = """
({accent, labelSelector}) => {
  const rgb = (s) => (s.match(/\\d+(\\.\\d+)?/g) || []).map(Number);
  const isAccent = (s) => {
    const [r, g, b, a] = rgb(s);
    if (a === 0) return false;
    return accent.some(([R, G, B]) => R === r && G === g && B === b);
  };
  const visible = (el) => el.checkVisibility({checkOpacity: true, checkVisibilityCSS: true});
  const ownText = (el) => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());

  const texts = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const t = n.textContent.trim();
    const p = n.parentElement;
    if (!t || !p || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(p.tagName) || !visible(p)) continue;
    if (p.closest('[data-ui-raw]')) continue;
    texts.push(t);
  }

  let accentRegions = 0;
  for (const el of document.body.querySelectorAll('*')) {
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    const ps = el.parentElement ? getComputedStyle(el.parentElement) : null;
    const bg = isAccent(cs.backgroundColor) && !(ps && isAccent(ps.backgroundColor));
    const fg = ownText(el) && isAccent(cs.color) && !(ps && isAccent(ps.color));
    // Borders are not inherited, so each accent border is its own region.
    const edge = ['Top', 'Right', 'Bottom', 'Left'].some(
      (side) => parseFloat(cs[`border${side}Width`]) > 0 && cs[`border${side}Style`] !== 'none'
        && isAccent(cs[`border${side}Color`]));
    // SVG paint is inherited; count it where it starts.
    const paint = (prop) => isAccent(cs[prop]) && !(ps && isAccent(ps[prop]));
    const svg = el instanceof SVGElement && !(el instanceof SVGSVGElement)
      && (paint('fill') || (paint('stroke') && parseFloat(cs.strokeWidth) > 0));
    if (bg || fg || edge || svg) accentRegions += 1;
  }

  const issues = [...document.querySelectorAll('[data-ui-issue]')]
    .filter(visible)
    .map(el => ({id: el.dataset.uiIssue, role: el.dataset.uiIssueRole === 'detail' ? 'detail' : 'ref'}));
  const labels = [...document.querySelectorAll(labelSelector)]
    .filter(visible)
    .map(el => el.textContent.trim());
  const doc = document.documentElement;
  const overflowPx = Math.max(0, doc.scrollWidth - doc.clientWidth);
  return {texts, accentRegions, issues, labels, overflowPx};
}
"""


def _launch(p):
    try:
        return p.chromium.launch()
    except Exception:
        # The bundled Chromium may be missing; fall back to an installed Chrome.
        return p.chromium.launch(channel="chrome")


def _collect_state(page, state: State, cfg: Config, shot: Path | None) -> PageFacts | Unreachable:
    from playwright.sync_api import Error as PlaywrightError

    try:
        page.goto(state.url, timeout=15_000)
        page.wait_for_load_state("networkidle", timeout=15_000)
        for selector, value in state.select:
            page.select_option(selector, value, timeout=3_000)
    except PlaywrightError as e:
        return Unreachable(str(e).splitlines()[0])
    page.wait_for_timeout(100)
    raw = page.evaluate(
        COLLECT_JS,
        {"accent": [list(c) for c in cfg.accent_colors], "labelSelector": cfg.label_selector},
    )
    if shot is not None:
        page.screenshot(path=str(shot), full_page=True)
    return PageFacts(
        texts=tuple(raw["texts"]),
        accent_regions=raw["accentRegions"],
        issues=tuple(Issue(i["id"], i["role"]) for i in raw["issues"]),
        labels=tuple(raw["labels"]),
        overflow_px=int(raw["overflowPx"]),
    )


def run_label(state: State, viewport: tuple[int, int], cfg: Config) -> str:
    """The name a state's result and screenshot carry: the state alone when there is one screen size."""
    if len(cfg.viewports) == 1:
        return state.name
    return f"{state.name}@{viewport[0]}x{viewport[1]}"


def collect_all(cfg: Config, out: Path | None) -> list[tuple[str, PageFacts | Unreachable]]:
    """Render each state once per screen size, states inside sizes in config order.

    Raises only when the browser itself cannot start.
    """
    from playwright.sync_api import sync_playwright

    results: list[tuple[str, PageFacts | Unreachable]] = []
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            for width, height in cfg.viewports:
                page = browser.new_page(viewport={"width": width, "height": height})
                for state in cfg.states:
                    label = run_label(state, (width, height), cfg)
                    shot = out / f"{label}.png" if out is not None else None
                    results.append((label, _collect_state(page, state, cfg, shot)))
                page.close()
        finally:
            browser.close()
    return results


# --- CLI ---


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", type=Path)
    ap.add_argument("--out", type=Path, default=Path("ui-check-out"))
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    if isinstance(cfg, ConfigError):
        print(f"config error: {cfg.message}", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        results = collect_all(cfg, args.out)
    except Exception as e:  # the browser could not start: an environment problem, not a UI finding
        print(f"browser error: {e}", file=sys.stderr)
        return 2

    collected = [(n, f) for n, f in results if isinstance(f, PageFacts)]
    findings = [
        Finding(n, "state-unreachable", "error", f"could not reach this state: {r.reason}")
        for n, r in results
        if isinstance(r, Unreachable)
    ]
    findings += [x for name, f in collected for x in check_facts(name, f, cfg)]
    findings += coverage_findings(collected)
    report = {
        "states": [
            {"name": n, "accent_regions": f.accent_regions, "labels": len(f.labels), "issues": len(f.issues)}
            for n, f in collected
        ],
        "findings": [asdict(x) for x in findings],
    }
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for x in findings:
        print(f"{x.severity:7} {x.state:12} {x.rule:16} {x.message}")
    errors = sum(1 for x in findings if x.severity == "error")
    print(f"{errors} errors, {len(findings) - errors} warnings; evidence in {args.out}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

"""ui_check.py の仕様。

実行: uv run --with pytest --with hypothesis --with playwright pytest design/ui-check/scripts/ui_check_test.py

性質:
- P1 表示テキストに内部の値（[] {} null undefined NaN None [object Object]、用語集のキー）があればエラー
- P2 強調色の領域の数が場面ごとの上限を超えればエラー
- P3 1 つの場面で、同じ異常 ID の詳細表示が 2 つ以上あればエラー
- P4 ラベルの文字が用語集の表示名に無ければエラー。表示名が動詞や文で終われば警告
- P5 終了コードは、エラーがあれば 1、無ければ 0、設定の不備なら 2。警告は終了コードを変えない
- P6 どの場面にもラベルの印（または異常の印）が無ければ、その検査が空振りしたと警告する
- P8 場面に届かない（選択肢が無い、ページが開けない）ときは、その場面を state-unreachable のエラーにし、残りの場面を検査する
- P7 生の値の表示（[data-ui-raw] の中）は P1 の対象外。強調色は背景、文字、枠線、SVG の fill と stroke で数える
- P9 相対の URL の ? 以降と # 以降は、変えずに file の URL に残る
- P10 [render] viewports の大きさごとに、すべての場面を描画する。指定が無ければ 1440 x 900 だけ。
  大きさが 2 つ以上なら、結果と画像の名前は <場面>@<幅>x<高さ> になる
- P11 ページの幅が画面の幅を超えれば horizontal-overflow のエラー
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ui_check import (
    Config,
    ConfigError,
    Issue,
    PageFacts,
    check_facts,
    coverage_findings,
    collect_all,
    load_config,
    main,
    parse_config,
)

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"

BASE = {
    "accent": {"colors": ["#d92d20"], "max_per_state": 2},
    "glossary": {"Paused": "一時停止中", "Online": "接続中", "Empty": "用紙切れ"},
    "states": [{"name": "s", "url": "good.html"}],
}


def config(**override: object) -> Config:
    raw = {**BASE, **override}
    parsed = parse_config(raw, FIXTURES)
    assert isinstance(parsed, Config), parsed
    return parsed


def facts(
    texts: tuple[str, ...] = (),
    accent_regions: int = 0,
    issues: tuple[Issue, ...] = (),
    labels: tuple[str, ...] = (),
    overflow_px: int = 0,
) -> PageFacts:
    return PageFacts(
        texts=texts, accent_regions=accent_regions, issues=issues, labels=labels, overflow_px=overflow_px
    )


def rules(findings, severity: str) -> list[str]:
    return [f.rule for f in findings if f.severity == severity]


# --- P1 内部の値 ---


@pytest.mark.parametrize(
    "text",
    ["用紙が見えない（読めた用紙 []）", "undefined", "残り NaN m", "値 null", "{}", "None", "[object Object]"],
)
def test_raw_value_is_error(text: str) -> None:
    found = check_facts("s", facts(texts=(text,)), config())
    assert rules(found, "error") == ["raw-value"]


def test_glossary_key_in_text_is_error() -> None:
    found = check_facts("s", facts(texts=("プリンター Paused",)), config())
    assert rules(found, "error") == ["raw-value"]


@pytest.mark.parametrize("text", ["ジョブ J-0012 は 12 ページ", "Pausedness", "nullable の説明", "一時停止中"])
def test_ordinary_text_is_not_raw_value(text: str) -> None:
    assert check_facts("s", facts(texts=(text,)), config()) == ()


SAFE = st.text(alphabet="あいうえお用紙印刷停止中0123456789 -:（）", max_size=40)
TOKENS = st.sampled_from(["[]", "{}", "null", "undefined", "NaN", "None", "[object Object]", "Paused"])


@given(SAFE)
def test_property_safe_text_has_no_finding(text: str) -> None:
    assert check_facts("s", facts(texts=(text,)), config()) == ()


@given(SAFE, TOKENS, SAFE)
def test_property_token_between_spaces_is_found(left: str, token: str, right: str) -> None:
    found = check_facts("s", facts(texts=(f"{left} {token} {right}",)), config())
    assert "raw-value" in rules(found, "error")


# --- P2 強調色の予算 ---


@pytest.mark.parametrize(("regions", "expected"), [(0, []), (2, []), (3, ["accent-budget"])])
def test_accent_budget(regions: int, expected: list[str]) -> None:
    found = check_facts("s", facts(accent_regions=regions), config())
    assert rules(found, "error") == expected


@given(st.integers(min_value=0, max_value=50), st.integers(min_value=0, max_value=50))
def test_property_accent_error_iff_over_budget(regions: int, budget: int) -> None:
    cfg = config(accent={"colors": ["#d92d20"], "max_per_state": budget})
    found = check_facts("s", facts(accent_regions=regions), cfg)
    assert ("accent-budget" in rules(found, "error")) == (regions > budget)


# --- P3 異常の詳細は 1 か所 ---


def test_two_details_of_same_issue_is_error() -> None:
    issues = (Issue("I-1", "detail"), Issue("I-1", "detail"), Issue("I-1", "ref"))
    found = check_facts("s", facts(issues=issues), config())
    assert rules(found, "error") == ["duplicate-detail"]


def test_one_detail_and_refs_is_fine() -> None:
    issues = (Issue("I-1", "detail"), Issue("I-1", "ref"), Issue("I-2", "detail"), Issue("I-2", "ref"))
    assert check_facts("s", facts(issues=issues), config()) == ()


# --- P4 ラベル ---


def test_label_outside_glossary_is_error() -> None:
    found = check_facts("s", facts(labels=("止まっている", "一時停止中")), config())
    assert rules(found, "error") == ["unknown-label"]


@pytest.mark.parametrize("label", ["止まっている", "取り消した", "読めない", "受付へ向かう", "確認します"])
def test_sentence_like_glossary_value_is_warning(label: str) -> None:
    cfg = config(glossary={"X": label})
    found = check_facts("s", facts(labels=(label,)), cfg)
    assert rules(found, "error") == []
    assert rules(found, "warning") == ["sentence-label"]


@pytest.mark.parametrize("label", ["一時停止中", "印刷待ち", "送信済み", "用紙切れ", "取り消し", "欠品"])
def test_noun_glossary_value_has_no_warning(label: str) -> None:
    cfg = config(glossary={"X": label})
    assert check_facts("s", facts(labels=(label,)), cfg) == ()


# --- P6 空振りの警告 ---


def test_no_marked_labels_or_issues_anywhere_is_warning() -> None:
    found = coverage_findings([("a", facts(texts=("x",))), ("b", facts())])
    assert sorted(f.rule for f in found) == ["no-issues-marked", "no-labels-marked"]
    assert all(f.severity == "warning" for f in found)


def test_marks_in_any_state_silence_coverage_warning() -> None:
    found = coverage_findings(
        [("a", facts(labels=("接続中",))), ("b", facts(issues=(Issue("I-1", "detail"),)))]
    )
    assert found == ()


# --- 設定 ---


@pytest.mark.parametrize(
    "override",
    [
        {"states": []},
        {"accent": {"colors": ["#d92d20"], "max_per_state": -1}},
        {"accent": {"colors": ["red"], "max_per_state": 1}},
        {"states": [{"name": "s"}]},
        {"glossary": {"X": ""}},
    ],
)
def test_invalid_config_is_config_error(override: dict) -> None:
    assert isinstance(parse_config({**BASE, **override}, FIXTURES), ConfigError)


def test_relative_url_resolves_against_config_dir() -> None:
    cfg = config()
    assert cfg.states[0].url == (FIXTURES / "good.html").as_uri()


def test_relative_url_keeps_query_and_fragment() -> None:
    cfg = config(states=[{"name": "s", "url": "good.html?state=alert#top"}])
    assert cfg.states[0].url == (FIXTURES / "good.html").as_uri() + "?state=alert#top"


@given(st.from_regex(r"[a-z0-9_-]{1,8}=[a-z0-9_-]{1,8}(&[a-z0-9_-]{1,8}=[a-z0-9_-]{1,8})?", fullmatch=True))
def test_property_relative_query_is_kept_verbatim(query: str) -> None:
    cfg = config(states=[{"name": "s", "url": f"good.html?{query}"}])
    assert cfg.states[0].url == (FIXTURES / "good.html").as_uri() + "?" + query


def test_viewports_default_to_one_desktop_size() -> None:
    assert config().viewports == ((1440, 900),)


def test_viewports_are_read_in_order() -> None:
    cfg = config(render={"viewports": [[390, 844], [1920, 1080]]})
    assert cfg.viewports == ((390, 844), (1920, 1080))


@pytest.mark.parametrize(
    "viewports",
    [[], [[0, 900]], [[390]], [[390, 844, 1]], [[1.5, 900]], [[True, 900]], "390x844", [["390", "844"]]],
)
def test_invalid_viewports_are_config_error(viewports: object) -> None:
    assert isinstance(parse_config({**BASE, "render": {"viewports": viewports}}, FIXTURES), ConfigError)


def test_load_config_reports_missing_file(tmp_path: Path) -> None:
    assert isinstance(load_config(tmp_path / "nope.toml"), ConfigError)


# --- P11 横のはみ出し ---


@given(st.integers(min_value=0, max_value=5000))
def test_property_overflow_error_iff_page_is_wider(overflow: int) -> None:
    found = check_facts("s", facts(overflow_px=overflow), config())
    assert rules(found, "error") == (["horizontal-overflow"] if overflow > 0 else [])


# --- ブラウザで集める事実（P1〜P4 の入力） ---


@pytest.fixture(scope="module")
def bad_facts() -> PageFacts:
    cfg = config(states=[{"name": "bad", "url": "bad.html"}])
    ((_, collected),) = collect_all(cfg, out=None)
    return collected


def test_collect_visible_texts_only(bad_facts: PageFacts) -> None:
    joined = "\n".join(bad_facts.texts)
    assert "（読めた用紙 []）" in joined
    assert "undefined" in joined
    assert "null" not in joined


def test_collect_counts_accent_regions_without_nested_double_count(bad_facts: PageFacts) -> None:
    # 背景 3、文字 2、SVG の stroke 1、枠線 1
    assert bad_facts.accent_regions == 7


def test_collect_skips_raw_value_views(bad_facts: PageFacts) -> None:
    assert not any('"job": null' in t for t in bad_facts.texts)


def test_collect_issues_and_labels(bad_facts: PageFacts) -> None:
    assert sorted(bad_facts.issues) == sorted(
        [Issue("I-1", "detail"), Issue("I-1", "detail"), Issue("I-1", "ref")]
    )
    assert bad_facts.labels == ("止まっている", "Paused")


def test_collect_opens_relative_url_with_query() -> None:
    cfg = config(states=[{"name": "q", "url": "query.html?state=alert"}])
    ((_, collected),) = collect_all(cfg, out=None)
    assert isinstance(collected, PageFacts), collected
    assert "状態 alert" in collected.texts


# --- P5 終了コードと証跡 ---


def test_main_reports_error_only_in_the_failing_state(tmp_path: Path) -> None:
    code = main([str(FIXTURES / "ui.toml"), "--out", str(tmp_path)])
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    errors = [f for f in report["findings"] if f["severity"] == "error"]
    assert code == 1
    assert [(f["state"], f["rule"]) for f in errors] == [("alert", "raw-value")]
    assert (tmp_path / "normal.png").exists()
    assert (tmp_path / "alert.png").exists()
    assert report["states"][0] == {"name": "normal", "accent_regions": 1, "labels": 2, "issues": 2}


def test_main_returns_zero_without_errors(tmp_path: Path) -> None:
    cfg = tmp_path / "ui.toml"
    cfg.write_text(
        (FIXTURES / "ui.toml").read_text(encoding="utf-8").split("[[states]]")[0]
        + f'[[states]]\nname = "normal"\nurl = "{(FIXTURES / "good.html").as_uri()}"\n',
        encoding="utf-8",
    )
    assert main([str(cfg), "--out", str(tmp_path / "out")]) == 0


def test_unreachable_state_is_error_and_others_still_run(tmp_path: Path) -> None:
    cfg = tmp_path / "ui.toml"
    good = (FIXTURES / "good.html").as_uri()
    cfg.write_text(
        '[accent]\ncolors = ["#d92d20"]\nmax_per_state = 2\n'
        '[glossary]\nPaused = "一時停止中"\nOnline = "接続中"\n'
        f'[[states]]\nname = "missing"\nurl = "{good}"\nselect = {{ "#scene" = "nope" }}\n'
        f'[[states]]\nname = "normal"\nurl = "{good}"\n',
        encoding="utf-8",
    )
    code = main([str(cfg), "--out", str(tmp_path / "out")])
    report = json.loads((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))
    errors = [(f["state"], f["rule"]) for f in report["findings"] if f["severity"] == "error"]
    assert code == 1
    assert errors == [("missing", "state-unreachable")]
    assert [st["name"] for st in report["states"]] == ["normal"]


def test_main_returns_two_on_config_error(tmp_path: Path) -> None:
    assert main([str(tmp_path / "missing.toml"), "--out", str(tmp_path)]) == 2


# --- P10 画面の大きさ ---


def test_main_renders_each_state_at_each_viewport(tmp_path: Path) -> None:
    cfg = tmp_path / "ui.toml"
    query = (FIXTURES / "query.html").as_uri()
    cfg.write_text(
        '[render]\nviewports = [[390, 844], [1440, 900]]\n'
        '[accent]\ncolors = ["#d92d20"]\nmax_per_state = 2\n'
        f'[[states]]\nname = "wide"\nurl = "{query}?state=wide"\n',
        encoding="utf-8",
    )
    code = main([str(cfg), "--out", str(tmp_path / "out")])
    report = json.loads((tmp_path / "out" / "report.json").read_text(encoding="utf-8"))
    errors = [(f["state"], f["rule"]) for f in report["findings"] if f["severity"] == "error"]
    assert code == 1
    assert [st["name"] for st in report["states"]] == ["wide@390x844", "wide@1440x900"]
    assert errors == [("wide@390x844", "horizontal-overflow")]
    assert (tmp_path / "out" / "wide@390x844.png").exists()
    assert (tmp_path / "out" / "wide@1440x900.png").exists()

"""Tests for tools/validate.py. Run from the repo root: python3 -m pytest tests"""
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("validate", os.path.join(ROOT, "tools", "validate.py"))
validate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate)

with open(os.path.join(ROOT, "data", "today.json"), encoding="utf-8") as f:
    TODAY = json.load(f)


def run(tmp_path, data, **kw):
    p = tmp_path / "today.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    kw.setdefault("pages", False)
    return validate.validate(str(p), **kw)


def errors_about(report, text):
    return [x for x in report.errors if text in x]


def warnings_about(report, text):
    return [x for x in report.warnings if text in x]


def test_committed_data_and_pages_pass():
    report = validate.validate(os.path.join(ROOT, "data", "today.json"))
    assert report.errors == []


def test_cli_exit_codes(tmp_path, capsys):
    assert validate.main([]) == 0
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert validate.main([str(bad), "--no-pages"]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_bad_date_argument_is_rejected():
    with pytest.raises(SystemExit):
        validate.main(["--date", "12/02/2026"])


def test_missing_section_and_field(tmp_path):
    data = copy.deepcopy(TODAY)
    del data["nm"]
    del data["east_texas"]["headline"]
    r = run(tmp_path, data)
    assert errors_about(r, "missing section 'nm'")
    assert errors_about(r, "missing text 'headline'")


def test_wrong_types_that_would_crash_render(tmp_path):
    data = copy.deepcopy(TODAY)
    data["nm"]["snowpack"][0]["depth"] = 14          # render escapes it as text
    data["east_texas"]["facts"][0]["v"] = None
    data["nm"]["panels"][0]["paras"] = ["ok", 3]
    r = run(tmp_path, data)
    assert errors_about(r, "nm.snowpack[0].depth: should be text")
    assert errors_about(r, "east_texas.facts[0].v: should be text")
    assert errors_about(r, "nm.panels[0].paras[1]")


def test_unknown_icon_and_style(tmp_path):
    data = copy.deepcopy(TODAY)
    data["east_texas"]["hourly"][0]["icon"] = "sunny"
    data["nm"]["hero"][0]["style"] = "huge"
    data["nm"]["chips"][0]["kind"] = "danger"
    data["nm"]["days"][0]["icon"] = ["snow"]  # not even text
    r = run(tmp_path, data)
    assert errors_about(r, "east_texas.hourly[0].icon")
    assert errors_about(r, "nm.hero[0].style")
    assert warnings_about(r, "nm.chips[0].kind")
    assert errors_about(r, "nm.days[0].icon")


def test_degree_sign_and_bad_pop(tmp_path):
    data = copy.deepcopy(TODAY)
    data["east_texas"]["hi"] = "72°"
    data["nm"]["towns"][0]["pop"] = "60%"
    data["nm"]["towns"][1]["pop"] = 140
    del data["nm"]["towns"][2]["pop"]
    r = run(tmp_path, data)
    assert errors_about(r, "would show twice")
    assert errors_about(r, "nm.towns[0].pop")
    assert errors_about(r, "140 is not a percent")
    assert errors_about(r, "nm.towns[2]: missing 'pop'")


def test_table_rows_and_key_rows(tmp_path):
    data = copy.deepcopy(TODAY)
    t = data["nm"]["tables"][0]
    t["rows"][0] = t["rows"][0][:1]
    t["key_rows"] = [len(t["rows"])]
    t["rows"][1].append({"name": "x"})
    r = run(tmp_path, data)
    assert errors_about(r, "nm.tables[0].rows[0]: has 1 cells but the table has 2 columns")
    assert errors_about(r, "nm.tables[0].key_rows")
    assert errors_about(r, "only the first cell")


def test_weekday_must_match_date(tmp_path):
    data = copy.deepcopy(TODAY)
    # same date as the NM page, wrong weekday (built from today's data so the test doesn't age)
    weekday, rest = data["nm"]["date_label"].split(", ", 1)
    wrong = "Monday" if weekday != "Monday" else "Tuesday"
    data["east_texas"]["date_label"] = f"{wrong}, {rest}"
    r = run(tmp_path, data)
    assert errors_about(r, f"{rest} is a {weekday}")
    assert warnings_about(r, "East Texas is dated") == []  # same date, wrong weekday


def test_expected_date(tmp_path):
    r = run(tmp_path, TODAY, expect=dt.date(2026, 12, 3))
    assert len(errors_about(r, "is not Thursday, Dec 3, 2026")) == 2


def test_unparsed_date_label_is_a_warning(tmp_path):
    data = copy.deepcopy(TODAY)
    data["nm"]["date_label"] = "Today"
    data["east_texas"]["date_label"] = "Wednesday, December 2, 2026"  # long month name is fine
    r = run(tmp_path, data)
    assert r.errors == []
    assert warnings_about(r, "nm.date_label")
    assert not warnings_about(r, "east_texas.date_label")


def sha(word):
    return hashlib.sha256(word.encode()).hexdigest()


def test_private_words_fail(tmp_path, monkeypatch):
    # stand-in words, so the tests don't spell out the real ones either
    monkeypatch.setattr(validate, "PRIVATE_HASHES", {sha("zebra"), sha("blue moose")})
    data = copy.deepcopy(TODAY)
    data["nm"]["panels"][0]["paras"].append("Snow at the Blue  Moose lodge.")
    data["east_texas"]["summary"] += " Zebras too."
    data["east_texas"]["headline"] += " Zebrafish and moose are fine."
    r = run(tmp_path, data)
    assert errors_about(r, "nm.panels[0].paras[2]: contains the private word 'blue moose'")
    assert errors_about(r, "east_texas.summary: contains the private word 'zebra'")
    assert not errors_about(r, "east_texas.headline")


def test_private_words_in_pages(tmp_path, monkeypatch):
    monkeypatch.setattr(validate, "PRIVATE_HASHES", {sha("weather")})
    r = validate.validate(os.path.join(ROOT, "data", "today.json"))
    assert errors_about(r, "index.html: contains the private word 'weather'")


def test_placeholder_and_count_warnings(tmp_path):
    data = copy.deepcopy(TODAY)
    et = data["east_texas"]
    et["facts"][1]["v"] = "None"
    et["facts"].append({"k": "a", "v": "b", "p": "c"})
    et["hourly"] = et["hourly"][:4]
    et["chips"][0]["text"] = "x" * 45
    et["typo_key"] = 1
    r = run(tmp_path, data)
    assert r.errors == []
    assert warnings_about(r, "placeholder text 'None'")
    assert warnings_about(r, "only the first 4 are shown")
    assert warnings_about(r, "will show gaps")
    assert warnings_about(r, "may not fit a small phone")
    assert warnings_about(r, "unknown key 'typo_key'")


def test_stale_pages_are_caught(tmp_path):
    data = copy.deepcopy(TODAY)
    data["east_texas"]["headline"] = "Something new"
    r = run(tmp_path, data, pages=True)
    assert errors_about(r, "east-texas/index.html")
    assert not errors_about(r, "nm-mountains/index.html")


def test_broken_local_link(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "a.css").write_text("", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "index.html").write_text("", encoding="utf-8")
    page = tmp_path / "index.html"
    page.write_text('<link href="assets/a.css"><a href="sub/">x</a><a href="#top">t</a>'
                    '<a href="https://example.com/">e</a>\n<img src="assets/missing.svg">'
                    '<a href="../outside.html">o</a>', encoding="utf-8")
    monkeypatch.setattr(validate, "ROOT", str(tmp_path))
    report = validate.Report()
    validate.check_links(report, str(page))
    assert len(report.errors) == 2
    assert "index.html:2" in report.errors[0] and "missing.svg" in report.errors[0]
    assert "outside.html" in report.errors[1]


def test_render_crash_is_reported(tmp_path, monkeypatch):
    real = validate.load_render

    def broken():
        mod = real()
        def boom(d):
            raise KeyError("x")
        mod.nm = boom
        return mod

    monkeypatch.setattr(validate, "load_render", broken)
    r = validate.validate(os.path.join(ROOT, "data", "today.json"))
    assert errors_about(r, "nm-mountains/index.html: tools/render.py failed: KeyError")

#!/usr/bin/env python3
"""Check data/today.json and the built pages before they are pushed.

Usage (from the repo root):
    python3 tools/validate.py [data/today.json] [--date YYYY-MM-DD] [--no-pages]

Errors (exit code 1) are things that would crash tools/render.py, publish a wrong
or broken page, or leak a private word. Warnings are printed but do not fail:
they point at text that will be cut off or may not fit on a phone.

Checks:
  - every field tools/render.py reads is present and has the right type
  - icons, chip kinds and hero styles are ones the page knows how to draw
  - each table row has one cell per column and key_rows point at real rows
  - the weekday in each date_label matches its date (and --date, if given)
  - none of the private words appears in the data or the pages (they are stored below
    as SHA-256 hashes so this public repo doesn't spell them out; a one- or two-word
    phrase, matched case-insensitively, with a plural "s" allowed)
  - east-texas/ and nm-mountains/ match what tools/render.py builds from the data
    (skip with --no-pages), and local links and images on every page exist
Standard library only.
"""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# sha256 of each private word or phrase, lowercase, words separated by one space
PRIVATE_HASHES = {
    "2764182d02bee1c55fc0e2f5625a0fd6ace4657666920e3049ce31e6bbf7ff9b",
    "4dce80f220b842e07845ffa20d0eb0415b40dfe8b89b982d768d500c5fabf669",
    "e2dbc1e3ae97ea681345a62303256b0d83e388cce0153ffd211d3864a40f21b5",
}
PLACEHOLDER = re.compile(r"^\s*(none|n/?a|tbd|todo|unknown|not checked|no issues( listed)?|-+|—)\s*\.?\s*$", re.I)
CHIP_KINDS = {"", "watch", "cold"}
HERO_STYLES = {"hi", "lo", "big-cold", "side"}
TEMP_KINDS = {"", "h", "l"}
LONG_CHIP = 40  # chips don't wrap; longer text may not fit a 360 px phone
PAGES = (("east-texas", "east_texas"), ("nm-mountains", "nm"))

COMMON_KEYS = {"date_label", "issued", "chips", "headline", "summary", "days", "panels", "sources", "tables"}
ET_KEYS = COMMON_KEYS | {"hi", "lo", "hi_label", "lo_label", "rain_note", "hourly", "hourly_title", "days_note", "facts"}
NM_KEYS = COMMON_KEYS | {"hero", "town_cols", "towns", "town_title", "snowpack", "snow_note",
                         "ski", "ski_title", "ski_col", "ski_note"}


def load_render():
    sys.dont_write_bytecode = True  # don't leave tools/__pycache__ behind for a routine to commit
    spec = importlib.util.spec_from_file_location("render", os.path.join(HERE, "render.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, path, msg):
        self.errors.append(f"{path}: {msg}")

    def warn(self, path, msg):
        self.warnings.append(f"{path}: {msg}")


def known(v, allowed):
    return isinstance(v, str) and v in allowed


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


class Checker:
    def __init__(self, report, icons):
        self.r, self.icons = report, icons

    # --- field helpers -------------------------------------------------
    def obj(self, v, path):
        if not isinstance(v, dict):
            self.r.err(path, f"should be an object, got {type(v).__name__}")
            return False
        return True

    def lst(self, d, key, path, required=True, min_len=0):
        if key not in d:
            if required:
                self.r.err(path, f"missing list '{key}'")
            return []
        v = d[key]
        if not isinstance(v, list):
            self.r.err(f"{path}.{key}", f"should be a list, got {type(v).__name__}")
            return []
        if len(v) < min_len:
            self.r.err(f"{path}.{key}", f"needs at least {min_len} item(s), has {len(v)}")
        return v

    def text(self, d, key, path, required=True):
        if key not in d:
            if required:
                self.r.err(path, f"missing text '{key}'")
            return None
        v = d[key]
        if not isinstance(v, str):
            self.r.err(f"{path}.{key}", f"should be text, got {type(v).__name__} {v!r}")
            return None
        if required and not v.strip():
            self.r.err(f"{path}.{key}", "is empty")
        elif PLACEHOLDER.match(v):
            self.r.warn(f"{path}.{key}", f"placeholder text {v!r}; say something informative instead")
        return v

    def temp(self, d, key, path, required=True):
        """A temperature the template prints with its own degree sign."""
        if key not in d:
            if required:
                self.r.err(path, f"missing temperature '{key}'")
            return
        v = d[key]
        if v is None and not required:
            return
        if is_num(v):
            return
        if isinstance(v, str) and v.strip():
            if "°" in v:
                self.r.err(f"{path}.{key}", f"{v!r} has a degree sign; the page adds one, so it would show twice")
            return
        self.r.err(f"{path}.{key}", f"should be a number, got {v!r}")

    def icon(self, d, path):
        v = d.get("icon")
        if not known(v, self.icons):
            self.r.err(f"{path}.icon", f"{v!r} is not a known icon ({', '.join(sorted(self.icons))}); "
                       "the page would quietly show partly cloudy")

    def keys(self, d, allowed, path):
        for k in d:
            if k not in allowed:
                self.r.warn(path, f"unknown key '{k}' (typo?); the page ignores it")

    # --- shared blocks -------------------------------------------------
    def date_label(self, d, path, expect):
        label = self.text(d, "date_label", path)
        if not label:
            return None
        cleaned = re.sub(r"\s+", " ", label.strip().replace("Sept ", "Sep "))
        for fmt in ("%A, %b %d, %Y", "%A, %B %d, %Y"):
            try:
                when = dt.datetime.strptime(cleaned, fmt).date()
                break
            except ValueError:
                continue
        else:
            self.r.warn(f"{path}.date_label", f"{label!r} is not like 'Wednesday, Dec 2, 2026'; date not checked")
            return None
        if when.strftime("%A") != cleaned.split(",")[0]:
            self.r.err(f"{path}.date_label", f"{label!r}: {when:%b} {when.day}, {when.year} is a {when:%A}")
        if expect and when != expect:
            self.r.err(f"{path}.date_label", f"{label!r} is not {expect:%A, %b} {expect.day}, {expect.year}")
        return when

    def chips(self, d, path):
        items = self.lst(d, "chips", path, min_len=1)
        if len(items) > 3:
            self.r.warn(f"{path}.chips", f"{len(items)} chips; only the first 3 are shown")
        for i, c in enumerate(items):
            p = f"{path}.chips[{i}]"
            if not self.obj(c, p):
                continue
            t = self.text(c, "text", p)
            kind = c.get("kind", "")
            if not known(kind, CHIP_KINDS):
                self.r.warn(f"{p}.kind", f"{kind!r} has no style; use one of {sorted(CHIP_KINDS)}")
            if t and len(t) > LONG_CHIP:
                self.r.warn(f"{p}.text", f"{len(t)} characters; chips over {LONG_CHIP} may not fit a small phone")
            self.keys(c, {"text", "kind"}, p)

    def days(self, d, path):
        for i, day in enumerate(self.lst(d, "days", path, min_len=1)):
            p = f"{path}.days[{i}]"
            if not self.obj(day, p):
                continue
            self.text(day, "day", p)
            self.text(day, "text", p)
            self.icon(day, p)
            if "hi" in day or "lo" in day:
                self.temp(day, "hi", p, required=False)
                self.temp(day, "lo", p, required=False)
            else:
                self.text(day, "temp_text", p)
                if not known(day.get("temp_kind", ""), TEMP_KINDS):
                    self.r.warn(f"{p}.temp_kind", f"{day['temp_kind']!r} has no style; use 'h', 'l' or leave it out")
            self.keys(day, {"day", "icon", "hi", "lo", "temp_text", "temp_kind", "flag", "text"}, p)

    def panels(self, d, path):
        for i, pn in enumerate(self.lst(d, "panels", path)):
            p = f"{path}.panels[{i}]"
            if not self.obj(pn, p):
                continue
            self.text(pn, "kicker", p)
            self.text(pn, "title", p)
            for j, para in enumerate(self.lst(pn, "paras", p, required=False)):
                if not isinstance(para, str):
                    self.r.err(f"{p}.paras[{j}]", f"should be text, got {type(para).__name__}")
            self.keys(pn, {"kicker", "title", "paras"}, p)

    def tables(self, d, path):
        for i, t in enumerate(self.lst(d, "tables", path, required=False)):
            p = f"{path}.tables[{i}]"
            if not self.obj(t, p):
                continue
            self.text(t, "kicker", p)
            self.text(t, "title", p)
            self.text(t, "note", p, required=False)
            cols = self.lst(t, "cols", p, min_len=1)
            for j, h in enumerate(cols):
                if not isinstance(h, str):
                    self.r.err(f"{p}.cols[{j}]", "should be text")
            rows = self.lst(t, "rows", p, min_len=1)
            for j, row in enumerate(rows):
                rp = f"{p}.rows[{j}]"
                if not isinstance(row, list):
                    self.r.err(rp, "should be a list of cells")
                    continue
                if cols and len(row) != len(cols):
                    self.r.err(rp, f"has {len(row)} cells but the table has {len(cols)} columns")
                if row and isinstance(row[0], dict):
                    self.text(row[0], "name", f"{rp}[0]")
                    self.text(row[0], "sub", f"{rp}[0]", required=False)
                for k, cell in enumerate(row):
                    if isinstance(cell, (dict, list)) and not (k == 0 and isinstance(cell, dict)):
                        self.r.err(f"{rp}[{k}]", "only the first cell may be a {name, sub} object")
                    elif isinstance(cell, str) and PLACEHOLDER.match(cell):
                        self.r.warn(f"{rp}[{k}]", f"placeholder text {cell!r}; say something informative instead")
            for k in self.lst(t, "key_rows", p, required=False):
                if not isinstance(k, int) or isinstance(k, bool) or not 0 <= k < len(rows):
                    self.r.err(f"{p}.key_rows", f"{k!r} is not a row number (0 to {len(rows) - 1})")
            self.keys(t, {"kicker", "title", "cols", "rows", "key_rows", "note"}, p)

    def common(self, d, path, expect):
        when = self.date_label(d, path, expect)
        for k in ("issued", "headline", "summary", "sources"):
            self.text(d, k, path)
        self.chips(d, path)
        self.days(d, path)
        self.panels(d, path)
        self.tables(d, path)
        return when

    # --- pages ---------------------------------------------------------
    def east_texas(self, d, expect):
        path = "east_texas"
        if not self.obj(d, path):
            return None
        when = self.common(d, path, expect)
        self.temp(d, "hi", path)
        self.temp(d, "lo", path)
        self.text(d, "rain_note", path)
        for k in ("hi_label", "lo_label", "hourly_title", "days_note"):
            self.text(d, k, path, required=False)
        hourly = self.lst(d, "hourly", path, min_len=1)
        if 0 < len(hourly) < 6:
            self.r.warn(f"{path}.hourly", f"{len(hourly)} hours; the strip has room for 6 and will show gaps")
        elif len(hourly) > 6:
            self.r.warn(f"{path}.hourly", f"{len(hourly)} hours; only the first 6 are shown")
        for i, h in enumerate(hourly):
            p = f"{path}.hourly[{i}]"
            if not self.obj(h, p):
                continue
            for k in ("time", "sky", "wind"):
                self.text(h, k, p)
            self.icon(h, p)
            self.temp(h, "temp", p)
            self.keys(h, {"time", "icon", "temp", "sky", "wind"}, p)
        facts = self.lst(d, "facts", path, min_len=1)
        if len(facts) > 4:
            self.r.warn(f"{path}.facts", f"{len(facts)} facts; only the first 4 are shown")
        elif 0 < len(facts) < 4:
            self.r.warn(f"{path}.facts", f"{len(facts)} facts; the row has room for 4")
        for i, f in enumerate(facts):
            p = f"{path}.facts[{i}]"
            if self.obj(f, p):
                for k in ("k", "v", "p"):
                    self.text(f, k, p)
                self.keys(f, {"k", "v", "p"}, p)
        self.keys(d, ET_KEYS, path)
        return when

    def nm(self, d, expect):
        path = "nm"
        if not self.obj(d, path):
            return None
        when = self.common(d, path, expect)
        for i, h in enumerate(self.lst(d, "hero", path, min_len=1)):
            p = f"{path}.hero[{i}]"
            if not self.obj(h, p):
                continue
            if not known(h.get("style"), HERO_STYLES):
                self.r.err(f"{p}.style", f"{h.get('style')!r} has no style; use one of {sorted(HERO_STYLES)}")
            self.text(h, "value", p)
            self.text(h, "label", p)
            self.keys(h, {"style", "value", "label"}, p)
        cols = self.lst(d, "town_cols", path, min_len=4)
        for j, c in enumerate(cols):
            if not isinstance(c, str):
                self.r.err(f"{path}.town_cols[{j}]", "should be text")
        self.text(d, "town_title", path, required=False)
        for i, t in enumerate(self.lst(d, "towns", path, min_len=1)):
            p = f"{path}.towns[{i}]"
            if not self.obj(t, p):
                continue
            self.text(t, "name", p)
            self.text(t, "elev", p)
            for k in ("d1_hi", "n1_lo", "d2_hi", "n2_lo"):
                self.temp(t, k, p)
            try:
                pop = int(t["pop"])
                if not 0 <= pop <= 100:
                    self.r.err(f"{p}.pop", f"{pop} is not a percent from 0 to 100")
            except KeyError:
                self.r.err(p, "missing 'pop' (precip chance, 0 to 100)")
            except (TypeError, ValueError):
                self.r.err(f"{p}.pop", f"{t['pop']!r} is not a whole number from 0 to 100")
            self.keys(t, {"name", "elev", "d1_hi", "n1_lo", "pop", "d2_hi", "n2_lo", "key"}, p)
        for i, s in enumerate(self.lst(d, "snowpack", path, required=False)):
            p = f"{path}.snowpack[{i}]"
            if self.obj(s, p):
                for k in ("station", "elev", "depth", "swe"):
                    self.text(s, k, p)
                self.keys(s, {"station", "elev", "depth", "swe"}, p)
        for i, s in enumerate(self.lst(d, "ski", path, required=False)):
            p = f"{path}.ski[{i}]"
            if self.obj(s, p):
                self.text(s, "name", p)
                self.text(s, "status", p)
                self.keys(s, {"name", "status", "key"}, p)
        for k in ("snow_note", "ski_title", "ski_col", "ski_note"):
            self.text(d, k, path, required=False)
        self.keys(d, NM_KEYS, path)
        return when


def walk_strings(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_strings(v, f"{path}[{i}]")


def private_hits(text):
    """Private words or two-word phrases found in text, in the order they appear."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    hits = []
    for i, w in enumerate(words):
        grams = [w] + ([w + " " + words[i + 1]] if i + 1 < len(words) else [])
        for g in grams:
            for form in {g, g[:-1] if g.endswith("s") else g}:
                if hashlib.sha256(form.encode()).hexdigest() in PRIVATE_HASHES and form not in hits:
                    hits.append(form)
    return hits


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value:
                self.refs.append((self.getpos()[0], value))


def check_links(report, html_path):
    """Every relative href/src on the page must point at a file in the repo."""
    rel = os.path.relpath(html_path, ROOT)
    parser = LinkParser()
    with open(html_path, encoding="utf-8") as f:
        parser.feed(f.read())
    for line, ref in parser.refs:
        parts = urlsplit(ref)
        if parts.scheme or parts.netloc or ref.startswith(("#", "mailto:", "tel:", "data:")):
            continue
        target = os.path.normpath(os.path.join(os.path.dirname(html_path), unquote(parts.path)))
        if os.path.isdir(target):
            target = os.path.join(target, "index.html")
        if not target.startswith(ROOT + os.sep) or not os.path.isfile(target):
            report.err(f"{rel}:{line}", f"link {ref!r} points at a file that doesn't exist")


def validate(data_path, expect=None, pages=True):
    report = Report()
    render = load_render()
    try:
        with open(data_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as ex:
        report.err(os.path.basename(data_path), f"can't read JSON: {ex}")
        return report
    if not isinstance(data, dict):
        report.err("today.json", "should be an object with east_texas and nm")
        return report
    chk = Checker(report, render.ICONS)
    for _, key in PAGES:
        if key not in data:
            report.err("today.json", f"missing section '{key}'")
    when_et = chk.east_texas(data["east_texas"], expect) if "east_texas" in data else None
    when_nm = chk.nm(data["nm"], expect) if "nm" in data else None
    if when_et and when_nm and when_et != when_nm:
        report.warn("date_label", f"East Texas is dated {when_et}, NM is dated {when_nm}")
    for p, s in walk_strings(data):
        for w in private_hits(s):
            report.err(p, f"contains the private word {w!r}")

    html_files = [os.path.join(ROOT, "index.html")] + [os.path.join(ROOT, f, "index.html") for f, _ in PAGES]
    if pages and not report.errors:
        for folder, key in PAGES:
            path = os.path.join(ROOT, folder, "index.html")
            try:
                built = getattr(render, key)(data[key])
            except Exception as ex:  # a shape this script doesn't check yet
                report.err(f"{folder}/index.html", f"tools/render.py failed: {type(ex).__name__}: {ex}")
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    current = f.read()
            except OSError:
                current = None
            if current != built:
                report.err(f"{folder}/index.html", "doesn't match data/today.json; run python3 tools/render.py")
    for path in html_files:
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            for w in private_hits(f.read()):
                report.err(os.path.relpath(path, ROOT), f"contains the private word {w!r}")
        check_links(report, path)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("data", nargs="?", default=os.path.join(ROOT, "data", "today.json"))
    ap.add_argument("--date", help="the date both pages should be for, YYYY-MM-DD")
    ap.add_argument("--no-pages", action="store_true", help="don't compare the built pages with the data")
    args = ap.parse_args(argv)
    expect = None
    if args.date:
        try:
            expect = dt.date.fromisoformat(args.date)
        except ValueError:
            ap.error(f"--date {args.date!r} is not YYYY-MM-DD")
    report = validate(args.data, expect, pages=not args.no_pages)
    for w in report.warnings:
        print("WARN ", w)
    for x in report.errors:
        print("ERROR", x)
    print(f"{'FAIL' if report.errors else 'PASS'}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())

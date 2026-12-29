"""The live notices box that render.py adds to both daily pages."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import render  # noqa: E402


def test_live_box_carries_the_forecast_date_and_starts_hidden():
    html = render.live("et", "Friday, Dec 11, 2026")
    assert 'id="live" class="live" hidden' in html
    assert 'data-date="2026-12-11"' in html
    assert 'data-tz="America/Chicago"' in html
    assert "Last updated Dec 11." in html
    assert "hasn't posted" not in html


def test_odd_date_label_skips_the_stale_note_instead_of_failing():
    html = render.live("nm", "Fri Dec 11")
    assert 'data-date=""' in html
    assert 'data-tz="America/Denver"' in html


def test_both_pages_load_the_live_script():
    for folder in ("east-texas", "nm-mountains"):
        with open(os.path.join(render.ROOT, folder, "index.html"), encoding="utf-8") as f:
            page = f.read()
        assert '<script src="../assets/live.js" defer></script>' in page
        assert 'id="live"' in page

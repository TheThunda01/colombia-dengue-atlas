"""Comparison identities, edge cases and published study denominators."""

from collections import Counter
from hashlib import sha256

import pytest

from scripts.week_pairs import (
    OUTPUT,
    SOURCE,
    WEEKS,
    calendars,
    compare,
    comparisons,
    render,
)


def test_no_record_differs_from_zero_or_no_overlap():
    assert compare({1: None}, {1: 8})["delta_all"] is None
    assert compare({1: 0}, {1: 8})["delta_all"] == 8
    assert compare({1: 0}, {1: 0})["status"] == "both_tied"
    assert compare({1: 4}, {1: 4, 2: 1})["status"] == "one_tie"
    apart = compare({1: 3, 2: None}, {1: None, 2: 2})
    assert apart["status"] == "no_shared_week"
    assert apart["delta_all"] == -1 and apart["delta_shared"] is None
    assert apart["shared_a"] is None and apart["shared_b"] is None
    extra = compare({53: 7}, {1: 6})
    assert extra["delta_first52"] is None and extra["first52_b"] == 6


@pytest.mark.parametrize(
    "issue", ["zero", "duplicate", "absent", "unknown", "calendar"]
)
def test_malformed_or_incomplete_source_fails(tmp_path, issue):
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    if issue == "zero":
        lines[1] = lines[1].replace(",114,", ",0,")
    elif issue == "duplicate":
        lines.append(lines[1])
    elif issue == "absent":
        lines.pop()
    elif issue == "unknown":
        lines[1] = lines[1].replace("Antioquia", "Other")
    else:
        lines[1] = lines[1].replace("2019,1,", "2019,53,")
    changed = tmp_path / "incorrect.csv"
    changed.write_text("\n".join(lines), encoding="utf-8")
    with pytest.raises(ValueError):
        calendars(changed)


def test_masks_reconstruct_the_subsets_and_signed_difference():
    assert render() == OUTPUT.read_bytes()
    study = (OUTPUT.parents[2] / "studies/common-weeks/README.md").read_text(
        encoding="utf-8"
    )
    for artifact in (SOURCE, OUTPUT):
        assert sha256(artifact.read_bytes()).hexdigest() in study
    grid = calendars(SOURCE)
    unique = set()
    for r in comparisons():
        area, event = r["department_code"], r["event_code"]
        unique.add((area, event, r["year_a"], r["year_b"]))
        unshared = []
        for side, other in [("a", "b"), ("b", "a")]:
            year = r["year_" + side]
            weeks = grid[area, event, year]
            mask = r["weeks_" + side]
            assert mask[0] == "w" and len(mask) == 1 + WEEKS[year]
            assert mask.count("1") == r["n_" + side]
            assert all((mask[w] == "1") == (n is not None) for w, n in weeks.items())
            opposite = r["weeks_" + other]
            unshared.append(
                sum(
                    n
                    for w, n in weeks.items()
                    if n is not None and (w >= len(opposite) or opposite[w] == "0")
                )
            )
        if r["n_shared"]:
            assert r["delta_all"] == r["delta_shared"] + unshared[1] - unshared[0]
    assert len(unique) == 396


@pytest.mark.parametrize(
    "event,counts,by_pair,thresholds",
    [
        (
            "210",
            (184, 4, 2, 6, 2),
            [0, 0, 0, 3, 0, 1],
            [(190, 4), (183, 3), (172, 2), (158, 2), (119, 1)],
        ),
        (
            "220",
            (82, 9, 25, 42, 40),
            [1, 2, 2, 1, 2, 1],
            [(116, 9), (47, 4), (13, 1), (1, 0), (0, 0)],
        ),
    ],
)
def test_reported_denominators(event, counts, by_pair, thresholds):
    rows = [r for r in comparisons() if r["event_code"] == event]
    assert len(rows) == 198
    fields = ("same_direction", "reversal", "one_tie", "missing_year", "no_shared_week")
    assert Counter(r["status"] for r in rows) == dict(zip(fields, counts, strict=True))
    pairs = sorted({(r["year_a"], r["year_b"]) for r in rows})
    for pair, n in zip(pairs, by_pair, strict=True):
        match = [r for r in rows if (r["year_a"], r["year_b"]) == pair]
        assert sum(r["status"] == "reversal" for r in match) == n
    for cutoff, target in zip((1, 13, 26, 39, 52), thresholds, strict=True):
        sub = [r for r in rows if r["n_shared"] >= cutoff]
        assert (len(sub), sum(r["status"] == "reversal" for r in sub)) == target

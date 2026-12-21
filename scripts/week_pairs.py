"""Compare recorded counts under three week selection rules. No imputation."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from io import StringIO
from itertools import combinations
from pathlib import Path

if __package__:
    from .prepare_surveillance import DEPARTMENTS, EVENTS, ROOT, SOURCE_ID, WEEKS, YEARS
else:
    from prepare_surveillance import DEPARTMENTS, EVENTS, ROOT, SOURCE_ID, WEEKS, YEARS

SOURCE = ROOT / "data/processed/surveillance_weekly.csv"
OUTPUT = ROOT / "site/data/week-pairs.tsv"
PAIRS = tuple(combinations(YEARS, 2))


def calendars(source: Path):
    """Validate the complete grid, keeping explicit zero and absence distinct."""
    grid = {}
    with source.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle, strict=True)
        if len(set(rows.fieldnames or [])) != len(rows.fieldnames or []):
            raise ValueError("Duplicate header")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError("Malformed surveillance row")
            area, event = row["department_code"], row["event_code"]
            year, week = int(row["year"]), int(row["week"])
            key = area, event, year
            if (
                year not in YEARS
                or not 1 <= week <= WEEKS[year]
                or row["source_id"] != SOURCE_ID
                or DEPARTMENTS.get(area) != row["department_name"]
                or EVENTS.get(event) != row["event_name"]
            ):
                raise ValueError(f"Invalid geography, event, date or source for {key}")
            weeks = grid.setdefault(key, {})
            if week in weeks:
                raise ValueError(f"Duplicate week {week} in {key}")
            cases = int(row["cases"]) if row["cases"] else None
            count = int(row["source_rows"])
            status = row["observation_status"]
            if not (
                (cases is None and count == 0 and status == "source_absent")
                or (cases == 0 and count > 0 and status == "explicit_zero")
                or (
                    cases is not None
                    and cases > 0
                    and count > 0
                    and status == "observed_positive"
                )
            ):
                raise ValueError(f"Inconsistent observation in {key}, week {week}")
            weeks[week] = cases
    for area in DEPARTMENTS:
        for event in EVENTS:
            for year, length in WEEKS.items():
                if len(grid.get((area, event, year), {})) != length:
                    raise ValueError(f"Incomplete grid for {area}, {event}, {year}")
    return grid


def compare(left: dict[int, int | None], right: dict[int, int | None]) -> dict:
    """Report a change only when both sides have at least one eligible record."""
    a = {week: n for week, n in left.items() if n is not None}
    b = {week: n for week, n in right.items() if n is not None}
    shared = a.keys() & b.keys()
    out = {"n_a": len(a), "n_b": len(b), "n_shared": len(shared)}
    for rule, wa, wb in (
        ("all", a.keys(), b.keys()),
        ("first52", {w for w in a if w <= 52}, {w for w in b if w <= 52}),
        ("shared", shared, shared),
    ):
        earlier = sum(a[w] for w in wa) if wa else None
        later = sum(b[w] for w in wb) if wb else None
        out[rule + "_a"] = earlier
        out[rule + "_b"] = later
        out["delta_" + rule] = (
            later - earlier if earlier is not None and later is not None else None
        )

    full, paired = out["delta_all"], out["delta_shared"]
    if full is None:
        status = "missing_year"
    elif paired is None:
        status = "no_shared_week"
    elif full * paired < 0:
        status = "reversal"
    elif (full == 0) != (paired == 0):
        status = "one_tie"
    elif full == 0:
        status = "both_tied"
    else:
        status = "same_direction"
    out["status"] = status
    # The prefix keeps long bit strings intact in spreadsheet applications.
    for name, weeks in (("weeks_a", left), ("weeks_b", right)):
        out[name] = "w" + "".join(
            "0" if weeks[w] is None else "1" for w in sorted(weeks)
        )
    return out


def comparisons(source=SOURCE):
    grid = calendars(source)
    for area, name in DEPARTMENTS.items():
        for event in EVENTS:
            for y1, y2 in PAIRS:
                yield {
                    "department_code": area,
                    "department_name": name,
                    "event_code": event,
                    "year_a": y1,
                    "year_b": y2,
                    **compare(grid[area, event, y1], grid[area, event, y2]),
                }


def render(source=SOURCE) -> bytes:
    rows = list(comparisons(source))
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def build(check=False):
    data = render()
    if check:
        if data != OUTPUT.read_bytes():
            raise ValueError("The published comparisons differ from the weekly records")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(data)
    print(f"{OUTPUT.name}  {sha256(data).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Compare without overwriting"
    )
    build(parser.parse_args().check)

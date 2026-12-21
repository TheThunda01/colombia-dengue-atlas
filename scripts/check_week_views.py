"""Exercise both rendered week comparisons with a real browser and exported rows."""

import csv
import io
from itertools import groupby
from urllib.parse import urljoin


def check_week_views(page, context, url, checks):
    export = context.request.get(urljoin(url, "data/week-pairs.tsv"))
    assert export.ok
    rows = list(csv.DictReader(io.StringIO(export.text()), delimiter="\t"))
    assert len(rows) == 396

    def key(row):
        return row["event_code"], row["year_a"], row["year_b"]

    for path, width, locale in (
        ("weeks.html", 1360, "en-US"),
        ("semanas.html", 375, "es-CO"),
    ):
        page.set_viewport_size({"width": width, "height": 900})
        for (event, a, b), group in groupby(sorted(rows, key=key), key):
            params = f"?department=05&event={event}&years={a}-{b}"
            page.goto(urljoin(url, path + params))
            page.locator("#wp-interactive").wait_for(state="visible")
            group = list(group)
            assert len(group) == 33
            page.evaluate(
                r"""({group, locale}) => {
                  const $ = s => document.querySelector(s);
                  const field = $("#wp-area");
                  const fmt = new Intl.NumberFormat(locale);
                  const show = (n, signed) => n === "" ? "—" :
                    (signed && Number(n) > 0 ? "+" : "") + fmt.format(Number(n)).replace("-", "−");
                  for (const d of group) {
                    const check = (ok, what) => {
                      if (!ok) throw Error(what + " in " + d.department_name + " " + location.search);
                    };
                    field.value = d.department_code;
                    field.dispatchEvent(new Event("change", {bubbles: true}));
                    check($("#wp-title").textContent.includes(d.department_name), "title");
                    check($("#wp-y1").textContent === d.year_a && $("#wp-y2").textContent === d.year_b, "years");
                    for (const rule of ["all", "first52", "shared"]) {
                      const cells = document.querySelectorAll('[data-rule="' + rule + '"] td');
                      const expected = [show(d[rule+"_a"]), show(d[rule+"_b"]), show(d["delta_"+rule], true)];
                      check(expected.every((v, i) => cells[i].textContent === v), rule);
                    }
                    const tracks = document.querySelectorAll(".wp-track");
                    for (const [i, side] of ["a", "b"].entries()) {
                      const marks = tracks[i].querySelectorAll("i");
                      const mask = d["weeks_" + side];
                      check(marks.length === mask.length - 1, "calendar length");
                      for (let w = 1; w < mask.length; w++) {
                        const recorded = (d.weeks_a[w] === "1") + (d.weeks_b[w] === "1");
                        const kind = mask[w] === "0" ? "empty" : recorded === 2 ? "both" : "only";
                        check(marks[w-1].className === "wp-" + kind, "week " + w);
                      }
                    }
                    const ranges = $("#wp-list dd").textContent;
                    let total = 0;
                    for (const block of ranges.match(/\d+(?:–\d+)?/g) || []) {
                      const [start, end] = block.split("–").map(Number);
                      total += (end || start) - start + 1;
                    }
                    check(total === +d.n_shared, "accessible week list");
                    check(!$("#wp-result").textContent.includes("undefined"), "interpretation");
                    if (d.status === "reversal") {
                      check($("#wp-result").textContent.includes(" " + d.n_shared + " "), "summary weeks");
                    }
                    const language = new URL($("#wp-language").href);
                    check(language.searchParams.get("department") === d.department_code, "language link");
                  }
                }""",
                {"group": group, "locale": locale},
            )
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    checks.append(
        "Both languages match the three totals, changes and calendar marks for all 396 comparisons"
    )

    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(urljoin(url, "weeks.html"))
    page.locator("#wp-interactive").wait_for(state="visible")
    assert "52 shared weeks" in page.locator("#wp-result").inner_text()
    assert page.locator(".wp-only").count() == 2  # Includes the legend.
    assert page.locator("#wp-list dd").first.text_content() == "1–52"
    partial = page.locator('[data-example="66"]')
    partial.focus()
    page.keyboard.press("Enter")
    assert "39 shared weeks" in page.locator("#wp-result").inner_text()
    assert "department=66" in page.url
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.go_back()
    assert page.locator("#wp-area").input_value() == "86"
    page.go_forward()
    page.locator("#wp-language").click()
    page.locator("#wp-interactive").wait_for(state="visible")
    assert "39 semanas en común" in page.locator("#wp-result").inner_text()
    assert page.locator("#wp-years").input_value() == "2021-2022"
    page.locator("#wp-event").select_option("220")
    assert "event=220" in page.url
    page.locator('[data-example="11"]').click()
    assert "Se desconoce el cambio" in page.locator("#wp-result").inner_text()
    assert page.locator(".wp-table td").all_inner_texts() == ["—"] * 9
    page.goto(urljoin(url, "weeks.html?department=11&years=2020-1999"))
    page.locator("#wp-note").wait_for(state="visible")
    assert page.locator("#wp-area").input_value() == "86"
    assert "valid comparison" in page.locator("#wp-note").inner_text()
    checks.append(
        "Week examples support keyboard actions, history, language changes, missing data and invalid links"
    )

    broken = context.new_page()
    broken.route(
        "**/data/week-pairs.tsv", lambda r: r.fulfill(status=200, body="unexpected\n")
    )
    broken.goto(urljoin(url, "weeks.html"))
    broken.locator("#wp-note").wait_for(state="visible")
    assert "could not load" in broken.locator("#wp-note").inner_text()
    assert broken.locator("#wp-interactive").is_hidden()
    assert broken.locator(".wp-notes").is_visible()
    broken.close()
    checks.append(
        "An invalid week export leaves the static examples and downloads available"
    )

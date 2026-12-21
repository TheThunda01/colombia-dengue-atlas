# Which weeks change the comparison?

[Compare two years](https://thethunda01.github.io/colombia-dengue-atlas/weeks.html) · [Comparar en español](https://thethunda01.github.io/colombia-dengue-atlas/semanas.html) · [All 396 comparisons](../../site/data/week-pairs.tsv) · [Weekly inputs](../../data/processed/surveillance_weekly.csv)

**Putumayo recorded 21 fewer dengue cases in 2021 than in 2020. Compare weeks 1–52 alone and the difference is 7 more.** Both statements follow from the same extract. The 28 cases in week 53 of 2020 explain the difference.

## Research question

When do the recorded annual totals and the totals over shared epidemiological weeks point in opposite directions? Can the extra week in 2020 account for the change, or does the set of weeks with records differ within weeks 1–52?

[Martínez-Bello and colleagues](https://doi.org/10.1371/journal.pntd.0005696) modeled calendar effects in a Colombian city’s weekly dengue series for 2008–2015. [Carabali and colleagues](https://doi.org/10.1371/journal.pntd.0009014) linked healthcare and surveillance records in three cities in 2014–2017 to study reporting and possible diagnostic misclassification. Their work shows why calendar alignment and surveillance capture are separate questions. A [review of expansion factors](https://doi.org/10.1111/tmi.12498) also describes how estimates of underreporting depend on setting and study design.

Those studies leave a practical question for this atlas. A reader comparing two years needs to know which weeks contributed to each displayed number. This study holds the geographic unit and event fixed, shows the contributing weeks, and measures the sensitivity of the direction to a change in that selection. It makes no estimate of unrecorded infections.

## Data and eligibility

The [INS snapshot](../../docs/ins-source.md) contains 57,083 municipal week and event records for 2019–2022. We use the [atlas definitions](../../docs/methods.md) of department of occurrence, district rollups and exclusions for foreign and unknown locations. The panel covers 32 departments and Bogotá, D.C. Event 210 (dengue) and event 220 (severe dengue) stay separate throughout.

The four epidemiological years contain 52, 53, 52 and 52 weeks. The [INS bulletin for week 53](https://www.ins.gov.co/BibliotecaDigital/2020-Boletin-epidemiologico-semana-53.pdf#page=11) documents the extra week. The **counts** here come from the pinned aggregate extract. A bulletin can describe notifications from earlier weeks and has its own cutoff.

Of 13,794 possible department–week–event cells, 8,130 have a positive recorded count and 5,664 have no source row. The extract contains no explicit zero. A week qualifies if at least one municipal row contributes. A reported zero would qualify. An absent row stays unknown. Even a qualifying week may lack records for some municipalities.

## Method

1. Enumerate all six chronological year pairs for each of 33 geographic units and two events. A comparison has one earlier year A and one later year B. Every comparison is retained, including those that cannot support a contrast.
2. Sum the available counts in each year three ways. **All** includes every recorded week, **first 52** restricts the calendar to weeks 1–52 but leaves record availability unrestricted, and **shared** uses only week numbers with records in both years. The second rule isolates the contribution of week 53. The third also removes weeks observed in just one year.
3. For each rule calculate B minus A. An empty set has no total. If either side is empty the difference is unavailable. Distinguish a missing year from a pair of years with records but no week in common.
4. Classify a strict reversal only if the product of the all-week and shared-week differences is negative. Classify a tie under either rule separately. A zero difference can occur with positive counts in both years.
5. Repeat the tabulation for increasing minimum numbers of shared weeks. These descriptive cutoffs span quarters of a 52-week calendar. They have no standing as standards for surveillance quality. Changing the cutoff also changes the set of departments and years.
6. Cross-check the totals with [independent SQL aggregation](../../tests/test_surveillance.py) of the original municipal records. Verify every availability mask and the following identity wherever the shared total exists.

> All-week change = shared-week change + cases recorded in B-only weeks − cases recorded in A-only weeks.

The last two terms count records removed by the restriction. They say nothing about what happened in the other year during the unobserved weeks.

## Results

| Classification | Dengue (210) | Severe dengue (220) |
| --- | ---: | ---: |
| Same nonzero direction | 184 | 82 |
| Opposite directions | 4 | 9 |
| Equal counts under exactly one rule | 2 | 25 |
| Equal under both rules | 0 | 0 |
| One or both years without records | 6 | 42 |
| Records in both years, no shared week | 2 | 40 |
| **Total pairs** | **198** | **198** |

The denominators below count pairs with at least the stated number of shared weeks. Each numerator counts strict reversals in that subset.

| Minimum weeks | Dengue | Severe dengue |
| ---: | ---: | ---: |
| 1 | 4 / 190 | 9 / 116 |
| 13 | 3 / 183 | 4 / 47 |
| 26 | 2 / 172 | 1 / 13 |
| 39 | 2 / 158 | 0 / 1 |
| 52 | 1 / 119 | No eligible pairs |

### Every reversal for dengue

| Location and years | All | First 52 | Shared | Shared weeks |
| --- | ---: | ---: | ---: | ---: |
| [Putumayo 2020–21](https://thethunda01.github.io/colombia-dengue-atlas/weeks.html?department=86&event=210&years=2020-2021) | −21 | +7 | +7 | 52 |
| [Guainía 2020–21](https://thethunda01.github.io/colombia-dengue-atlas/weeks.html?department=94&event=210&years=2020-2021) | −3 | −2 | +2 | 12 |
| [Vichada 2020–21](https://thethunda01.github.io/colombia-dengue-atlas/weeks.html?department=99&event=210&years=2020-2021) | −2 | 0 | +4 | 19 |
| [Risaralda 2021–22](https://thethunda01.github.io/colombia-dengue-atlas/weeks.html?department=66&event=210&years=2021-2022) | −18 | −18 | +5 | 39 |

Putumayo changes direction on calendar alignment alone. In Risaralda, both years had 52 possible weeks, with records in 48 and 42 respectively. Their full totals were 118 and 100. The 39 shared weeks contributed 87 and 92 cases. The decomposition is +5 + 8 − 31 = −18. Vichada ties after dropping week 53, then changes direction when weeks present in only one year are excluded.

### Severe dengue

Nine pairs reverse direction. All nine still reverse when the first comparison is restricted to weeks 1–52. Only one of the nine has at least 26 shared weeks. In [Sucre, 2019–2022](https://thethunda01.github.io/colombia-dengue-atlas/weeks.html?department=70&event=220&years=2019-2022), the recorded count rises from 113 to 114 and falls from 91 to 75 across the 30 shared weeks.

### Interpretation

A reader can inspect the extra calendar week separately from weeks with different record availability. The distinction matters even for complete calendars, as Putumayo shows. The severe-dengue results are especially sensitive to how many shared weeks are required. In this extract, selecting shared weeks also selects weeks with positive counts in both years. That can exclude quiet weeks as well as gaps in reporting. A shared-week contrast cannot identify a true trend, incidence, underreporting or a preferred estimate of burden.

The six comparisons reuse years and the two event series can involve the same geography. The tabulations describe this fixed snapshot. They cannot be treated as independent replications or used to estimate future years.

## Reproduce and inspect

Run from the [repository root](../../README.md) with Python 3.12 and uv. The first preparation step reads the existing raw files.

```sh
uv sync --frozen
uv run --frozen python scripts/prepare_surveillance.py
uv run --frozen python scripts/week_pairs.py --check
uv run --frozen pytest -q tests/test_surveillance.py tests/test_week_pairs.py
```

To regenerate the TSV, omit `--check`. The [site build](../../scripts/build.py) also runs the [calculation](../../scripts/week_pairs.py). The [browser checks](../../scripts/check_week_views.py) compare both language editions against every exported row.

| Field | Meaning |
| --- | --- |
| `department_code`, `department_name`, `event_code` | Geographic unit and INS event. Read identifiers as text to keep leading zeros. |
| `year_a`, `year_b` | Earlier and later epidemiological years. |
| `n_a`, `n_b`, `n_shared` | Numbers of weeks with a row in A, B or both, respectively. |
| `all_*, first52_*, shared_*` | The two recorded totals for each rule. Blank means unavailable. |
| `delta_all`, `delta_first52`, `delta_shared` | Signed count differences. Blank means unavailable. |
| `status` | Classification of the all-week and shared-week differences as defined above. |
| `weeks_a`, `weeks_b` | A literal `w` followed by one character per week, in order. `1` means a row is present and `0` means absent. The 2020 string has one extra character. |

SHA-256 for the [weekly file](../../data/processed/surveillance_weekly.csv) is `72c24ba46272ca5a5b162351e6229ef71144cde88d162903a6be4f7534ded4b4`. The [TSV](../../site/data/week-pairs.tsv) is `bd4e1c1c7f64d6ee73b8537d955c136bef29d695b8c0beb0d8eaac065a2f688e`.

## Sources and scope of the search

Fuente: Portal de Datos Abiertos www.datos.gov.co, Instituto Nacional de Salud (INS), Bogotá D.C. [Datos de Vigilancia en Salud Pública de Colombia](https://www.datos.gov.co/d/4hyg-wa9d). Source updated 17 October 2024, snapshot retrieved 2 November 2026. Department aggregation, selection of eligible weeks, year pairing and contrasts by Brandon Huynh. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [Data attribution and transformation notes](../../DATA_LICENSE.md).

### Search record

On 21 December 2026 a targeted [PubMed](https://pubmed.ncbi.nlm.nih.gov/) search returned 33 records across 2 queries, or **32 distinct PubMed IDs** after deduplication. All returned titles were screened. Abstracts were read selectively for relevance to dengue reporting and weekly surveillance in Colombia. The sources discussed above include additional material located by checking references, official documentation and publisher pages. This focused review cannot establish priority or exclude other work on the same question.

<details>
<summary>Queries and returned IDs</summary>

**11 records**

```text
(dengue[tiab] AND Colombia[tiab]) AND (completeness[tiab] OR underreporting[tiab] OR under-reporting[tiab] OR reporting delay*[tiab] OR missing data[tiab])
```

PMIDs 33767115, 37231481, 9477544, 25753454, 25790245, 38004770, 30176107, 26836763, 28767730, 33206900, 42347609.

**22 records**

```text
(dengue[tiab] AND Colombia[tiab] AND (SIVIGILA[tiab] OR "weekly"[tiab] OR "epidemiological weeks"[tiab])) AND (surveillance[tiab] OR "time series"[tiab])
```

PMIDs 30926741, 31171921, 29292044, 28671941, 30157921, 25564418, 36384430, 17713638, 32876013, 32434085, 33855157, 43083678, 33539393, 41198705, 24652258, 38004770, 43112383, 40911625, 41611297, 42382110, 42617628, 42424342.

</details>

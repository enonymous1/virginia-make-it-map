# Methodology

What the numbers mean, where they come from, and what they leave
out. The site's methodology accordion is the short version; this is
the full one. Provenance (URLs, vintages, hashes) is in
`data/source_metadata.json`; attribution and licenses in
`data/NOTICE`.

## The headline number

The choropleth always shows one model so locality comparisons are
apples-to-apples: the **EPI Family Budget Calculator 2026**
"modest yet adequate" budget, in 2025 dollars, for the selected
household type. It is the gross annual income needed to cover
seven components:

| Component | EPI basis (summary) |
| --- | --- |
| Housing | FY2025 HUD Fair Market Rents by family size, ACS-ratio-adjusted within metro areas |
| Childcare | National Database of Childcare Prices county prices inflated to 2025 dollars; center-based in metros, family care in nonmetros |
| Food | USDA Low-Cost Food Plan with a county meal-gap multiplier |
| Transportation | Center for Neighborhood Technology index, work and essential trips |
| Health care | Lowest-cost unsubsidized ACA bronze premium plus typical out-of-pocket costs; no employer coverage |
| Other necessities | A share of food plus housing, from consumer-expenditure data |
| Taxes | TAXSIM, tax year 2023; federal, state, half of payroll tax; no local or sales taxes |

Household types are 1 or 2 adults × 0–4 children. Child ages are
fixed by count (1 child = age 4; 2 = 4 and 8; 3 = 4, 8, 12;
4 = 4, 8, 12, 16). **There is no infant or toddler care** — for
families with babies the real requirement is materially higher.
Two-adult households assume **both adults work**; EPI publishes no
one-earner variant. **No savings or debt repayment** is included.

Known embedded lags (EPI's, disclosed rather than silently
adjusted): childcare prices start from 2022 data, the food
multiplier from 2023, taxes from tax year 2023, housing from
FY2025 rents.

## Tier labels: source + standard, never rank

ALICE Survival, ALICE Stability, EPI, and MIT define "making it"
differently and can cross over: in Spotsylvania the 1-adult EPI
budget ($68,678) exceeds the ALICE Stability *state average*
($59,076) and MIT's Spotsylvania living wage ($57,869), while in
Danville EPI ($36,221) nearly equals ALICE Survival ($35,796).
So this site never calls any locality figure "the survival
income." ALICE state budgets are reference anchors; the map layer
is always named "EPI modest-yet-adequate budget (2025$)".

ALICE publishes hourly wages on a 2,000-hour basis; this site
normalizes hourly figures to 2,080 hours when shown beside EPI.

## Derived fields (computed by this project)

- **Hourly equivalent** = annual total / 2,080. Two-adult
  per-earner = total / 2 / 2,080 ("each, if both earn the same").
- **Gap vs median household income** = EPI total − ACS B19013
  median (all household sizes; a context line, not like-for-like),
  and the ratio total / median.
- **Minimum-wage jobs needed** = total / ($12.77 × 2,080 =
  $26,562), Virginia minimum wage 2026, Va. Code § 40.1-28.10.
- **Child delta** = total with one more child − total, same
  adults, same locality.
- **Rank / percentile** among the 133 localities per household
  type (1 = highest required income).
- **ALICE below-threshold share** = (poverty + ALICE households)
  / total households, from United For ALICE county counts. The
  underlying county threshold is household-mix-weighted, so it is
  never shown as a dollar budget.
- **HUD shared-area count** = number of Virginia localities in
  the same HUD rent area (64 areas cover 133 localities).

Display rounding: nearest $100/year, $0.25/hour, 0.1 percentage
points. Exact values are in the CSV downloads.

## Choropleth breaks

Color breaks are **fixed across household types** (required
income: $40k/$55k/$70k/$90k/$115k/$150k; gap:
−$50k/−$25k/−$10k/$0/+$15k/+$40k; ALICE share:
25/30/35/40/45/50%). Switching households therefore re-colors the
state honestly instead of rescaling; colors are not a within-type
ranking (use the detail rank). The ramp is monotonic in lightness
in both themes.

## Context layers and their caveats

- **ACS 2024 5-year** medians pool 2020–2024 and lag turning
  points. Margins of error are displayed; small localities have
  wide ones (median-income MOE up to about $20k).
- **HUD FY2026 Fair Market Rents** are 40th-percentile gross
  rents by rent *area*, not locality: 88 of 133 localities share
  an area (Spotsylvania and Arlington have identical FMRs).
  Context only, never a standalone layer.
- **ALICE county hardship** is 2024 counts; the data year lags
  roughly two years. History 2010–2024 is in the canonical CSV
  (2010/2012 include the former Bedford City, 134 rows).

## What is not in v1, and why

- **ALICE county Survival/Stability budgets** — not published in
  bulk; permission/data access requested from United Ways of
  Virginia. If granted, they become a true second tier.
- **MIT living wage for all 133** — the Living Wage Institute
  allows ≤10 locations with citation; more requires a license
  (tabular extracts carry a fee). Four spot-check localities are
  shown in the disagreement explainer.
- **Infant-care households, a savings tier, Virginia
  personal-property tax** — planned v2 modeling, labeled as ours
  when built.

This site is descriptive. It is not financial advice and not a
benefits-eligibility calculator.

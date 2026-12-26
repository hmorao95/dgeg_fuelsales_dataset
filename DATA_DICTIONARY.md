# Data dictionary — DGEG fuel sales

Applies to `outputs/oil_products_panel.csv`, `outputs/oil_products_wide.*`,
`outputs/oil_products_timeseries.*` and `outputs/oil_products_timeseries_sa.*`.

## Panel file (`oil_products_panel.csv`)

Long format: one row per product × month (13,184 rows, 50 products).

| Column | Description |
|---|---|
| `period` | Month as `YYYYmM`, e.g. `1995m1`. |
| `date_monthly` | First day of the month, ISO date `YYYY-MM-01`. |
| `year`, `month` | Calendar year and month. |
| `product_id` | Numeric product code 1–50, in alphabetical order of `product`. |
| `product` | Product name, as in the wide files' column headers. |
| `consumption` | Sales in tonnes; missing where the product was listed but not reported. |

Panel index: (`product_id`, `date_monthly`).

## Wide and time-series files

### Time columns

| Column | Description |
|---|---|
| `period` | Month as `YYYYmM`, e.g. `1995m1`, `2026m10`. |
| `date_monthly` | First day of the month, ISO date `YYYY-MM-01` (wide files only). |

Coverage: **1995m1 – 2026m10**, monthly. `oil_products_timeseries.*` has a
gap-free monthly index; blank cells mean the product had no reported sales that month.

## Seasonally adjusted file (`oil_products_timeseries_sa.*`)

Same layout as `oil_products_timeseries.*` (`period` + 50 product columns, tonnes),
with each product's sales seasonally adjusted:

- **Method:** STL (Cleveland et al., 1990) on log sales, 12-month period,
  13-term seasonal smoother, robust weights against one-off spikes. Adjusted
  sales = sales ÷ seasonal factor, with the factors rescaled so any 12
  consecutive months average 1 (as in X-11), so the adjusted series keeps the
  original's level. Values rounded to 0.1 t.
- **Not adjusted (blank column):** products with less than 36 months of data, a
  gap, or a month at zero, and products whose adjusted annual totals differ from
  the original's by more than 5% (median over full years). With data to
  2026m10, 31 of 50 products are adjusted.
- **Not included:** trading-day and Easter effects. These are left in the series.
- **Revisions:** the whole history is re-estimated at every update, so past
  adjusted values change slightly when DGEG publishes a new month.
- Aggregates (ⓐ) are adjusted directly, not as the sum of adjusted components,
  so they need not add up exactly.
- **Two distorted columns:** the original figures of *Fuelóleo para a produção de
  energia elétrica* and *Fuelóleo para os restantes setores* jump in January 2013,
  2014 and 2015. The jumps distort the adjusted values of both columns for years
  before and after. "Changes of level", under "Memo — fuel oil by use" below, says
  in which years and by how much.

## Units & conventions

- **Units:** metric tonnes (t) — DGEG files state "unidade: tonelada".
- **BTE** = *baixo teor de enxofre* (low-sulphur); **ATE** = *alto teor de enxofre* (high-sulphur).
- **`marítimo`** = marine/bunker variant of the product.
- Blank/empty = not reported (not zero). Genuine zeros are stored as `0`.
- Some columns are **aggregate totals or memo lines** (marked ⓐ below) — do **not** sum them together with their components, or you will double-count.

## Product columns (50)

### Internal market — LPG & gases
| Column | English | Notes |
|---|---|---|
| `Butano` | Butane | LPG |
| `Propano` | Propane | LPG |
| `Gás Auto` | Auto LPG (autogas) | road transport LPG |
| `Propileno` | Propylene | petrochemical feedstock |

### Internal market — gasolines
| Column | English | Notes |
|---|---|---|
| `Gasolina s/Chumbo 95` | Unleaded gasoline 95 RON | |
| `Gasolina s/Chumbo 98` | Unleaded gasoline 98 RON | |
| `Gasolina super aditivada` | "Super" gasoline | petrol with lead until mid-1999, then its substitute, the additised unleaded petrol; no figures after 2008. See "Naming assumptions" |

### Internal market — diesel / gas oils
| Column | English | Notes |
|---|---|---|
| `Gasóleo rodoviário` | Road diesel | includes the blended biodiesel, says DGEG's footnote in every file from 2009 on (those of 2006–2008 do not say): do not add `Biodiesel incorporado no gasóleo` or `Biocombustíveis` to it |
| `Gasóleo aquecimento` | Heating gas oil | |
| `Gasóleo colorido e marcado` | Coloured & marked gas oil | reduced-tax off-road/agriculture |

### Internal market — kerosenes
| Column | English | Notes |
|---|---|---|
| `Petróleo iluminante` | Illuminating kerosene (lamp oil) | |
| `Petróleo carburante` | Power/vaporising kerosene | |
| `Petróleos (iluminante + carburante)` ⓐ | Kerosenes total | aggregate of the two above |

### Internal market — fuel oils
| Column | English | Notes |
|---|---|---|
| `Fuelóleo nº3 BTE` | Fuel oil no.3, low-sulphur | |
| `Fuelóleo nº4 BTE` | Fuel oil no.4, low-sulphur | |
| `Fuelóleo nº4 ATE` | Fuel oil no.4, high-sulphur | |

### Memo — fuel oil by use
| Column | English | Notes |
|---|---|---|
| `Fuelóleo para a produção de energia elétrica` ⓐ | Fuel oil for electricity generation | memo line; changes level in 2013, 2014 and 2015 |
| `Fuelóleo para os restantes setores` ⓐ | Fuel oil for other sectors | memo line; changes level in 2013, 2014 and 2015 |

#### Changes of level in January 2013, 2014 and 2015

The split of fuel oil between these two columns changes three times from one month
to the next, in opposite directions. The figures are the ones in DGEG's files, in
tonnes:

| Month or year | Electricity generation | Other sectors | Sum |
|---|---|---|---|
| `2012m11` | 1,647 | 33,323 | 34,970 |
| `2012m12` | 1,496 | 36,481 | 37,976 |
| `2013m1` | 27,045 | 14,655 | 41,700 |
| `2013m2` | 14,794 | 10,983 | 25,777 |
| `2013m11` | 25,286 | 9,549 | 34,835 |
| `2013m12` | 27,352 | 8,052 | 35,403 |
| `2014m1` | 1,677 | 26,081 | 27,758 |
| `2014m2` | 1,299 | 31,037 | 32,336 |
| `2014m11` | 676 | 30,587 | 31,263 |
| `2014m12` | 885 | 22,377 | 23,262 |
| `2015m1` | 19,873 | 12,474 | 32,347 |
| `2015m2` | 19,320 | 10,211 | 29,531 |
| 2012 | 17,784 | 574,365 | 592,149 |
| 2013 | 280,475 | 122,612 | 403,087 |
| 2014 | 9,276 | 344,024 | 353,300 |
| 2015 | 263,927 | 114,841 | 378,768 |

- **What DGEG says.** Its footnote on the electricity row reads, from 2009 to
  2012, that the row covers the mainland only (*refere-se apenas ao Continente*)
  and, from 2013 on, that it includes dedicated power plants and cogeneration
  (*centrais dedicadas e cogeração*). The 2014 file has the footnote of 2013, but
  its total is closer to that of 2012 than to that of 2013. None of the DGEG files
  in this repository says why the level changes. The dataset keeps the figures as
  published.
- **What does not jump.** The sum of the two columns. In every month from 1998,
  when they start, it equals `Fuelóleo nº3 BTE` + `Fuelóleo nº4 BTE` + `Fuelóleo
  nº4 ATE` + `Burner's Oil` + `Resíduo AV`; only in 2018 does it leave out
  `Fuelóleo nº3 BTE`. Do not read one of the two columns alone as a change in
  demand across these dates.
- **Seasonally adjusted columns.** Each column is adjusted as one series from
  1998 on, and part of the jumps goes into the seasonal factors: the factor for
  electricity is 1.66 in December 2012 and 0.86 in January 2013, but 1.00 and 1.01
  if the jumps are taken out first. With data to 2026m10, the published values
  differ from that calculation by, on average over the months of a year:
  - *electricity generation*: 5% in 2006, 8% in 2007, 13% in 2008, 18 to 21% in
    2009 to 2011, 15% in 2012, 12% in 2013, 9% in 2014, 5% in 2015, 3% in 2016, 2%
    in 2017 and less than 2% in every other year; at most 62%, in December 2009;
  - *other sectors*: 3% in 2010, 5% in 2011, 6 to 10% in every year from 2012 to
    2021, 5 to 6% in 2022 to 2026 and 2% or less before 2010; at most 43%, in
    December 2017.

  To take the jumps out, the months before each January were shifted, in logs, by
  the difference between the means of the two years. This measures the effect; it
  is not a corrected series. The 5% rule on annual totals (under "Seasonally
  adjusted file") does not catch it, because it looks at the median year. No other
  column is affected.

### Internal market — other products
| Column | English | Notes |
|---|---|---|
| `Coque de petróleo` | Petroleum coke (petcoke) | |
| `Asfaltos` | Asphalt / bitumen | |
| `Lubrificantes` | Lubricants | |
| `Parafinas` | Paraffins / waxes | |
| `Solventes` | Solvents | |
| `Nafta Química` | Chemical naphtha | |
| `Nafta Química e Aromáticos` ⓐ | Chemical naphtha & aromatics | aggregate |
| `Matéria Prima de Aromáticos` | Aromatics feedstock | |
| `Burner's Oil` | Burner's oil | heating distillate |
| `Resíduo AV` | Vacuum/atmospheric residue | heavy refinery residue |

### Marine bunker market (`marítimo`)
| Column | English | Notes |
|---|---|---|
| `Mercado de Bancas Marítimas` ⓐ | Marine bunker market | aggregate total |
| `Mercado de Bancas` ⓐ | Bunker market | aggregate total |
| `Gasóleo marítimo` | Marine gas oil | |
| `Gasóleo colorido e marcado marítimo` | Coloured & marked gas oil, marine | |
| `Fuelóleo nº3 BTE marítimo` | Fuel oil no.3 LS, marine | |
| `Fuelóleo nº4 BTE marítimo` | Fuel oil no.4 LS, marine | |
| `Fuelóleo nº4 ATE marítimo` | Fuel oil no.4 HS, marine | |
| `Lubrificantes marítimo` | Lubricants, marine | |

### Aviation market
| Column | English | Notes |
|---|---|---|
| `Mercado de Aviação` ⓐ | Aviation market | aggregate total |
| `Gasolina de aviação` | Aviation gasoline (avgas) | |
| `Jet` | Jet fuel (Jet A-1) | |
| `JP1` | Jet propellant JP-1 | |
| `JP8` | Jet propellant JP-8 | military jet fuel |

### Biofuels
| Column | English | Notes |
|---|---|---|
| `Biocombustíveis` ⓐ | Biofuels | aggregate total; in DGEG's files it leaves out B10, B15 and B20 (2009–2010) and bioethanol (2013) |
| `Biodiesel` | Biodiesel (generic) | |
| `Biodiesel incorporado no gasóleo` | Biodiesel blended into diesel | already in `Gasóleo rodoviário` (DGEG's footnote from 2009 on), of which it is 5 to 9% a year since then |
| `Biodiesel fornecido diretamente ao mercado` | Biodiesel supplied directly to market | |
| `Biodiesel B10` / `Biodiesel B15` / `Biodiesel B20` | Biodiesel blends B10 / B15 / B20 | |
| `Bioetanol incorporado na gasolina` | Bioethanol blended into gasoline | |
| `Biogasolina incorporada` | Biogasoline incorporated | |

## Naming assumptions (from `data/processed/notas.txt`)

Product names changed over time; for consistency the source workbook assumes:

- **Fuel (EDP + Tejo)** → *Fuelóleo para produção de energia eléctrica*
- **Thin-Fuel-Oil** → *Fuelóleo nº3 BTE*
- **Thick-Fuel-Oil 1%S** → *Fuelóleo nº4 BTE*
- **Thick-Fuel-Oil 3,5%S** → *Fuelóleo nº4 ATE*
- **Fuelóleo Naval BTE (com baixo teor de enxofre, <=1%)**, the marine fuel oil
  row of DGEG's 2022 file, and **Fuelóleo Marítimo**, its name in the recent
  files → *Fuelóleo nº4 BTE marítimo*
- **Gas. Super** (1995–1998), **Gas. Super / Aditivada** (1999) and **Gas. Super
  Aditivada** (from 2000) → *Gasolina super aditivada* (not listed in
  `notas.txt`). DGEG's sales files do not say that the first has lead, but they
  list the unleaded grades apart, and DGEG's price table
  (`data/raw/dgeg/dgeg-pma-1960-2003.xlsx`, sheet *Gasolinas*) has a price for
  *Gasolina Super com Chumbo* until 7 July 1999 and none afterwards, and one for
  the additised unleaded petrol from 24 June 1999. The column holds 4.8 million
  tonnes from 1995m1 to 1999m6.

Zero observations for **Propileno** were added for 2012–2015.

## Revised years

DGEG marks its monthly figures as provisional and corrects a year's file after
the year has ended. The dataset holds the newest version of each file it was
given; two years were replaced as a whole after their first release:

- **2025** follows `dgeg-omn-2025-12.xlsx`, last updated by DGEG on 30 November
  2026. The file has no *Propileno* row; the zeros of 2025 come from DGEG's
  earlier version.
- **2022** follows `dgeg-omn-2022-12_v20250305.xlsx`. DGEG's first 2022 file
  (`fuel_sales_2022.xlsx`) had a *Biocombustíveis* total that did not match its
  parts; the corrected file differs from it only in that row.

## Source

DGEG — Direção-Geral de Energia e Geologia (Portugal), monthly oil-product sales
statistics (PMA / PGP series). Eurostat `nrg_*` extracts under `data/raw/eurostat/`
are auxiliary and not part of the wide/time-series outputs.

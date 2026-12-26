# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com),
and this project adheres to [Semantic Versioning](https://semver.org). Data
updates (new months from DGEG) are minor versions.

## [Unreleased]

### Fixed

- `--also-to` with several folders, as the README shows it (`'[A,B]'`), failed
  for a folder written with a slash, a backslash, a hyphen or a blank, such as
  `'[../a,../my-paper]'`, since 1.2.0. The names are now read as typed: a single
  folder may have a comma in its name (in a list, put quotes around that name),
  and a folder called `2025` no longer stops with a traceback.
- `build` and `refresh` name the `--also-to` folder that does not exist and stop
  before they download or write anything. They used to rebuild `outputs/` first
  and then stop, on Windows without the name. An empty `--also-to` is refused; it
  used to mean the current folder.
- If a command with `--also-to` ended in an error, some or all of its folders did
  not get the new files; run it again. A folder is up to date if its
  `oil_products_panel.csv` and `oil_products_timeseries_sa.csv` are identical to
  those in `outputs/`. An old copy often ends in an earlier month, but not always:
  DGEG also revises past months.
- README and data dictionary did not say that *Fuelóleo para a produção de
  energia elétrica* and *Fuelóleo para os restantes setores* change level in
  January 2013, 2014 and 2015 (fuel oil for electricity from 1,496 to 27,045 t in
  one month, for example). DGEG's files do not say why. The sum of the two is
  not affected, but their seasonally adjusted versions are distorted: by about 2
  to 21% on average in each year from 2006 to 2017 for electricity, and by about 3
  to 10% from 2010 to 2026 for the other sectors.
- The data dictionary now says that *Gasolina super aditivada* holds petrol with
  lead until mid-1999, not only its substitute, and that *Gasóleo rodoviário*
  includes the blended biodiesel, by DGEG's footnote from 2009 on, so the two must
  not be added.
- None of the points above changes a figure or a file in `data/` or `outputs/`:
  apart from old copies made with `--also-to`, no stored file has to be downloaded
  or built again.
- `refresh` and `update` read only DGEG's newest yearly file, so a first run
  in a new year made after January was out never added the November or
  December before it: those months stayed blank in `outputs/`, and most
  products lost their seasonally adjusted series. Both commands now also read
  the file of any earlier year the workbook lacks months of, oldest first.
  The published dataset had no such gap.
- **2025 figures.** The dataset held an older version of DGEG's 2025 file. It
  now follows `dgeg-omn-2025-12.xlsx` as updated by DGEG on 30 November 2026
  (kept in `data/raw/dgeg/`): 118 monthly values in 18 products change. Over
  the year, *Gasóleo rodoviário* rises from 4,487,267 to 4,579,254 t (+2.0%),
  *Fuelóleo para os restantes setores* from 66,458 to 68,386 t (+2.9%),
  *Gasóleo aquecimento* falls from 60,599 to 58,531 t (-3.4%) and *Fuelóleo
  para a produção de energia elétrica* from 217,243 to 214,690 t (-1.2%); the
  other annual totals move by less than 1%.
- **2022 total of biofuels.** *Biocombustíveis* did not equal the sum of its
  parts in any month of 2022, because DGEG's first 2022 file had it wrong. It
  now follows DGEG's corrected file, `dgeg-omn-2022-12_v20250305.xlsx` (kept in
  `data/raw/dgeg/`): 371,790 t in the year instead of 328,461 t (+13.2%).
  Nothing else in 2022 changes.
- `read_dgeg_file` reads those two files, which it used to refuse: the 2025
  file has no *Propileno* row (the workbook keeps its zeros), and the 2022 file
  calls marine fuel oil *Fuelóleo Naval BTE (com baixo teor de enxofre, <=1%)*,
  which feeds *Fuelóleo nº4 BTE marítimo*.
- The links DGEG gives a revision date, such as
  `dgeg-omn-2022-12_v20250305.xlsx`, were not recognised on its page.

### Changed

- `refresh` and `update` read the previous year's file at every run, not only
  when months are missing, so DGEG's later revisions of that year reach the
  dataset and are listed like any other revision.
- The seasonally adjusted series are re-estimated with the corrected figures;
  the same 31 of 50 products are adjusted. Outside 2022 and 2025 most values
  move by less than 1%. The exception is *Fuelóleo para os restantes setores*,
  a small and irregular series, where 38 earlier or later months move by more
  than 5% (December 2018 by 34%).

### Added

- `download_updates`, which downloads every DGEG file the workbook needs;
  `download_latest` still fetches only the newest.
- `build` warns when a month between the first and the last has no data.
- The documentation site serves the files in `outputs/` at fixed addresses, such
  as `https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_timeseries.csv`,
  and refreshes them from DGEG every weekday before publishing. If DGEG cannot
  be read, it serves the committed files.
- DGEG's 2021 and 2024 files (`dgeg-omn-2021-20230731.xlsx` and
  `dgeg-omn-2024-12.xlsx`) in `data/raw/dgeg/`, which had no source file for
  those years. The dataset already agrees with both.
- The data dictionary notes which biofuels DGEG's *Biocombustíveis* total leaves
  out in 2009, 2010 and 2013.

## [1.4.0] - 2026-12-10

### Added

- October 2026 from DGEG's `dgeg-omn-2026-10.xlsx` (kept in
  `data/raw/dgeg/`); coverage is now 1995m1-2026m10. The seasonally adjusted
  series are re-estimated with the new month (31 of 50 products adjusted, as
  before).

### Changed

- DGEG revised 12 values for July to September 2026. In July, 3,135 t move
  from *Fuelóleo para a produção de energia elétrica* (23,352 to 20,217 t) to
  *Fuelóleo para os restantes setores* (1,749 to 4,884 t); their total is
  unchanged. *Gasóleo rodoviário* is revised down by 1,151 t (July), 3,230 t
  (August) and 5,928 t (September). The other revisions are under 2%.

## [1.3.1] - 2026-12-10

### Changed

- LICENSE and README: CC BY 4.0 now covers the author's own work only (code,
  documentation, the compiled dataset and the series it derives), not DGEG's
  figures or the DGEG files in `data/raw/dgeg/`. DGEG publishes no licence; the
  reuse of its statistics rests on Lei n.º 26/2016 as amended by Lei n.º
  68/2021 (articles 19.º, 21.º and 23.º): free reuse, commercial or not,
  provided DGEG and the date of its last update are cited and the figures are
  not altered. Eurostat extracts are reused under Eurostat's own policy.

## [1.3.0] - 2026-12-01

### Added

- Seasonally adjusted series, `outputs/oil_products_timeseries_sa.csv` and
  `.xlsx`, rebuilt by `build` and `refresh`: STL on log sales with factors
  normalised to keep the level, for the 31 products long and regular enough to
  adjust (see the data dictionary). New function `seasonally_adjust`;
  `statsmodels` is now a dependency.

### Changed

- wrapkit is now pinned at
  [v0.2.10](https://github.com/hmorao95/wrapkit/releases/tag/v0.2.10) (was
  v0.2.9). Its one fix, a cached answer dated ahead of the clock now counts as
  expired, is in wrapkit's `DiskCache`, which the package does not use (it
  takes only wrapkit's logger, logging setup and Fire runner), so the dataset
  and the command's output are unchanged.

## [1.2.1] - 2026-11-18

### Changed

- wrapkit is now pinned at
  [v0.2.9](https://github.com/hmorao95/wrapkit/releases/tag/v0.2.9) (was
  v0.2.1). The package uses only wrapkit's logger, logging setup and Fire
  runner, so the dataset and the command's output are unchanged:
  - The CLI's one-line `Error:` message is now masked by any `RedactFilter`
    on the package logger. DGEG needs no key and the package installs no
    filter, so error messages print exactly as before. The other
    `RedactFilter` fixes (more HTTP loggers, tracebacks) do not apply for
    the same reason.
  - `snake` now drops accents (`Região` becomes `regiao`). The package does
    not use `snake`: column names such as `Mercado de Aviação` keep their
    spelling, and no column in `outputs/` is renamed.
  - The fixes to incremental CSV updates, period parsing, the disk cache,
    HTTP retries and output paths do not apply: the package does not use
    those helpers.

## [1.2.0] - 2026-11-06

### Added

- September 2026 from DGEG's `dgeg-omn-2026-09.xlsx` (kept in
  `data/raw/dgeg/`); coverage is now 1995m1-2026m9. DGEG revised no earlier
  values.

### Changed

- The repository follows the layout of the author's data-API wrappers (e.g.
  [eia-api](https://github.com/hmorao95/eia-api)): a typed `dgeg_fuelsales`
  package in `src/`, managed with uv, with a network-free pytest suite, a Sphinx
  documentation site, and CI running ruff, codespell, deptry, interrogate, mypy
  (strict) and pytest (coverage >= 92%).
- The scripts `code/update_dgeg.py` and `code/build.py` are replaced by the
  `dgeg-fuelsales` command (`download`, `update`, `build`, `refresh`) and the
  functions `download_latest`, `read_dgeg_file`, `update_workbook`,
  `read_panel` and `build`. The outputs are unchanged.
- `output/` is renamed `outputs/`; `code/notas.txt` moves to
  `data/processed/notas.txt`. `requirements.txt` is replaced by
  `pyproject.toml` and `uv.lock`.
- The README links each data file directly.

### Added

- A regression test that rebuilds the workbook and compares the result with
  the committed outputs, so a workbook change without a rebuild fails CI.
- `refresh` downloads, updates and rebuilds in one command, and reports
  revised values.

### Removed

- The Stata pipeline (`main.do`, `oil_products_panel.dta`): the panel is
  published as `oil_products_panel.csv`, built in Python.

### Fixed

- 276 cells in five aggregate columns (Mercado de Aviação, Mercado de Bancas,
  Mercado de Bancas Marítimas, Biocombustíveis, Fuelóleo para os restantes
  setores; 1995-2000 and 2020-2021) were blank in the wide and time-series
  files, because saving the workbook with openpyxl had dropped Excel's cached
  formula values. The build now evaluates the formulas itself.

## [1.1.0] - 2026-11-02

### Added

- June-August 2026 from DGEG's `dgeg-omn-2026-08.xlsx` (kept in
  `data/raw/dgeg/`); coverage is now 1995m1-2026m8.
- `period` column (`YYYYmM`) in the wide files, and the gap-free
  `oil_products_timeseries` files.

## [1.0.0] - 2026-11-02

### Added

- The dataset: monthly sales of 50 oil products, 1995m1-2026m5, as a long
  panel and a wide table, with the raw DGEG and Eurostat files, a data
  dictionary, a CC BY 4.0 license and `CITATION.cff`.

[Unreleased]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/v1.4.0...HEAD
[1.4.0]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/v1.3.1...v1.4.0
[1.3.1]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/v1.2.1...v1.3.0
[1.2.1]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/c4cd6a6...v1.2.0
[1.1.0]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/6c49f5f...c4cd6a6
[1.0.0]: https://github.com/hmorao95/dgeg_fuelsales_dataset/compare/a48e7fa...6c49f5f

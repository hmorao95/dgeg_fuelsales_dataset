# Usage

All paths default to the repository layout, so run commands from the
repository root.

## Monthly update

DGEG publishes one file per year, `dgeg-omn-YYYY-MM.xlsx`, and replaces it as
each month comes out. To bring the dataset up to date:

```bash
uv run dgeg-fuelsales refresh
```

`refresh` downloads the previous year's file and the newest one into
`data/raw/dgeg/`, writes every published month into
`data/processed/dataset_fuel_sales.xlsx`, reports any values DGEG revised, and
rebuilds `outputs/`. The previous year's file is read each time because DGEG
goes on revising it, and because it holds the last months of the old year: the
first refresh of 2027 adds November and December 2026 as well as January. The
same steps one at a time:

```bash
uv run dgeg-fuelsales download
uv run dgeg-fuelsales update --file data/raw/dgeg/dgeg-omn-2026-10.xlsx
uv run dgeg-fuelsales build
```

`download` fetches the newest file only; `update` without `--file` downloads
everything the workbook needs first. If a month is still missing, `build` names
it in a warning. `build` and
`refresh` take `--also-to DIR` (or `--also-to '[DIR1,DIR2]'`) to copy the
outputs and the workbook to other folders as well. The folders must exist; if one
does not, the command stops before it downloads or writes anything. Put quotes
around a name that contains a comma: `--also-to "['../a,b',../c]"`. In cmd.exe, a
name with a blank needs double quotes around the brackets:
`--also-to "[../a,../my folder]"`. If the option is given twice, only the last one
counts.

Global flags, accepted with any command: `--log-level INFO` (or `DEBUG`) prints
progress on stderr, and `--log-file run.log` appends a full log.

## From Python

```python
from dgeg_fuelsales import (
    build,
    download_updates,
    read_dgeg_file,
    read_panel,
    seasonally_adjust,
    update_workbook,
)

for path in download_updates():  # data/raw/dgeg/dgeg-omn-YYYY-MM.xlsx
    dgeg = read_dgeg_file(path)  # DgegFile(year, months)
    result = update_workbook(dgeg)  # UpdateResult(year, added, revisions, saved)
    for r in result.revisions:
        print(result.year, r.month, r.product, r.old, "->", r.new)

panel = read_panel()  # long DataFrame: year, month, product, consumption
import pandas as pd

ts = pd.read_csv("outputs/oil_products_timeseries.csv", encoding="utf-8-sig")
ts.index = pd.date_range("1995-01-01", periods=len(ts), freq="MS")
sa = seasonally_adjust(ts.drop(columns="period"))  # same shape; blank where not adjusted
build(also_to=["../my_folder"])  # write outputs/ and copy them
```

## Seasonal adjustment

`build` also writes `outputs/oil_products_timeseries_sa.csv` / `.xlsx`, each
product seasonally adjusted with STL ({func}`~dgeg_fuelsales.seasonally_adjust`).
Products that are too short, have gaps or zero months, or fail the
annual-totals check are left blank; `--log-level INFO` names the products that
fail the check. The thresholds are {data}`~dgeg_fuelsales.SA_MIN_MONTHS` and
{data}`~dgeg_fuelsales.SA_MAX_ANNUAL_GAP`. The method is described in the
[data dictionary](data.md), which also says by how much changes of level distort
the adjusted values of the two columns on fuel oil by use.

## If DGEG changes its file

{func}`~dgeg_fuelsales.read_dgeg_file` maps each report row to a workbook
column by name and stops with an error on a row it does not know, or when one of
the 32 products is missing (only *Propileno* may be, as in DGEG's 2025 file). If DGEG adds or renames a product, add it to
`_COLUMNS` in `src/dgeg_fuelsales/core.py` (and a column to the workbook) and
run the update again.

## The workbook's formulas

Some aggregate columns in older years of the workbook are Excel formulas
(e.g. `=SUM(X2:Z2)`). {func}`~dgeg_fuelsales.read_panel` evaluates them itself,
so outputs never depend on values cached by Excel. Saving the workbook from
Python drops those cached values, so tools that read cached values directly
(such as `pandas.read_excel`) see blanks in those cells until Excel recalculates
the file; the package flags the workbook to recalculate when Excel opens it.

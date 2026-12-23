# dgeg-fuelsales

Monthly sales of 50 oil products in Portugal, in tonnes, from January 1995,
compiled from the statistics published by DGEG (Direção-Geral de Energia e
Geologia). The dataset comes as a long panel and as wide monthly time series
(CSV and Excel), with a small, typed Python package that downloads DGEG's
newest monthly file, adds it to the source workbook and rebuilds every output.

## Download the data

The files below run to **{{ last_month }}**. The site fetches DGEG's latest
figures every weekday and whenever the repository changes, so these links always
give the current version. It can be ahead of the repository for a few days after
DGEG publishes a month; for a fixed version to cite, use a
[release](https://github.com/hmorao95/dgeg_fuelsales_dataset/releases).

| File | Contents |
|---|---|
| [`oil_products_timeseries.csv`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_timeseries.csv) · [`oil_products_timeseries.xlsx`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_timeseries.xlsx) | Monthly time series, one column per product |
| [`oil_products_timeseries_sa.csv`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_timeseries_sa.csv) · [`oil_products_timeseries_sa.xlsx`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_timeseries_sa.xlsx) | The same series, seasonally adjusted |
| [`oil_products_wide.csv`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_wide.csv) · [`oil_products_wide.xlsx`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_wide.xlsx) | The time series with an ISO date column as well |
| [`oil_products_panel.csv`](https://hmorao95.github.io/dgeg_fuelsales_dataset/oil_products_panel.csv) | Long panel, one row per product and month |

The columns and units are described in the [data dictionary](data.md). When you
reuse the data, cite DGEG and the last month covered as well as this dataset.

## Update it yourself

```python
from dgeg_fuelsales import build, download_updates, read_dgeg_file, update_workbook

for path in download_updates():  # DGEG's newest files
    update_workbook(read_dgeg_file(path))  # add new months and revisions
build()  # rebuild outputs/
```

Or, from the repository root:

```bash
uv run dgeg-fuelsales refresh
```

```{toctree}
:maxdepth: 2
:caption: Guide

installation
usage
data
```

```{toctree}
:maxdepth: 2
:caption: Reference

api
changelog
```

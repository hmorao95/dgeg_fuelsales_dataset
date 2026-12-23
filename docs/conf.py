"""Sphinx configuration for the dgeg-fuelsales documentation site."""

from __future__ import annotations

import csv
from importlib import metadata
from pathlib import Path

project = "dgeg-fuelsales"
author = "Hugo Morão"
copyright = "2026, Hugo Morão"  # noqa: A001 - Sphinx requires this global name

try:
    release = metadata.version("dgeg-fuelsales")
except metadata.PackageNotFoundError:  # pragma: no cover - not installed
    release = "0.0.0"
version = release

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",  # Google-style docstrings
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "myst_parser",  # Markdown pages
]

# The last month in the files this build serves, shown on the home page.
with (Path(__file__).parents[1] / "outputs" / "oil_products_timeseries.csv").open(
    encoding="utf-8-sig", newline=""
) as _file:
    _last_month = [row["period"] for row in csv.DictReader(_file)][-1]  # e.g. 2026m10
myst_enable_extensions = ["substitution"]
myst_substitutions = {"last_month": _last_month}

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

# Autodoc: render type hints in the description, document members in source order.
autodoc_typehints = "description"
autodoc_member_order = "bysource"
autoclass_content = "both"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "pandas": ("https://pandas.pydata.org/docs/", None),
}

html_theme = "pydata_sphinx_theme"
# Publish the dataset with the site: every file in outputs/ is copied to the
# site root. The deployment refreshes them from DGEG first (docs.yml).
html_extra_path = ["../outputs"]
html_title = "dgeg-fuelsales"
html_theme_options = {
    "github_url": "https://github.com/hmorao95/dgeg_fuelsales_dataset",
    "navigation_with_keys": True,
}

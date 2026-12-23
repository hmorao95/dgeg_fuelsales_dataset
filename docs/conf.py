"""Sphinx configuration for the dgeg-fuelsales documentation site."""

from __future__ import annotations

from importlib import metadata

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
# site root, so each deployment serves the files committed on main.
html_extra_path = ["../outputs"]
html_title = "dgeg-fuelsales"
html_theme_options = {
    "github_url": "https://github.com/hmorao95/dgeg_fuelsales_dataset",
    "navigation_with_keys": True,
}

"""Unit tests for :mod:`dgeg_fuelsales`.

The tests never touch the network: downloads go through :func:`core._get`,
which is monkeypatched, or through a fake ``requests`` session. DGEG files and
source workbooks are synthetic, written with openpyxl in the same layout as
the real ones. One regression test rebuilds the repository's real workbook and
checks it against the committed outputs.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import fire
import numpy as np
import openpyxl
import pandas as pd
import pytest
import requests

from dgeg_fuelsales import (
    MONTHS,
    OUTPUT_FILES,
    SA_MIN_MONTHS,
    build,
    core,
    download_latest,
    download_updates,
    latest_file_url,
    read_dgeg_file,
    read_panel,
    seasonally_adjust,
    update_workbook,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

ROOT = Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------- #
# Synthetic DGEG file and workbook
# --------------------------------------------------------------------------- #

#: Workbook columns, in the order of the real 2025/2026 sheets.
PRODUCTS = [
    "Butano",
    "Propano",
    "Gás Auto",
    "Propileno",
    "Gasolina s/Chumbo 98",
    "Gasolina s/Chumbo 95",
    "Nafta Química e Aromáticos",
    "Petróleos (iluminante + carburante)",
    "Gasóleo rodoviário",
    "Gasóleo aquecimento",
    "Gasóleo colorido e marcado",
    "Fuelóleo nº3 BTE",
    "Fuelóleo nº4 BTE",
    "Coque de petróleo",
    "Lubrificantes",
    "Asfaltos",
    "Parafinas",
    "Solventes",
    "Fuelóleo para a produção de energia elétrica",
    "Fuelóleo para os restantes setores",
    "Mercado de Bancas Marítimas",
    "Gasóleo marítimo",
    "Gasóleo colorido e marcado marítimo",
    "Fuelóleo nº4 BTE marítimo",
    "Lubrificantes marítimo",
    "Mercado de Aviação",
    "Gasolina de aviação",
    "Jet",
    "Biocombustíveis",
    "Biodiesel incorporado no gasóleo",
    "Biodiesel fornecido diretamente ao mercado",
    "Biogasolina incorporada",
]

#: DGEG report rows: (label, workbook column it feeds, or None). ``"values"``
#: marks breakdown rows that carry numbers but feed no column; blank strings
#: are spacer rows.
LAYOUT: list[tuple[str, str | None]] = [
    ("Butano", "Butano"),
    ("Do qual engarrafado", "values"),
    ("Do qual petroquimica", "values"),
    ("Propano", "Propano"),
    ("Do qual engarrafado", "values"),
    ("Do qual petroquimica", "values"),
    ("Gás Auto", "Gás Auto"),
    ("Propileno", "Propileno"),
    ("Gasolina s/ Chumbo 98 (a)", "Gasolina s/Chumbo 98"),
    ("Gasolina s/ Chumbo 95 (b)", "Gasolina s/Chumbo 95"),
    ("Nafta Química e Aromáticos", "Nafta Química e Aromáticos"),
    ("Petróleos (Iluminante + carburante)", "Petróleos (iluminante + carburante)"),
    ("Gasóleo Rodoviário (c)", "Gasóleo rodoviário"),
    ("Gasóleo colorido e marcado destinado a aquecimento", "Gasóleo aquecimento"),
    (
        "Gasóleo colorido e marcado, exceto o destinado a aquecimento",
        "Gasóleo colorido e marcado",
    ),
    ("Fuelóleo nº3 BTE", "Fuelóleo nº3 BTE"),
    ("Fuelóleo nº4 BTE", "Fuelóleo nº4 BTE"),
    ("Coque de petróleo", "Coque de petróleo"),
    ("Lubrificantes", "Lubrificantes"),
    ("Asfaltos", "Asfaltos"),
    ("Parafinas", "Parafinas"),
    ("Solventes", "Solventes"),
    ("", None),
    ("Memo Fuel", None),
    (
        "Fuelóleo para a produção de energia elétrica (d)",
        "Fuelóleo para a produção de energia elétrica",
    ),
    ("Fuelóleo para os restantes setores", "Fuelóleo para os restantes setores"),
    ("", None),
    ("Mercado de Bancas Marítimas (e)", "Mercado de Bancas Marítimas"),
    ("Gasóleo (f)", "Gasóleo marítimo"),
    ("Gasóleo colorido e marcado", "Gasóleo colorido e marcado marítimo"),
    ("Fuelóleo Marítimo", "Fuelóleo nº4 BTE marítimo"),
    ("Lubrificantes", "Lubrificantes marítimo"),
    ("", None),
    ("Mercado de Aviação", "Mercado de Aviação"),
    ("Gasolina de aviação", "Gasolina de aviação"),
    ("Jet", "Jet"),
    ("", None),
    ("Biocombustíveis (g)", "Biocombustíveis"),
    ("Biodiesel incorporado no gasóleo", "Biodiesel incorporado no gasóleo"),
    (
        "Biodiesel fornecido diretamente ao mercado",
        "Biodiesel fornecido diretamente ao mercado",
    ),
    ("Biogasolina incorporada", "Biogasolina incorporada"),
    ("", None),
    ("(a) Inclui a gasolina 98 especial.", None),
]


def value(product: str, month: int, shift: float = 0.0) -> float:
    """Return the synthetic value of a product in a month."""
    return (PRODUCTS.index(product) + 1) * 100 + month + shift


def write_dgeg(
    path: Path,
    year: int,
    published: int,
    rows: Iterable[tuple[str, str | None]] = LAYOUT,
    shift: float = 0.0,
) -> Path:
    """Write a DGEG-style monthly sales file with ``published`` months filled."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append([None])
    ws.append(["Direção Geral de Energia e Geologia"])
    ws.append([f"Vendas Mensais de Produtos de Petróleo em Portugal {year}"])
    ws.append(["(dados provisórios)"])
    ws.append([0, *[None] * 12, "unidade: tonelada"])
    ws.append(["Mercado Interno", *MONTHS, "TOTAL"])
    for label, column in rows:
        if column is None:
            ws.append([label or None])
            continue
        product = column if column in PRODUCTS else "Butano"
        cells = [
            value(product, m, shift) if m <= published else 0 for m in range(1, 13)
        ]
        ws.append([label, *cells, sum(cells)])
    wb.save(path)
    return path


def write_workbook(path: Path, filled: dict[int, int]) -> Path:
    """Write a source workbook with one sheet per year and ``filled`` months."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # type: ignore[arg-type]
    for year, months in filled.items():
        ws = wb.create_sheet(str(year))
        ws.append([None, *PRODUCTS])
        for m, name in enumerate(MONTHS, start=1):
            ws.append([name, *[value(p, m) if m <= months else None for p in PRODUCTS]])
        ws.append(["TOTAL"])
    wb.save(path)
    return path


@pytest.fixture
def workbook(tmp_path: Path) -> Path:
    """Return a workbook with 2025 complete and 2026 filled for Jan-Feb."""
    return write_workbook(tmp_path / "dataset_fuel_sales.xlsx", {2025: 12, 2026: 2})


@pytest.fixture
def formula_workbook(tmp_path: Path) -> Path:
    """Return a small workbook with formulas, text numbers and blanks."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "1995"
    ws.append([None, "A", "B", "Total", "Net", "Text"])
    ws.append(["Janeiro", 1, 2, "=SUM(B2:C2)", "=SUM(B2:D2)-C2", "1 234*"])
    ws.append(["Fevereiro", 3, None, "=SUM(B3:C3)", "=D3+B3", "."])
    ws.append(["Março", None, None, None, None, None])  # not published yet
    ws.append(["TOTAL", "=SUM(B2:B4)"])
    other = wb.create_sheet("1996")
    other.append([None, "A"])
    other.append(["Janeiro", 5])
    wb.save(tmp_path / "formulas.xlsx")
    return tmp_path / "formulas.xlsx"


# --------------------------------------------------------------------------- #
# Download
# --------------------------------------------------------------------------- #

PAGE = """
<a href="/media/aaa/dgeg-omn-2025-12.xlsx">2025 (xlsx)</a>
<a href="/media/bbb/dgeg-omn-2026-08.xlsx">2026 (xlsx)</a>
<a href="/media/ccc/dgeg-omn-2024-12.xlsx">2024 (xlsx)</a>
<a href="/media/ddd/i007113.xls">1995 a 2000 (xls)</a>
"""


def test_latest_file_url_picks_newest() -> None:
    """The link with the largest year and month wins."""
    assert (
        latest_file_url(PAGE)
        == "https://www.dgeg.gov.pt/media/bbb/dgeg-omn-2026-08.xlsx"
    )


def test_latest_file_url_without_links() -> None:
    """A page with no yearly file is an error."""
    with pytest.raises(ValueError, match="no dgeg-omn"):
        latest_file_url("<html></html>")


def test_yearly_urls_read_revised_names() -> None:
    """Names with a revision date count, and a year's latest revision wins."""
    page = """
    <a href="/media/a/dgeg-omn-2022-12.xlsx">
    <a href="/media/b/dgeg-omn-2022-12_v20250305.xlsx">
    <a href="/media/c/dgeg-omn-2021-20230731.xlsx">
    <a href="/media/d/dgeg-omn-2020-12-20211130.xlsx">
    """
    assert core._yearly_urls(page) == {
        2020: f"{core.SITE_URL}/media/d/dgeg-omn-2020-12-20211130.xlsx",
        2021: f"{core.SITE_URL}/media/c/dgeg-omn-2021-20230731.xlsx",
        2022: f"{core.SITE_URL}/media/b/dgeg-omn-2022-12_v20250305.xlsx",
    }


def fake_site(
    monkeypatch: pytest.MonkeyPatch, folder: Path, published: dict[int, int]
) -> list[str]:
    """Serve DGEG's page with one file per year; return the file names fetched."""
    files = {
        f"dgeg-omn-{year}-{last:02d}.xlsx": write_dgeg(
            folder / "f.xlsx", year, last
        ).read_bytes()
        for year, last in published.items()
    }
    page = "".join(f'<a href="/media/x/{name}">' for name in files)
    fetched: list[str] = []

    def fake_get(url: str, _session: requests.Session | None = None) -> bytes:
        if url == core.PAGE_URL:
            return page.encode()
        fetched.append(url.rsplit("/", 1)[1])
        return files[fetched[-1]]

    monkeypatch.setattr(core, "_get", fake_get)
    return fetched


@pytest.mark.parametrize(
    ("published", "expected"),
    [
        ({2024: 12, 2026: 3}, ["dgeg-omn-2026-03.xlsx"]),
        (
            {2024: 12, 2025: 12, 2026: 3},
            ["dgeg-omn-2025-12.xlsx", "dgeg-omn-2026-03.xlsx"],
        ),
        ({2026: 12, 2027: 1}, ["dgeg-omn-2026-12.xlsx", "dgeg-omn-2027-01.xlsx"]),
        (
            {2026: 12, 2027: 12, 2028: 2},
            ["dgeg-omn-2026-12.xlsx", "dgeg-omn-2027-12.xlsx", "dgeg-omn-2028-02.xlsx"],
        ),
    ],
)
def test_download_updates_picks_files(
    monkeypatch: pytest.MonkeyPatch,
    workbook: Path,
    tmp_path: Path,
    published: dict[int, int],
    expected: list[str],
) -> None:
    """The newest file comes last, after the previous year's and any year with gaps."""
    fetched = fake_site(monkeypatch, tmp_path, published)
    paths = download_updates(workbook, tmp_path / "raw")
    assert [p.name for p in paths] == fetched == expected
    assert all(p.exists() for p in paths)


def test_download_updates_year_not_linked(
    monkeypatch: pytest.MonkeyPatch, workbook: Path, tmp_path: Path
) -> None:
    """A needed year without a link is an error, and nothing is downloaded."""
    fetched = fake_site(monkeypatch, tmp_path, {2025: 12, 2027: 1})
    with pytest.raises(ValueError, match="lacks months of 2026"):
        download_updates(workbook, tmp_path / "raw")
    assert fetched == []


def test_download_latest(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The newest file is fetched and saved under its own name."""
    calls: list[str] = []

    def fake_get(url: str, session: requests.Session | None = None) -> bytes:
        calls.append(url)
        return PAGE.encode() if url == core.PAGE_URL else b"xlsx-bytes"

    monkeypatch.setattr(core, "_get", fake_get)
    path = download_latest(tmp_path / "raw")
    assert path == tmp_path / "raw" / "dgeg-omn-2026-08.xlsx"
    assert path.read_bytes() == b"xlsx-bytes"
    assert calls == [
        core.PAGE_URL,
        "https://www.dgeg.gov.pt/media/bbb/dgeg-omn-2026-08.xlsx",
    ]


class FakeResponse:
    """A minimal stand-in for :class:`requests.Response`."""

    def __init__(self, status: int, content: bytes = b"ok") -> None:
        """Store the status and body."""
        self.status_code = status
        self.content = content

    def raise_for_status(self) -> None:
        """Raise like requests does for an error status."""
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


class FakeSession(requests.Session):
    """A session that replays canned responses instead of using the network."""

    def __init__(self, responses: list[FakeResponse | Exception] | None = None) -> None:
        """Keep the responses to replay, in order."""
        super().__init__()
        self.responses = list(responses or [FakeResponse(200)])
        self.urls: list[str] = []

    def get(self, url: str | bytes, **kwargs: object) -> FakeResponse:  # type: ignore[override]
        """Return (or raise) the next canned response."""
        self.urls.append(str(url))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Replace the retry pause with a recorder."""
    waits: list[float] = []
    monkeypatch.setattr("dgeg_fuelsales.core.time.sleep", waits.append)
    return waits


def test_get_retries_then_succeeds(no_sleep: list[float]) -> None:
    """Server errors and connection errors are retried."""
    session = FakeSession(
        [
            FakeResponse(500),
            requests.ConnectionError("down"),
            FakeResponse(200, b"page"),
        ]
    )
    assert core._get("https://x", session, retries=3, wait=2.0) == b"page"
    assert no_sleep == [2.0, 2.0]
    assert len(session.urls) == 3


def test_get_gives_up(no_sleep: list[float]) -> None:
    """The last error propagates once every attempt failed."""
    session = FakeSession([FakeResponse(500), FakeResponse(503)])
    with pytest.raises(requests.HTTPError, match="503"):
        core._get("https://x", session, retries=2)
    assert len(no_sleep) == 1


def test_get_rejects_zero_retries() -> None:
    """At least one attempt is required."""
    with pytest.raises(ValueError, match="at least 1"):
        core._get("https://x", FakeSession(), retries=0)


def test_get_default_session_sets_user_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a session, a fresh one with the package's User-Agent is used."""
    made: list[FakeSession] = []

    def factory() -> FakeSession:
        made.append(FakeSession())
        return made[-1]

    monkeypatch.setattr("dgeg_fuelsales.core.requests.Session", factory)
    assert core._get("https://x") == b"ok"
    assert "dgeg-fuelsales" in made[0].headers["User-Agent"]


# --------------------------------------------------------------------------- #
# Reading DGEG files
# --------------------------------------------------------------------------- #


def test_read_dgeg_file(tmp_path: Path) -> None:
    """Published months are read, by product, into workbook columns."""
    dgeg = read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2027, published=3))
    assert dgeg.year == 2027
    assert sorted(dgeg.months) == [1, 2, 3]
    assert dgeg.last_month == 3
    assert set(dgeg.months[1]) == set(PRODUCTS)
    # Marine rows reuse generic names but land in the marine columns.
    assert dgeg.months[2]["Gasóleo marítimo"] == value("Gasóleo marítimo", 2)
    assert dgeg.months[2]["Lubrificantes"] == value("Lubrificantes", 2)
    assert dgeg.months[3]["Lubrificantes marítimo"] == value(
        "Lubrificantes marítimo", 3
    )


def test_read_dgeg_file_no_months_published(tmp_path: Path) -> None:
    """A file with nothing published has no months."""
    dgeg = read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2027, published=0))
    assert dgeg.months == {}
    assert dgeg.last_month == 0


def test_read_dgeg_file_unknown_product(tmp_path: Path) -> None:
    """A product DGEG adds must be mapped before it can be read."""
    rows = [*LAYOUT[:5], ("Hidrogénio", "values"), *LAYOUT[5:]]
    with pytest.raises(ValueError, match=r"unmapped DGEG row .*Hidrogénio"):
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2027, 1, rows))


def test_read_dgeg_file_missing_product(tmp_path: Path) -> None:
    """A file with fewer products than expected is rejected."""
    rows = [r for r in LAYOUT if r[0] != "Jet"]
    with pytest.raises(
        ValueError, match="expected 32 products, found 31; missing: Jet"
    ):
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2027, 1, rows))


def test_read_dgeg_file_without_propileno(workbook: Path, tmp_path: Path) -> None:
    """A file without the Propileno row is read, and its cells are left alone."""
    rows = [r for r in LAYOUT if r[0] != "Propileno"]
    dgeg = read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2026, 3, rows))
    assert set(PRODUCTS) - set(dgeg.months[1]) == {"Propileno"}
    result = update_workbook(dgeg, workbook)
    assert (result.added, result.revisions) == (("Março",), ())
    panel = read_panel(workbook).set_index(["product", "year", "month"])["consumption"]
    assert panel["Propileno", 2026, 2] == value("Propileno", 2)
    assert pd.isna(panel["Propileno", 2026, 3])  # not reported is not zero


def test_read_dgeg_file_naval_fuel_oil(tmp_path: Path) -> None:
    """The 2022 file's name for marine fuel oil feeds the marine fuel oil column."""
    naval = "Fuelóleo Naval BTE (com baixo teor de enxofre, <=1%)"
    rows = [(naval if r[0] == "Fuelóleo Marítimo" else r[0], r[1]) for r in LAYOUT]
    dgeg = read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2022, 1, rows))
    column = "Fuelóleo nº4 BTE marítimo"
    assert dgeg.months[1][column] == value(column, 1)


def test_read_dgeg_file_two_rows_for_one_product(tmp_path: Path) -> None:
    """Two rows that feed one column are rejected, not overwritten."""
    rows = [*LAYOUT[:5], ("Butano", "Butano"), *LAYOUT[5:]]
    with pytest.raises(ValueError, match="second row for 'Butano'"):
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2027, 1, rows))


def test_read_dgeg_file_not_a_dgeg_file(tmp_path: Path) -> None:
    """A workbook without the title and header is rejected."""
    pd.DataFrame({"a": [1]}).to_excel(tmp_path / "other.xlsx", index=False)
    with pytest.raises(ValueError, match="not a DGEG monthly sales file"):
        read_dgeg_file(tmp_path / "other.xlsx")


def test_read_dgeg_file_bad_month_header(tmp_path: Path) -> None:
    """Month names other than DGEG's are rejected."""
    path = write_dgeg(tmp_path / "f.xlsx", 2027, 1)
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    assert ws is not None
    ws.cell(6, 2, "January")
    wb.save(path)
    with pytest.raises(ValueError, match="unexpected month header"):
        read_dgeg_file(path)


def test_read_real_dgeg_file() -> None:
    """The DGEG file kept in the repository parses to 2026 through August."""
    dgeg = read_dgeg_file(ROOT / "data" / "raw" / "dgeg" / "dgeg-omn-2026-08.xlsx")
    assert (dgeg.year, dgeg.last_month) == (2026, 8)
    assert dgeg.months[8]["Jet"] == 191151
    assert dgeg.months[6]["Propileno"] == 6


# --------------------------------------------------------------------------- #
# Updating the workbook
# --------------------------------------------------------------------------- #


def test_update_adds_months(workbook: Path, tmp_path: Path) -> None:
    """Empty months are filled and reported as added."""
    result = update_workbook(
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2026, 4)), workbook
    )
    assert result.added == ("Março", "Abril")
    assert result.revisions == ()
    assert result.saved
    ws = openpyxl.load_workbook(workbook)["2026"]
    assert ws.cell(5, PRODUCTS.index("Jet") + 2).value == value("Jet", 4)
    assert openpyxl.load_workbook(workbook).calculation.fullCalcOnLoad


def test_update_reports_revisions(workbook: Path, tmp_path: Path) -> None:
    """Changed values in filled months are written and reported."""
    result = update_workbook(
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2026, 2, shift=0.5)), workbook
    )
    assert result.added == ()
    assert len(result.revisions) == 2 * len(PRODUCTS)
    first = result.revisions[0]
    assert (first.month, first.product, first.old, first.new) == (
        1,
        "Butano",
        101.0,
        101.5,
    )


def test_update_nothing_new(workbook: Path, tmp_path: Path) -> None:
    """When nothing changed, the workbook is not rewritten."""
    before = workbook.read_bytes()
    result = update_workbook(
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2026, 2)), workbook
    )
    assert (result.added, result.revisions, result.saved) == ((), (), False)
    assert workbook.read_bytes() == before


def test_update_creates_new_year(workbook: Path, tmp_path: Path) -> None:
    """A new year gets its own sheet with the product header."""
    result = update_workbook(
        read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2027, 1)), workbook
    )
    assert result.added == ("Janeiro",)
    ws = openpyxl.load_workbook(workbook)["2027"]
    assert [ws.cell(1, c).value for c in range(2, 34)] == PRODUCTS
    assert ws.cell(13, 1).value == "Dezembro"


def test_update_missing_column(tmp_path: Path) -> None:
    """A sheet without a column the DGEG file has is an error."""
    path = tmp_path / "wb.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "2026"
    ws.append([None, "Butano"])
    ws.append(["Janeiro"])
    wb.save(path)
    with pytest.raises(ValueError, match="no column for"):
        update_workbook(read_dgeg_file(write_dgeg(tmp_path / "f.xlsx", 2026, 1)), path)


# --------------------------------------------------------------------------- #
# Reading the workbook and building outputs
# --------------------------------------------------------------------------- #


def test_read_panel_evaluates_formulas(formula_workbook: Path) -> None:
    """Formulas, text numbers and blanks are read like Excel would show them."""
    panel = read_panel(formula_workbook).set_index(["product", "year", "month"])[
        "consumption"
    ]
    assert panel["Total", 1995, 1] == 3
    assert panel["Net", 1995, 1] == 4  # SUM(B:D) - C = 1 + 2 + 3 - 2
    assert panel["Total", 1995, 2] == 3  # blank counts as zero
    assert panel["Net", 1995, 2] == 6  # a formula that references a formula
    assert panel["Text", 1995, 1] == 1234
    assert pd.isna(panel["Text", 1995, 2])  # "." is missing
    assert pd.isna(panel["B", 1995, 2])  # listed but blank keeps its row
    assert (1995, 3) not in {(y, m) for _, y, m in panel.index}  # unpublished
    assert panel["A", 1996, 1] == 5


def test_read_panel_unsupported_formula(tmp_path: Path) -> None:
    """Formulas other than sums and differences are refused."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "1995"
    ws.append([None, "A", "B"])
    ws.append(["Janeiro", 1, "=AVERAGE(B2:B2)"])
    wb.save(tmp_path / "wb.xlsx")
    with pytest.raises(ValueError, match="unsupported formula"):
        read_panel(tmp_path / "wb.xlsx")


def test_build_writes_outputs(workbook: Path, tmp_path: Path) -> None:
    """Build writes the panel, wide and time-series files."""
    result = build(workbook, tmp_path / "out")
    assert (result.first, result.last, result.months) == ("2025m1", "2026m2", 14)
    assert result.products == len(PRODUCTS)
    assert result.panel_rows == 14 * len(PRODUCTS)
    assert [p.name for p in result.files] == list(OUTPUT_FILES)

    panel = pd.read_csv(
        tmp_path / "out" / "oil_products_panel.csv", encoding="utf-8-sig"
    )
    assert list(panel.columns) == [
        "period",
        "date_monthly",
        "year",
        "month",
        "product_id",
        "product",
        "consumption",
    ]
    assert (
        panel.loc[panel["product"] == "Asfaltos", "product_id"].iloc[0] == 1
    )  # alphabetical

    ts = pd.read_csv(
        tmp_path / "out" / "oil_products_timeseries.csv", encoding="utf-8-sig"
    )
    assert ts["period"].tolist()[:2] == ["2025m1", "2025m2"]
    assert ts.loc[13, "Jet"] == value("Jet", 2)

    wide = pd.read_excel(tmp_path / "out" / "oil_products_wide.xlsx")
    assert list(wide.columns[:2]) == ["period", "date_monthly"]
    assert len(wide) == 14

    # 14 months is too short to adjust: same layout, every value blank
    sa = pd.read_csv(
        tmp_path / "out" / "oil_products_timeseries_sa.csv", encoding="utf-8-sig"
    )
    assert list(sa.columns) == list(ts.columns)
    assert sa[PRODUCTS].isna().all().all()


def test_build_fills_gaps_in_index(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A month with no data inside the range still gets a row, and a warning."""
    path = write_workbook(tmp_path / "wb.xlsx", {2024: 1, 2025: 1})
    with caplog.at_level("WARNING", logger="dgeg_fuelsales"):
        result = build(path, tmp_path / "out")
    assert "No data for 2024m2, 2024m3" in caplog.text
    assert result.months == 13  # 2024m1 .. 2025m1
    ts = pd.read_csv(
        tmp_path / "out" / "oil_products_timeseries.csv", encoding="utf-8-sig"
    )
    assert ts.loc[1, "period"] == "2024m2"
    assert ts[PRODUCTS].iloc[1].isna().all()


#: Each total in the dataset and the columns that add up to it.
TOTALS = {
    "Mercado de Bancas Marítimas": [
        "Gasóleo marítimo",
        "Gasóleo colorido e marcado marítimo",
        "Fuelóleo nº4 BTE marítimo",
        "Lubrificantes marítimo",
    ],
    "Mercado de Aviação": ["Gasolina de aviação", "Jet"],
    "Biocombustíveis": [
        "Biodiesel incorporado no gasóleo",
        "Biodiesel fornecido diretamente ao mercado",
        "Biogasolina incorporada",
    ],
}


@pytest.mark.parametrize("year", [2022, 2025])
def test_committed_totals_add_up(year: int) -> None:
    """In the years corrected from DGEG's revised files, totals equal their parts."""
    ts = pd.read_csv(
        ROOT / "outputs" / "oil_products_timeseries.csv", encoding="utf-8-sig"
    )
    months = ts[ts["period"].str.startswith(f"{year}m")]
    assert len(months) == 12
    for total, parts in TOTALS.items():
        assert (months[parts].sum(axis=1) == months[total]).all(), total
    fuel_oil = months["Fuelóleo nº3 BTE"] + months["Fuelóleo nº4 BTE"]
    by_use = (
        months["Fuelóleo para a produção de energia elétrica"]
        + months["Fuelóleo para os restantes setores"]
    )
    assert (fuel_oil == by_use).all()


def test_build_also_to(workbook: Path, tmp_path: Path) -> None:
    """Extra folders receive the outputs and the workbook."""
    extra = tmp_path / "extra"
    extra.mkdir()
    result = build(workbook, tmp_path / "out", also_to=[extra])
    assert len(result.files) == 2 * len(OUTPUT_FILES) + 1
    for name in OUTPUT_FILES:
        assert (extra / name).read_bytes() == (tmp_path / "out" / name).read_bytes()
    assert (extra / workbook.name).read_bytes() == workbook.read_bytes()


def test_build_matches_committed_outputs(tmp_path: Path) -> None:
    """Rebuilding the repository's workbook reproduces the committed CSVs."""
    build(ROOT / "data" / "processed" / "dataset_fuel_sales.xlsx", tmp_path)
    for name in (
        "oil_products_panel.csv",
        "oil_products_wide.csv",
        "oil_products_timeseries.csv",
    ):
        fresh = pd.read_csv(tmp_path / name, encoding="utf-8-sig")
        committed = pd.read_csv(ROOT / "outputs" / name, encoding="utf-8-sig")
        pd.testing.assert_frame_equal(fresh, committed, check_exact=False, rtol=1e-12)
    # Adjusted values are rounded to 0.1 t; other platforms' floating point can
    # flip the last digit, so compare with a small absolute tolerance.
    name = "oil_products_timeseries_sa.csv"
    fresh = pd.read_csv(tmp_path / name, encoding="utf-8-sig")
    committed = pd.read_csv(ROOT / "outputs" / name, encoding="utf-8-sig")
    pd.testing.assert_frame_equal(fresh, committed, check_exact=False, rtol=0, atol=0.2)


def test_data_dictionary_fuel_oil_by_use() -> None:
    """The table on the changes of level quotes the published figures."""
    ts = pd.read_csv(
        ROOT / "outputs" / "oil_products_timeseries.csv",
        encoding="utf-8-sig",
        index_col="period",
    )[
        [
            "Fuelóleo para a produção de energia elétrica",
            "Fuelóleo para os restantes setores",
        ]
    ]
    ts["Sum"] = ts.sum(axis=1)
    years = ts.groupby(ts.index.str[:4]).sum()
    text = (ROOT / "DATA_DICTIONARY.md").read_text(encoding="utf-8")
    table = text.split("#### Changes of level", 1)[1].split("\n- **", 1)[0]
    rows = [
        line.split("|")[1:-1]
        for line in table.splitlines()
        if line[:3] in {"| `", "| 2"}
    ]
    assert len(rows) == 10  # the months on both sides of three jumps, four years
    for label, *shown in rows:
        key = label.strip(" `")
        figures = ts.loc[key] if "m" in key else years.loc[key]
        assert [f"{figure:,.0f}" for figure in figures] == [s.strip() for s in shown]


# --------------------------------------------------------------------------- #
# Seasonal adjustment
# --------------------------------------------------------------------------- #


def seasonal_series(years: int = 10) -> pd.Series:
    """A growing series with a fixed multiplicative seasonal pattern."""
    index = pd.date_range("2010-01-01", periods=12 * years, freq="MS")
    pattern = 1 + 0.3 * np.sin(2 * np.pi * (index.month - 1) / 12)
    trend = 1000 * 1.002 ** np.arange(len(index))
    return pd.Series(trend * pattern, index=index)


def test_seasonally_adjust_removes_seasonality() -> None:
    """The adjusted series follows the trend and keeps the annual totals."""
    s = seasonal_series()
    sa = seasonally_adjust(s.to_frame("A"))["A"]
    trend = 1000 * 1.002 ** np.arange(len(s))
    assert np.abs(sa.to_numpy() / trend - 1).max() < 0.02
    years = pd.DatetimeIndex(s.index).year
    totals = sa.groupby(years).sum() / s.groupby(years).sum()
    assert np.abs(totals - 1).max() < 0.01
    assert sa.round(1).equals(sa)  # rounded to 0.1 t


def test_seasonally_adjust_skips_unsuitable_series() -> None:
    """Short, gappy or non-positive series are left blank."""
    s = seasonal_series()
    gappy, zero, late = s.copy(), s.copy(), s.copy()
    gappy.iloc[50] = np.nan
    zero.iloc[50] = 0
    late.iloc[: len(s) - SA_MIN_MONTHS + 1] = np.nan  # 35 months left
    wide = pd.DataFrame({"gappy": gappy, "zero": zero, "late": late, "empty": np.nan})
    assert seasonally_adjust(wide).isna().all().all()


def test_seasonally_adjust_trims_to_published_span() -> None:
    """Months before a product's first figure stay blank."""
    s = seasonal_series()
    s.iloc[:24] = np.nan
    sa = seasonally_adjust(s.to_frame("A"))["A"]
    assert sa.iloc[:24].isna().all()
    assert sa.iloc[24:].notna().all()


def test_seasonally_adjust_quality_check(monkeypatch: pytest.MonkeyPatch) -> None:
    """A product whose annual totals move too much is not published."""
    monkeypatch.setattr("dgeg_fuelsales.core.SA_MAX_ANNUAL_GAP", -1.0)
    assert seasonally_adjust(seasonal_series().to_frame("A")).isna().all().all()


def test_annual_gap_needs_a_full_year() -> None:
    """Without a complete calendar year the gap is infinite."""
    s = seasonal_series().iloc[3:14]
    assert core._annual_gap(s, s) == float("inf")


# --------------------------------------------------------------------------- #
# Command line
# --------------------------------------------------------------------------- #


def run_cli(*args: str) -> str:
    """Run a CLI command through Fire and return its output."""
    result = fire.Fire(core._Cli, command=list(args))
    assert isinstance(result, str)
    return result


def test_cli_build(workbook: Path, tmp_path: Path) -> None:
    """``build`` summarises what it wrote, copying to ``--also-to``."""
    extra = tmp_path / "extra"
    extra.mkdir()
    out = run_cli(
        "build",
        "--workbook",
        str(workbook),
        "--outputs",
        str(tmp_path / "out"),
        "--also-to",
        str(extra),
    )
    assert "2025m1 -> 2026m2 (14 months)" in out
    assert f"{2 * len(OUTPUT_FILES) + 1} files written" in out
    assert (extra / "oil_products_panel.csv").exists()


def cli_build_to(workbook: Path, also_to: str) -> str:
    """Run ``build --also-to`` from the working directory."""
    return run_cli("build", "--workbook", str(workbook), "--also-to", also_to)


@pytest.mark.parametrize(
    ("also_to", "folders"),
    [
        ("[a,b]", ["a", "b"]),
        ("[a, b]", ["a", "b"]),
        ("a,b", ["a", "b"]),
        ("[a]", ["a"]),
        ("[../work/a,../work/b]", ["a", "b"]),
        ("[..\\work\\a,b]", ["a", "b"]),
        ("[{cwd}/a,{cwd}/sub/x]", ["a", "sub/x"]),
        ("[my-paper,sub/x]", ["my-paper", "sub/x"]),
        ("[my folder, ../work/Secção de dados]", ["my folder", "Secção de dados"]),
        ("[2025,a#b]", ["2025", "a#b"]),
        ('["../work/x,y","b"]', ["x,y", "b"]),
        ("['../work/x,y',b]", ["x,y", "b"]),
        ("'[../work/a,../work/b]'", ["a", "b"]),  # as cmd.exe passes it on
        ("x,y", ["x,y"]),
        ("../work/x,y", ["x,y"]),
        ("{cwd}/my folder", ["my folder"]),
        ("2025", ["2025"]),
        ("a#b", ["a#b"]),
    ],
)
def test_cli_also_to_forms(
    workbook: Path,
    workdir: Path,
    monkeypatch: pytest.MonkeyPatch,
    also_to: str,
    folders: list[str],
) -> None:
    """``--also-to`` takes one folder, or several in brackets, however they are named."""
    if "\\" in also_to and sys.platform != "win32":
        pytest.skip("a backslash separates folders on Windows only")
    work = workdir / "work"
    names = [
        "a",
        "b",
        "sub/x",
        "my-paper",
        "my folder",
        "Secção de dados",
        "2025",
        "a#b",
        "x,y",
    ]
    for name in names:
        (work / name).mkdir(parents=True)
    monkeypatch.chdir(work)
    out = cli_build_to(workbook, also_to.replace("{cwd}", str(work)))
    copies = len(OUTPUT_FILES) + 1  # the outputs and the workbook
    assert f"{len(OUTPUT_FILES) + len(folders) * copies} files written" in out
    received = {
        name: len([p for p in (work / name).iterdir() if p.is_file()]) for name in names
    }
    assert received == {name: copies if name in folders else 0 for name in names}


@pytest.mark.parametrize(
    ("text", "names"),
    [
        (r"[C:\Users\Zé\my paper,D:\b]", [r"C:\Users\Zé\my paper", r"D:\b"]),
        ("[C:/a-b,//server/share/c]", ["C:/a-b", "//server/share/c"]),
        ("[/home/zé/a,/home/zé/l'eau]", ["/home/zé/a", "/home/zé/l'eau"]),
        (r"""["C:\temp\new",'../b']""", [r"C:\temp\new", "../b"]),
        (r"C:\temp\new", [r"C:\temp\new"]),
        ("[a,,b,]", ["a", "b"]),
    ],
)
def test_folder_names(text: str, names: list[str]) -> None:
    """The text of ``--also-to`` is split as typed, whichever system it names."""
    assert core._folder_names(text) == names


@pytest.mark.parametrize("command", ["build", "refresh"])
def test_cli_also_to_missing_folder(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    workbook: Path,
    workdir: Path,
    command: str,
) -> None:
    """A folder that is not there is named before anything is read or written."""
    monkeypatch.setattr(core, "_get", lambda *_: pytest.fail("downloaded something"))
    (workdir / "a").mkdir()
    before = workbook.read_bytes()
    argv = ["dgeg-fuelsales", command, "--workbook", str(workbook)]
    monkeypatch.setattr(sys, "argv", [*argv, "--also-to", "[a,../no-such,b c]"])
    with pytest.raises(SystemExit) as excinfo:
        core.main()
    assert excinfo.value.code == 1
    error = capsys.readouterr().err
    assert str(Path("../no-such")) in error
    assert "b c" in error
    assert not (workdir / "outputs").exists()
    assert not list((workdir / "a").iterdir())
    assert workbook.read_bytes() == before


@pytest.mark.parametrize("also_to", ["", " ", ",", "[]"])
def test_cli_also_to_no_folder(workbook: Path, also_to: str) -> None:
    """An empty ``--also-to`` is refused, not read as the current folder."""
    with pytest.raises(ValueError, match="names no folder"):
        cli_build_to(workbook, also_to)


def test_cli_refresh_also_to(
    monkeypatch: pytest.MonkeyPatch, workbook: Path, tmp_path: Path, workdir: Path
) -> None:
    """``refresh`` copies to several folders as ``build`` does."""
    fake_site(monkeypatch, tmp_path, {2025: 12, 2026: 3})
    for name in ("my-paper", "b"):
        (workdir / name).mkdir()
    run_cli("refresh", "--workbook", str(workbook), "--also-to", "[./my-paper,./b]")
    for name in ("my-paper", "b"):
        assert len(list((workdir / name).iterdir())) == len(OUTPUT_FILES) + 1


def test_cli_update_with_file(workbook: Path, tmp_path: Path) -> None:
    """``update --file`` lists added months and revisions."""
    path = write_dgeg(tmp_path / "f.xlsx", 2026, 3, shift=0.0)
    wb = openpyxl.load_workbook(workbook)
    wb["2026"].cell(2, 2, 1.0)  # change January Butano so DGEG revises it
    wb.save(workbook)
    out = run_cli("update", "--file", str(path), "--workbook", str(workbook))
    assert "2026: added Março; 1 revised value(s); workbook saved" in out
    assert "Janeiro Butano: 1.0 -> 101" in out


def test_cli_refresh_downloads(
    monkeypatch: pytest.MonkeyPatch, workbook: Path, tmp_path: Path
) -> None:
    """``refresh`` downloads the last two years' files, updates and rebuilds."""
    fetched = fake_site(monkeypatch, tmp_path, {2025: 12, 2026: 3})
    out = run_cli(
        "refresh",
        "--workbook",
        str(workbook),
        "--outputs",
        str(tmp_path / "out"),
        "--dest",
        str(tmp_path / "raw"),
    )
    assert fetched == ["dgeg-omn-2025-12.xlsx", "dgeg-omn-2026-03.xlsx"]
    assert all((tmp_path / "raw" / name).exists() for name in fetched)
    assert "2025: added no new months; 0 revised value(s)" in out
    assert "added Março" in out
    assert "2025m1 -> 2026m3" in out


def test_cli_refresh_adds_previous_year(
    monkeypatch: pytest.MonkeyPatch, workbook: Path, tmp_path: Path
) -> None:
    """The first ``refresh`` of a year adds the old year's missing months too."""
    fake_site(monkeypatch, tmp_path, {2026: 12, 2027: 1})
    out = run_cli(
        "refresh",
        "--workbook",
        str(workbook),
        "--outputs",
        str(tmp_path / "out"),
        "--dest",
        str(tmp_path / "raw"),
    )
    lines = out.splitlines()
    assert lines[0].startswith("2026: added Março")
    assert "Novembro, Dezembro" in lines[0]
    assert lines[1].startswith("2027: added Janeiro;")
    ts = pd.read_csv(
        tmp_path / "out" / "oil_products_timeseries.csv", encoding="utf-8-sig"
    )
    assert ts["period"].iloc[-1] == "2027m1"
    assert ts[PRODUCTS].notna().all().all()


def test_cli_download(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """``download`` prints where the file was saved."""
    monkeypatch.setattr(
        core,
        "_get",
        lambda url, _session=None: PAGE.encode() if url == core.PAGE_URL else b"x",
    )
    out = run_cli("download", "--dest", str(tmp_path))
    assert out.endswith("dgeg-omn-2026-08.xlsx")


def test_main_reports_errors(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An expected error prints one line and exits with code 1."""
    monkeypatch.setattr(
        sys, "argv", ["dgeg-fuelsales", "update", "--file", "missing.xlsx"]
    )
    with pytest.raises(SystemExit) as excinfo:
        core.main()
    assert excinfo.value.code == 1
    assert capsys.readouterr().err.startswith("Error:")


# --------------------------------------------------------------------------- #
# Packaging metadata
# --------------------------------------------------------------------------- #


def _file_version(path: Path, pattern: str) -> str:
    """Return the first version captured by ``pattern`` in ``path``."""
    import re

    match = re.search(pattern, path.read_text(encoding="utf-8"), re.MULTILINE)
    assert match is not None, f"no version found in {path}"
    return match.group(1)


def test_pyproject_and_citation_versions_agree() -> None:
    """The pyproject.toml and CITATION.cff versions must stay in lockstep."""
    pyproject = _file_version(ROOT / "pyproject.toml", r'^version = "([^"]+)"')
    citation = _file_version(ROOT / "CITATION.cff", r'^version:\s*"?([^"\s]+)"?')
    assert pyproject == citation

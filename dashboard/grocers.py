"""The Canadian grocery project: read the workbook and work out its results.

Loblaw, Metro and Empire don't file with the SEC, so their figures are typed into an Excel workbook
in data/, with the page of the annual report each one came from. The conclusion is in the same
workbook. Until every figure, page number and answer is there, the project counts as a draft and
the site doesn't link to it.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from openpyxl import load_workbook

from .ratios import pe_ratio, profit_margin, revenue_growth

DATA = Path(__file__).resolve().parent.parent / "data"
PATTERN = "Grocery-company-comparison*.xlsx"

# Company: (first row of its block, the cell with its report link, the column with its share price)
COMPANIES = {"Loblaw": (5, "B15", "B"), "Metro": (13, "B16", "C"), "Empire": (21, "B17", "D")}
FIELDS = ["weeks", "sales", "profit", "adjusted_profit", "eps", "adjusted_eps"]  # in the workbook's order
YEARS = "BCD"  # the columns, latest year first
ANSWERS = {"answer": "A6", "growth": "A10", "profit": "A14", "price": "A18", "risk": "A22"}
FIGURES = len(COMPANIES) * (len(FIELDS) * len(YEARS) + 1) + 1  # one share price each, and one date
PAGES = len(COMPANIES) * len(FIELDS)


def number(value):
    """A typed figure as a float: 1234.5, "1,234.5" and "$1,234.5" all work. None if it isn't a number."""
    if value is None or isinstance(value, (bool, dt.date)):
        return None
    try:
        return float(str(value).replace(",", "").replace("$", "").replace("−", "-").strip())
    except ValueError:
        return None


def text(value) -> str:
    """A cell as text. Excel saves the page number 15 as 15.0."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return "" if value is None else str(value).strip()


def date(value):
    """A date cell, or a date typed as 2027-01-08. None if it is anything else."""
    if isinstance(value, dt.datetime):
        return value.date()
    try:
        return dt.date.fromisoformat(text(value))
    except ValueError:
        return None


def read(path: Path) -> dict:
    """Everything that was typed into the workbook."""
    book = load_workbook(path)
    data, start, conclusion = book["Data"], book["Start here"], book["Conclusion"]
    companies = []
    for name, (row, report, price) in COMPANIES.items():
        if data[f"A{row - 1}"].value != name:
            raise ValueError(f"{path.name}: {name} should be in cell A{row - 1} of the Data tab. Was a row added or removed?")
        companies.append({
            "name": name, "report": start[report].hyperlink.target, "price": number(data[f"{price}29"].value),
            "years": [{"year": text(data[f"{col}{row - 1}"].value),
                       **{field: number(data[f"{col}{row + i}"].value) for i, field in enumerate(FIELDS)}} for col in YEARS],
            "pages": {field: text(data[f"E{row + i}"].value) for i, field in enumerate(FIELDS)}})
    return {"companies": companies, "price_date": date(data["B30"].value),
            "answers": {key: text(conclusion[cell].value) for key, cell in ANSWERS.items()}}


def results(company: dict) -> dict:
    """The same results as the workbook's Analysis tab."""
    now, before, oldest = company["years"]
    per_week = [y["sales"] / y["weeks"] if y["sales"] and y["weeks"] else None for y in (now, before)]
    two_years = revenue_growth(now["sales"], oldest["sales"])
    return {
        "growth": revenue_growth(now["sales"], before["sales"]),
        "growth_before": revenue_growth(before["sales"], oldest["sales"]),
        "growth_average": None if two_years is None else (1 + two_years) ** 0.5 - 1,
        "growth_per_week": revenue_growth(*per_week),
        "margins": [profit_margin(y["profit"], y["sales"]) for y in company["years"]],
        "adjusted_margins": [profit_margin(y["adjusted_profit"], y["sales"]) for y in company["years"]],
        "pe": pe_ratio(company["price"], now["eps"]),
        "adjusted_pe": pe_ratio(company["price"], now["adjusted_eps"]),
    }


def checks(project: dict) -> list[str]:
    """Figures that look like a typing mistake. The limits are wide, so a real figure should pass."""
    found = []
    for c in project["companies"]:
        for y in c["years"]:
            label = f"{c['name']}, {y['year']}"
            if y["weeks"] not in (None, 52, 53):
                found.append(f"{label}: a fiscal year here is 52 or 53 weeks.")
            if y["sales"] is not None and not 1_000 <= y["sales"] <= 200_000:
                found.append(f"{label}: sales should be in millions of dollars.")
            margin = profit_margin(y["profit"], y["sales"])
            if margin is not None and abs(margin) > 0.15:
                found.append(f"{label}: profit is more than 15% of sales, which is very high for a grocer.")
        for new, old in zip(c["years"], c["years"][1:]):
            growth = revenue_growth(new["sales"], old["sales"])
            if growth is not None and abs(growth) > 0.25:
                found.append(f"{c['name']}: sales changed by more than 25% between {old['year']} and {new['year']}.")
        shares = [y["profit"] / y["eps"] for y in c["years"] if y["profit"] is not None and y["eps"]]
        if shares and (min(shares) <= 0 or max(shares) > 1.25 * min(shares)):
            found.append(f"{c['name']}: profit and EPS don't fit together in every year. Check for a typo or a stock split.")
        pe = results(c)["pe"]
        if pe is not None and not 5 <= pe <= 60:
            found.append(f"{c['name']}: a P/E of {pe:.0f} is unusual for a grocer. Check the share price and EPS.")
    if project["price_date"] and project["price_date"] > dt.datetime.now(dt.UTC).date():
        found.append("The date of the share prices is in the future.")
    return found


def progress(project: dict) -> dict:
    """How much of the workbook is filled in."""
    companies = project["companies"]
    typed = [y[field] for c in companies for y in c["years"] for field in FIELDS]
    typed += [c["price"] for c in companies] + [project["price_date"]]
    return {"figures": sum(v is not None for v in typed), "allFigures": FIGURES,
            "pages": sum(bool(page) for c in companies for page in c["pages"].values()), "allPages": PAGES,
            "answers": sum(bool(a) for a in project["answers"].values()), "allAnswers": len(ANSWERS)}


def load(folder: Path = DATA) -> dict | None:
    """The project from the fullest workbook in the folder, or None if there is no workbook yet."""
    projects = [read(path) for path in sorted(folder.glob(PATTERN))]
    return max(projects, key=lambda p: sum(progress(p)[k] for k in ("figures", "pages", "answers")), default=None)


def site_project(project: dict) -> dict:
    """What the Grocers screen needs."""
    done = progress(project)
    problems = checks(project)
    complete = all(done[k] == done["all" + k.capitalize()] for k in ("figures", "pages", "answers"))
    return {"done": complete and not problems, "progress": done, "checks": problems,
            "priceDate": project["price_date"].isoformat() if project["price_date"] else None,
            "answers": project["answers"],
            "companies": [{**c, "results": results(c)} for c in project["companies"]]}

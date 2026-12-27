# Finance Dashboard

[![tests](https://github.com/sebastiancj2024-arch/finance-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/sebastiancj2024-arch/finance-dashboard/actions/workflows/tests.yml)

A web app that shows how healthy 19 US and Canadian companies are, and what their market values are counting on. The numbers come from the annual reports they file with the SEC.

**Live site: [sebastiancj2024-arch.github.io/finance-dashboard](https://sebastiancj2024-arch.github.io/finance-dashboard/)**

![The start page: Apple's score of 7 out of 10, and the cash growth four market values need](docs/screenshot.png)

## What it does
- **Companies:** search, sort and filter all 19, and save the ones you follow.
- **Company:** a score out of 10, six ratios, cash flow, and five years of figures. Each year links to the annual report it came from, and "Show the math" opens the calculation behind each result. Choose another year and the whole page changes to it.
- **Compare:** two companies side by side, with five years of any ratio.
- **Valuation:** how fast each company's cash would have to grow to be worth its market value. You can change the assumptions.
- **Ratios:** what each ratio means, and where every company stands on it.
- **Grocers:** a comparison of Loblaw, Metro and Empire. It joins the menu when its workbook is finished.

It works on a phone, with a keyboard and in dark mode. A link can open one screen directly, for example `#shop` or `#compare-aapl-msft`.

## How the valuation works
It's a discounted cash flow model run backwards. The usual version guesses how fast a company will grow and gets a value. This one starts from the market value and finds the growth that explains it.

Free cash flow (cash from operations minus capital spending) grows at one rate for ten years, then at a slower rate for good. Each year's cash is discounted by the return investors want. The app searches for the growth rate that makes the total equal the market value. The starting assumptions are a 9% return and 3% growth after year ten.

The code is in `site/valuation.js`. The tests check it against the textbook formula for steady growth.

## How the score works
Five ratios count: revenue growth, profit margin, return on equity, current ratio, and liabilities to equity. A strong ratio earns 2 points, an okay one 1 and a weak one 0. The points are scaled to a score out of 10. P/E is shown but doesn't count, because it describes the price of the stock and not the business. The cut-offs are in `dashboard/rating.py`.

## Where the numbers come from
| Numbers | Source |
|:--|:--|
| Company figures | Annual reports on [SEC EDGAR](https://www.sec.gov/search-filings), which are public |
| Market values at each fiscal year-end | [stockanalysis.com](https://stockanalysis.com) |
| Canadian dollar rate at year-end | [Bank of Canada](https://www.bankofcanada.ca/rates/exchange/) |

The company figures were compared with the SEC's database on December 22, 2026. The tests also check that every balance sheet balances. Market values have only one source. Six companies don't report total liabilities, so for them it is total assets minus equity.

A result shows n/a when the math doesn't make sense. McDonald's has negative equity, so it has no return on equity.

## The grocery project
Loblaw, Metro and Empire don't file with the SEC, so their figures are typed into an Excel workbook with the page number of each one. The conclusion is written in the same workbook. `build_site.py` reads it, works out growth, margins and P/E, and builds the Grocers page.

To publish it, upload the workbook to the `data` folder. Its name has to start with `Grocery-company-comparison`. If there is more than one, the fullest is used.

The page is a draft until all 58 figures, 18 page numbers and 5 written answers are in, and nothing looks like a typing mistake. Until then the menu doesn't link to it, but `#grocers` opens it and shows what's left.

## How the code is organized
| File | What it does |
|:--|:--|
| `data/companies.csv` | Six fiscal years for each company |
| `dashboard/data.py` | Loads the numbers and downloads new ones from the SEC |
| `dashboard/ratios.py` | Calculates the ratios and free cash flow |
| `dashboard/rating.py` | Turns ratios into ratings and a score |
| `dashboard/grocers.py` | Reads the grocery workbook, works out the results and catches likely typos |
| `dashboard/peers.py` | Finds the typical company in a sector |
| `dashboard/summary.py` | Picks the two sentences about each year, using simple rules |
| `dashboard/display.py` | Names, number formats and calculations |
| `build_site.py` | Saves everything the page needs in `site/data.json` and `site/grocers.json` |
| `site/valuation.js` | The valuation model |
| `site/app.js` | The screens, in plain JavaScript with no framework |
| `tests/` | Checks the math, the data and the valuation. They run on GitHub after every change, and the live site only updates if they pass |

## Run it
```bash
pip install -r requirements.txt
python build_site.py                        # saves the data for the page
python -m http.server --directory site      # then open http://localhost:8000
python -m pytest                            # runs the tests
```

## Update the numbers
```bash
export SEC_USER_AGENT="Your Name your.email@example.com"   # the SEC asks who is calling
python -m dashboard.data
python build_site.py
```
This adds new fiscal years to `data/companies.csv`. It also lists the companies that still need a market value, because the SEC doesn't have those.

## Limits
- The score's cut-offs are the same for every company. A railway or a grocery store can score low and still be run well.
- The valuation can't say whether a price is right. Small changes in the assumptions move the answer a lot, and one unusual year of cash flow can distort it.
- Companies end their fiscal years on different dates, so "latest year" doesn't cover the same months for everyone.
- "Typical peer" means the middle value among the few companies here, not the whole sector.

Project by Sebastian Cabrera. For learning, not financial advice. Company names belong to their owners, who aren't connected with this project.

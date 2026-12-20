# AI Financial Analytics Dashboard

Python tool that rates 19 US and Canadian companies on six financial ratios, using numbers from their official yearly reports to the SEC. Rebuild of my [Stock Ratio Analyzer](https://sebastian-stock-analyzer.netlify.app).

![Profit margin: Apple, Microsoft, Alphabet](docs/big_tech_margin.png)

## Results (latest fiscal year, sorted by profit margin)
| Company                                     |   FY | Growth   | Margin   | ROE   |   Current ratio | Debt/equity   |   P/E |
|:--------------------------------------------|-----:|:---------|:---------|:------|----------------:|:--------------|------:|
| NVIDIA (NVDA)                               | 2026 | 65%      | 56%      | 76%   |             3.9 | 0.3           |    38 |
| Microsoft (MSFT)                            | 2026 | 18%      | 40%      | 30%   |             1.2 | 0.7           |    21 |
| Alphabet (Google) (GOOGL)                   | 2025 | 15%      | 33%      | 32%   |             2   | 0.4           |    29 |
| McDonald's (MCD)                            | 2025 | 4%       | 32%      | n/a   |             1   | n/a           |    25 |
| Meta Platforms (META)                       | 2025 | 22%      | 30%      | 28%   |             2.6 | 0.7           |    28 |
| Johnson & Johnson (JNJ)                     | 2025 | 6%       | 28%      | 33%   |             1   | 1.4           |    19 |
| Canadian Pacific Kansas City (CP)           | 2025 | 4%       | 28%      | 9%    |             0.5 | 0.9           |    16 |
| Apple (AAPL)                                | 2026 | 15%      | 28%      | 118%  |             1   | 2.6           |    38 |
| Coca-Cola (KO)                              | 2025 | 2%       | 27%      | 41%   |             1.5 | 2.2           |    23 |
| Netflix (NFLX)                              | 2025 | 16%      | 24%      | 41%   |             1.2 | 1.1           |    36 |
| lululemon (LULU)                            | 2025 | 5%       | 14%      | 32%   |             2.3 | 0.7           |    13 |
| Waste Connections (WCN)                     | 2025 | 6%       | 11%      | 13%   |             0.6 | 1.6           |    42 |
| Amazon (AMZN)                               | 2025 | 12%      | 11%      | 19%   |             1.1 | 1.0           |    32 |
| Shopify (SHOP)                              | 2025 | 30%      | 11%      | 9%    |             6   | 0.1           |   170 |
| Restaurant Brands Intl. (Tim Hortons) (QSR) | 2025 | 12%      | 8%       | 21%   |             1   | 5.6           |    29 |
| Nike (NKE)                                  | 2026 | 0%       | 7%       | 21%   |             2   | 1.6           |    22 |
| Tesla (TSLA)                                | 2025 | -3%      | 4%       | 5%    |             2.2 | 0.7           |   394 |
| Walmart (WMT)                               | 2026 | 5%       | 3%       | 22%   |             0.8 | 1.8           |    43 |
| Costco (COST)                               | 2026 | 10%      | 3%       | 26%   |             1.1 | 1.5           |    45 |

**What stands out**
- **NVIDIA** keeps 56 cents of every sales dollar as profit and grew sales 65% in a year.
- **Costco and Walmart** keep only about 3 cents per dollar: low margins, huge volume.
- **Tesla** trades at 394 times its yearly profit: investors are paying for the future, not today's results.
- **McDonald's** shows n/a for return on equity because its equity is negative (it has paid out more to shareholders than it kept).

## How it works
1. **Data** (`dashboard/data.py`): six years of numbers per company from SEC EDGAR yearly reports. `python -m dashboard.data` downloads fresh ones. Stock market value comes from stockanalysis.com at each year end.
2. **Ratios** (`dashboard/ratios.py`): sales growth, profit margin, return on equity, current ratio, debt-to-equity and P/E. Each returns n/a when the math doesn't make sense, for example return on equity when equity is negative.
3. **Charts** (`dashboard/charts.py`): one ratio over time, or several companies on one chart.
4. **Tests** (`tests/`): 12 automatic tests check the calculations and the data, including edge cases like dividing by zero.

## Run it
```bash
pip install -r requirements.txt
python -m pytest           # 12 tests
python main.py AAPL        # one company: ratios table + charts in output/
python compare_all.py      # all companies: docs/results.md + charts
```

## Be ready to explain
- **Why n/a for return on equity when equity is negative?** Dividing profit by a negative number gives a meaningless result. McDonald's is the example.
- **Why is Apple's return on equity over 100%?** Apple buys back so much of its own stock that its equity is small, so profit divided by equity looks huge. High doesn't always mean better.
- **Why does a 3% margin not mean Costco is a bad business?** It sells enormous volume at low prices; return on equity (26%) shows it still uses owners' money well.
- **What I'd add next:** a web page version (Streamlit), currency conversion for Canadian Pacific, and an AI-written summary of each company.

## Limits
Learning project, not investment advice. Debt excludes leases.

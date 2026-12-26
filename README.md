# Largest Banks ETL Pipeline

A Python ETL pipeline that processes data on the world's largest banks.

1. **Extract:** scrapes bank names and market capitalization (USD billion) from an archived Wikipedia page.
2. **Transform:** converts the values to GBP, EUR and INR using `exchange_rate.csv`.
3. **Load:** saves the result to a CSV file and a SQLite database, then runs SQL queries.

Progress is written to `code_log.txt`.

## Run

```bash
pip install pandas requests beautifulsoup4 lxml
python project.py
```

## Tools

Python, pandas, Requests, BeautifulSoup, SQLite

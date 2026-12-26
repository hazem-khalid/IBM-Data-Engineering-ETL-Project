"""ETL pipeline: scrape the largest banks by market cap, convert currencies,
and load the result into CSV and SQLite."""

import sqlite3
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

URL = ("https://web.archive.org/web/20230908091635/"
       "https://en.wikipedia.org/wiki/List_of_largest_banks")
EXCHANGE_RATE_CSV = "exchange_rate.csv"  # columns: Currency, Rate
OUTPUT_CSV = "Largest_banks_data.csv"
DB_NAME = "Banks.db"
TABLE_NAME = "Largest_banks"
LOG_FILE = "code_log.txt"
COLUMNS = ["Name", "MC_USD_Billion"]


def log_progress(message):
    """Append a timestamped message to the log file."""
    time_stamp = datetime.now().strftime("%Y-%b-%d-%H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{time_stamp} : {message}\n")


def extract(url):
    """Scrape bank names and market caps from the first table on the page."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "lxml")

    table = soup.find("tbody")
    if table is None:
        raise ValueError("No table found on the page")

    records = []
    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) < 3:
            continue
        name = cells[1].text.strip()
        market_cap = cells[2].text.strip()
        if market_cap not in ("", "—"):
            records.append((name, market_cap))

    if not records:
        raise ValueError("The table has no usable rows")
    return pd.DataFrame(records, columns=COLUMNS)


def transform(df, csv_path):
    """Add market cap columns in GBP, EUR and INR."""
    rates = pd.read_csv(csv_path).set_index("Currency")["Rate"]
    df = df.copy()
    df["MC_USD_Billion"] = (
        df["MC_USD_Billion"].str.replace(",", "", regex=False).astype(float)
    )
    for currency in ("GBP", "EUR", "INR"):
        df[f"MC_{currency}_Billion"] = (
            df["MC_USD_Billion"] * float(rates[currency])
        ).round(2)
    return df


def load_to_csv(df, output_path):
    df.to_csv(output_path, index=False)


def load_to_db(df, connection, table_name):
    df.to_sql(table_name, connection, if_exists="replace", index=False)


def run_query(query, connection):
    print(f"Query: {query}")
    print(pd.read_sql(query, connection))


def main():
    log_progress("Preliminaries complete. Initiating ETL process")
    df = extract(URL)

    log_progress("Data extraction complete. Initiating transformation")
    df = transform(df, EXCHANGE_RATE_CSV)

    log_progress("Data transformation complete. Initiating loading")
    load_to_csv(df, OUTPUT_CSV)
    log_progress("Data saved to CSV file")

    connection = sqlite3.connect(DB_NAME)
    log_progress("SQL connection initiated")
    try:
        load_to_db(df, connection, TABLE_NAME)
        log_progress("Data loaded to database. Executing queries")
        run_query(f"SELECT * FROM {TABLE_NAME}", connection)
        run_query(f"SELECT AVG(MC_GBP_Billion) FROM {TABLE_NAME}", connection)
        run_query(f"SELECT Name FROM {TABLE_NAME} LIMIT 5", connection)
    finally:
        connection.close()
    log_progress("Process complete. Connection closed")


if __name__ == "__main__":
    main()
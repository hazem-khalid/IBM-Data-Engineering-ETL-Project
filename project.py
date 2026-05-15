import pandas as pd
import numpy as np
import requests
import sqlite3
from bs4 import BeautifulSoup as bs
from datetime import datetime


def log_progress(message):
    date_stamp_format = "%Y-%h-%d-%H:%M:%S"
    now = datetime.now()
    time_stamp = now.strftime(date_stamp_format)
    with open("./code_log.txt", "a") as f:
        f.write(time_stamp + " : " + message + "\n")


def extract(url, table_attribs):
    response = requests.get(url)
    soup = bs(response.text, "lxml")
    table = soup.find_all("tbody")[0]
    rows = table.find_all("tr")
    df = pd.DataFrame(columns=table_attribs)
    for row in rows:
        cells = row.find_all("td")
        if len(cells) >= 3:
            name = cells[1].text.strip()
            mc_val = cells[2].text.strip()
            if mc_val != "" and mc_val != "—":
                new_row = pd.DataFrame(
                    {table_attribs[0]: name, table_attribs[1]: mc_val}, index=[0])
                df = pd.concat([df, new_row], ignore_index=True)

    return df


def transform(df, csv_path):
    df["MC_USD_Billion"] = df["MC_USD_Billion"].astype(float)

    exchange_rate_df = pd.read_csv(csv_path)
    exchange_rate = exchange_rate_df.set_index('Currency').to_dict()['Rate']

    gbp_rate = float(exchange_rate['GBP'])
    eur_rate = float(exchange_rate['EUR'])
    inr_rate = float(exchange_rate['INR'])

    df['MC_GBP_Billion'] = [np.round(x * gbp_rate, 2)
                            for x in df['MC_USD_Billion']]
    df['MC_EUR_Billion'] = [np.round(x * eur_rate, 2)
                            for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [np.round(x * inr_rate, 2)
                            for x in df['MC_USD_Billion']]

    return df


def load_to_csv(df, output_path):
    df.to_csv(output_path, index=False)


def load_to_db(df, sql_connection, table_name):
    df.to_sql(table_name, sql_connection, if_exists="replace", index=False)


def run_query(query_statement, sql_connection):
    print(f"Query: {query_statement}")
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_output)


url = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
csv_path = "exchange_rate.csv"
table_attribs = ["Name", "MC_USD_Billion"]

log_progress("Preliminaries complete. Initiating ETL process")
df = extract(url, table_attribs)

log_progress("Data extraction complete. Initiating Transformation process")
transform(df, csv_path)
df['MC_EUR_Billion'][4]
log_progress("Data transformation complete. Initiating Loading process")
load_to_csv(df, "./Largest_banks_data.csv")
log_progress("Data saved to CSV file")
sql_connection = sqlite3.connect("Banks.db")
log_progress("SQL Connection initiated")

load_to_db(df, sql_connection, "Largest_banks")
log_progress("Data loaded to Database. Executing queries")

run_query('SELECT * FROM Largest_banks', sql_connection)
run_query('SELECT AVG(MC_GBP_Billion) FROM Largest_banks', sql_connection)
run_query('SELECT Name from Largest_banks LIMIT 5', sql_connection)

sql_connection.close()
log_progress('Process Complete. Connection closed')

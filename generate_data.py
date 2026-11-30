"""Генератор тестового файлу data/sales.csv.

Створює дані про продажі за 2024-2025 роки. Для демонстрації очищення
у файл навмисно додано "брудні" записи: дублікати, пропуски, некоректні
дати, від'ємні суми та регіони з зайвими пробілами.
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)  # фіксоване зерно: результат відтворюється

REGIONS = ["Київ", "Львів", "Одеса", "Харків"]
PRODUCTS = {"Ноутбук": 32000, "Смартфон": 18000, "Планшет": 12000, "Навушники": 2500}
REGION_FACTOR = {"Київ": 1.3, "Львів": 1.0, "Одеса": 0.9, "Харків": 0.8}

N_ROWS = 700
dates = pd.to_datetime(rng.integers(
    pd.Timestamp("2024-01-01").value // 86_400_000_000_000,
    pd.Timestamp("2025-12-31").value // 86_400_000_000_000,
    N_ROWS), unit="D")

rows = []
for date in dates:
    region = rng.choice(REGIONS)
    product = rng.choice(list(PRODUCTS))
    quantity = int(rng.integers(1, 11))
    # сезонність: пік у листопаді-грудні, спад улітку
    season = 1.0 + 0.4 * (date.month in (11, 12)) - 0.15 * (date.month in (6, 7, 8))
    unit_price = round(PRODUCTS[product] * float(rng.uniform(0.9, 1.1)), 2)
    sales = round(quantity * unit_price * REGION_FACTOR[region] * season, 2)
    rows.append([date.strftime("%Y-%m-%d"), region, product, quantity, unit_price, sales])

df = pd.DataFrame(rows, columns=["date", "region", "product", "quantity", "unit_price", "sales"])

# Некоректні записи для перевірки очищення
df.loc[5:9, "sales"] = np.nan                 # пропуски у сумі
df.loc[15, "date"] = "не дата"                # некоректна дата
df.loc[16, "date"] = "31/02/2024"             # неіснуюча дата
df.loc[25:26, "sales"] = -100                 # від'ємні суми
df.loc[40:44, "region"] = df.loc[40:44, "region"].str.lower() + " "  # регістр і пробіли
df = pd.concat([df, df.iloc[50:55]], ignore_index=True)               # дублікати

Path("data").mkdir(exist_ok=True)
df.to_csv("data/sales.csv", index=False, encoding="utf-8")
print(f"Створено data/sales.csv: {len(df)} рядків")

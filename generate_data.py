"""Generate a synthetic pharmacy sales CSV for practice and demonstration."""
import argparse
import numpy as np
import pandas as pd

def generate(rows=20000, output="data/sample_pharma_sales.csv", seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime(rng.integers(
        pd.Timestamp("2014-01-01").value // 10**9,
        pd.Timestamp("2020-01-01").value // 10**9, rows
    ), unit="s").normalize()
    categories = ["A", "B", "C", "D", "G", "J", "M", "R"]
    drugs = [f"DRUG-{i:03d}" for i in range(1, 58)]
    mapping = {drug: categories[i % len(categories)] for i, drug in enumerate(drugs)}
    chosen, atc = [], []
    for _ in range(rows):
        drug = rng.choice(drugs)
        chosen.append(drug)
        atc.append(mapping[drug])
    units = rng.integers(1, 80, rows)
    price = rng.uniform(4, 95, rows).round(2)
    data = pd.DataFrame({
        "transaction_id": [f"TXN-{i:07d}" for i in range(1, rows + 1)],
        "date": dates, "drug_id": chosen,
        "drug_name": [f"Medicine {int(x.split('-')[1]):02d}" for x in chosen],
        "atc_category": atc, "units_sold": units,
        "unit_price": price, "sales_amount": (units * price).round(2),
        "region": rng.choice(["North", "South", "East", "West"], rows),
        "pharmacy_id": [f"PH-{x:04d}" for x in rng.integers(1, 251, rows)]
    }).sort_values("date")
    import os
    os.makedirs("data", exist_ok=True)
    data.to_csv(output, index=False)
    print(f"Created {len(data):,} synthetic records at {output}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=20000)
    parser.add_argument("--output", default="data/sample_pharma_sales.csv")
    args = parser.parse_args()
    generate(args.rows, args.output)

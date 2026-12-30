
from pathlib import Path
import pandas as pd

source_folder = Path("data/source")
bronze_folder = Path("data/bronze")

bronze_folder.mkdir(parents=True, exist_ok=True)

for csv_file in source_folder.glob("*.csv"):
    data = pd.read_csv(csv_file)

    parquet_file = bronze_folder / f"{csv_file.stem}.parquet"
    data.to_parquet(parquet_file, index=False)

    print(f"Created: {parquet_file} | Rows: {len(data)}")

print("\nBronze layer creation completed!")

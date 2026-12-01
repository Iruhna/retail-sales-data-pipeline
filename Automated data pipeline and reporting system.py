
import os
import sys
import shutil
import logging
from pathlib import Path
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(r"C:\side quest")

INCOMING_DIR = BASE_DIR / "data" / "incoming"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
FAILED_DIR = BASE_DIR / "data" / "failed"

LOG_FILE = BASE_DIR / "pipeline.log"

TABLE_NAME = "raw_sales"

# Read database password from Windows environment variable.
DB_PASSWORD = "YOUR_ACTUAL_POSTGRES_PASSWORD"

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username="postgres",
    password=DB_PASSWORD,
    host="localhost",
    port=5432,
    database="retail_db"
)


# ============================================================
# 2. LOGGING
# ============================================================

logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)

logger = logging.getLogger(__name__)


# ============================================================
# 3. DATABASE CONNECTION
# ============================================================

engine = create_engine(DB_URL)


# ============================================================
# 4. DATA EXTRACTION
# ============================================================

def extract_data(file_path):

    logger.info("Extracting file: %s", file_path.name)

    df = pd.read_csv(file_path)

    logger.info("Rows extracted: %s", len(df))

    return df


# ============================================================
# 5. DATA TRANSFORMATION
# ============================================================

def transform_data(df):

    original_count = len(df)

    # Standardise column names
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
    )

    # Ensure required column exists
    required_columns = {
        "transaction_id",
        "order_id",
        "order_date",
        "quantity",
        "sales_amount",
        "customer_age"
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    # Remove records without essential identifiers or dates
    df = df.dropna(
        subset=["transaction_id", "order_id", "order_date"]
    ).copy()

    # Standardise transaction IDs
    df["transaction_id"] = (
        df["transaction_id"].astype(str).str.strip()
    )

    # Remove empty transaction IDs
    df = df[df["transaction_id"] != ""]

    # Convert date column
    df["order_date"] = pd.to_datetime(
        df["order_date"],
        errors="coerce"
    )

    df = df.dropna(subset=["order_date"])

    # Remove exact duplicate rows
    df = df.drop_duplicates()

    # Keep only one record per transaction ID
    df = df.drop_duplicates(
        subset=["transaction_id"],
        keep="first"
    )

    # Data validation
    df["quantity"] = pd.to_numeric(
        df["quantity"], errors="coerce"
    )

    df["sales_amount"] = pd.to_numeric(
        df["sales_amount"], errors="coerce"
    )

    df["customer_age"] = pd.to_numeric(
        df["customer_age"], errors="coerce"
    )

    df = df[
        (df["quantity"] > 0) &
        (df["sales_amount"] >= 0) &
        (
            df["customer_age"].isna() |
            df["customer_age"].between(0, 120)
        )
    ].copy()

    removed_count = original_count - len(df)

    logger.info("Rows before cleaning: %s", original_count)
    logger.info("Rows after cleaning: %s", len(df))
    logger.info("Rows removed: %s", removed_count)

    return df


# ============================================================
# 6. DATA LOADING
# ============================================================

def load_data(df):

    if df.empty:
        logger.info("No valid records to load.")
        return 0

    # Retrieve existing transaction IDs
    existing_ids = pd.read_sql(
        text(
            f"SELECT transaction_id FROM {TABLE_NAME}"
        ),
        engine
    )

    existing_ids = set(
        existing_ids["transaction_id"].astype(str)
    )

    # Only load new transactions
    df["transaction_id"] = df["transaction_id"].astype(str)

    new_records = df[
        ~df["transaction_id"].isin(existing_ids)
    ].copy()

    skipped_count = len(df) - len(new_records)

    logger.info("Existing transactions skipped: %s", skipped_count)

    if new_records.empty:
        logger.info("No new transactions to insert.")
        return 0

    # Append new records
    new_records.to_sql(
        name=TABLE_NAME,
        con=engine,
        if_exists="append",
        index=False,
        chunksize=1000,
        method="multi"
    )

    logger.info("New records inserted: %s", len(new_records))

    return len(new_records)


# ============================================================
# 7. DATABASE VERIFICATION
# ============================================================

def verify_database():

    with engine.connect() as connection:

        total_records = connection.execute(
            text(f"SELECT COUNT(*) FROM {TABLE_NAME}")
        ).scalar()

        unique_records = connection.execute(
            text(
                f"SELECT COUNT(DISTINCT transaction_id) "
                f"FROM {TABLE_NAME}"
            )
        ).scalar()

    logger.info("Database total records: %s", total_records)
    logger.info("Database unique transactions: %s", unique_records)

    return total_records, unique_records


# ============================================================
# 8. FILE PROCESSING
# ============================================================

def process_file(file_path):

    logger.info("=" * 60)
    logger.info("Processing file: %s", file_path.name)

    try:

        df = extract_data(file_path)

        cleaned_df = transform_data(df)

        inserted_count = load_data(cleaned_df)

        total, unique = verify_database()

        # Move file only after successful processing
        destination = PROCESSED_DIR / file_path.name

        if destination.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            destination = PROCESSED_DIR / (
                f"{file_path.stem}_{timestamp}{file_path.suffix}"
            )

        shutil.move(str(file_path), str(destination))

        logger.info(
            "SUCCESS: %s | Inserted: %s | DB total: %s",
            file_path.name,
            inserted_count,
            total
        )

        return True

    except Exception:

        logger.exception("FAILED processing: %s", file_path.name)

        destination = FAILED_DIR / file_path.name

        if destination.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            destination = FAILED_DIR / (
                f"{file_path.stem}_{timestamp}{file_path.suffix}"
            )

        try:
            if file_path.exists():
                shutil.move(str(file_path), str(destination))
        except Exception:
            logger.exception("Could not move failed file.")

        return False


# ============================================================
# 9. MAIN PIPELINE
# ============================================================

def main():

    logger.info("=" * 60)
    logger.info("RETAIL SALES PIPELINE STARTED")

    for folder in [INCOMING_DIR, PROCESSED_DIR, FAILED_DIR]:
        folder.mkdir(parents=True, exist_ok=True)

    csv_files = sorted(INCOMING_DIR.glob("*.csv"))

    if not csv_files:
        logger.info("No incoming CSV files found.")
        return

    logger.info("CSV files detected: %s", len(csv_files))

    successful_files = 0
    failed_files = 0

    for file_path in csv_files:

        if process_file(file_path):
            successful_files += 1
        else:
            failed_files += 1

    logger.info("Successful files: %s", successful_files)
    logger.info("Failed files: %s", failed_files)

    logger.info("RETAIL SALES PIPELINE FINISHED")

    if failed_files > 0:
        raise RuntimeError(
            f"{failed_files} file(s) failed processing."
        )


# ============================================================
# 10. EXECUTION
# ============================================================

if __name__ == "__main__":

    try:
        main()
        logger.info("Pipeline execution completed successfully.")

    except Exception:
        logger.exception("Pipeline execution failed.")
        print("Pipeline failed. Check pipeline.log for details.")
        sys.exit(1)

    finally:
        engine.dispose()

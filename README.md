# Automated Retail Sales Data Pipeline and Reporting System

An automated ETL (Extract, Transform, Load) pipeline that processes retail sales data, performs data cleaning and validation, and loads new records into PostgreSQL for business intelligence and reporting using Power BI.

## Project Overview

This project aims to automate the processing of retail sales data and reduce the need for manual data preparation.

The pipeline identifies incoming CSV files, cleans and validates the records, removes duplicates, and loads only new transactions into a PostgreSQL database.

The processed data can then be used in Power BI to analyse sales performance, profitability, customer behaviour and product trends.

## Objectives

- Automate retail sales data ingestion from CSV files.
- Perform data cleaning and quality validation.
- Identify and remove duplicate transactions.
- Implement incremental data loading into PostgreSQL.
- Maintain processed and failed file records.
- Support automated execution through Windows Task Scheduler.
- Provide a reliable data source for Power BI reporting.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | ETL pipeline development |
| Pandas | Data cleaning and transformation |
| PostgreSQL | Relational database storage |
| SQLAlchemy | Database connectivity |
| psycopg2 | PostgreSQL database driver |
| Power BI | Data visualisation and reporting |
| Windows Task Scheduler | Automated pipeline execution |
| GitHub | Version control and project management |

## System Architecture

```text
Incoming CSV Files
        |
        v
   Python ETL Pipeline
        |
        v
   Data Extraction
        |
        v
   Data Transformation
   - Standardise column names
   - Handle missing values
   - Convert data types
   - Remove duplicate records
   - Validate sales data
        |
        v
   Incremental Data Loading
        |
        v
     PostgreSQL
        |
        v
     Power BI
        |
        v
  Retail Sales Dashboard
```

## ETL Pipeline Workflow

### 1. Extract

- Automatically detects CSV files in the incoming directory.
- Reads incoming retail transaction records using Pandas.
- Supports processing multiple CSV files in one execution.

### 2. Transform

The pipeline performs several data quality operations:

- Standardises column names.
- Converts order dates into datetime format.
- Removes records with missing transaction IDs, order IDs or order dates.
- Removes exact duplicate records.
- Removes repeated transaction IDs.
- Validates quantity and sales amount.
- Checks customer age values against an acceptable range.

### 3. Load

- Connects to PostgreSQL using SQLAlchemy.
- Retrieves existing transaction IDs.
- Identifies transactions that have not yet been loaded.
- Inserts new records into the `raw_sales` table.
- Skips transactions that already exist in the database.

### 4. File Management

Files are organised according to their processing results:

| Directory | Purpose |
|---|---|
| `data/incoming/` | Incoming CSV files awaiting processing |
| `data/processed/` | Successfully processed CSV files |
| `data/failed/` | Files that encountered processing errors |

### 5. Logging and Monitoring

The pipeline maintains an execution log (`pipeline.log`) containing information such as:

- Pipeline execution timestamps.
- Number of records extracted.
- Number of records remaining after cleaning.
- Number of existing transactions skipped.
- Number of new records inserted.
- Processing errors and failures.

## Data Quality Results

Initial validation of the retail sales dataset produced the following results:

| Data Quality Check | Result |
|---|---:|
| Original CSV records | 18,045 |
| Repeated transaction IDs | 45 |
| Exact duplicate records | 45 |
| Conflicting transaction IDs | 0 |
| Missing transaction IDs | 0 |
| Unique transaction IDs | 18,000 |
| PostgreSQL records | 18,000 |

The initial dataset contained 18,045 rows, representing 18,000 unique transactions. The 45 repeated records were exact duplicates.

After loading, PostgreSQL was verified to contain 18,000 unique transactions without duplicate or missing transaction IDs.

## Project Structure

```text
retail-sales-data-pipeline/
│
├── data/
│   ├── incoming/
│   ├── processed/
│   └── failed/
│
├── Automated data pipeline and reporting system.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Setup and Installation

### Prerequisites

- Python 3
- PostgreSQL
- Power BI Desktop
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Iruhna/retail-sales-data-pipeline.git
```

Navigate into the project directory:

```bash
cd retail-sales-data-pipeline
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure PostgreSQL

Create a PostgreSQL database named:

```sql
CREATE DATABASE retail_db;
```

Configure the database connection in the Python script.

Set the database password using the `RETAIL_DB_PASSWORD` environment variable. Do not commit database credentials to GitHub.

### 4. Prepare the data directories

Create the following folders:

```text
data/incoming/
data/processed/
data/failed/
```

Place incoming CSV files in the `data/incoming/` directory.

### 5. Run the pipeline

```bash
python "Automated data pipeline and reporting system.py"
```

The pipeline will process available CSV files and update the PostgreSQL database.

## Automated Execution

Windows Task Scheduler can be configured to execute the Python pipeline automatically.

The intended schedule for this project is:

- Frequency: Daily
- Execution time: 12:00 AM Singapore Time
- Input: Incoming CSV files
- Output: PostgreSQL `raw_sales` table

## Power BI Reporting

Power BI connects to PostgreSQL to support retail sales analysis and reporting.

Potential analytical areas include:

- Total sales and revenue performance.
- Profitability and profit margins.
- Product and category performance.
- Customer segmentation.
- Sales channel performance.
- Regional sales trends.
- Payment method analysis.

For automatic cloud-based report refresh, Power BI Service can be configured with an on-premises data gateway when the database is hosted locally.

## Future Improvements

- Implement database-level unique constraints and conflict-safe inserts.
- Introduce automated pipeline testing.
- Add data quality monitoring and validation reports.
- Implement file-level ingestion tracking.
- Integrate Apache Airflow for advanced workflow orchestration.
- Explore cloud database and data warehouse deployment.
- Enhance Power BI dashboards with additional business performance metrics.

## Author

Jordan Cheow

Data Analytics | Python | SQL | PostgreSQL | Power BI

---

*This project was developed as a practical demonstration of data engineering, ETL automation, database management and business intelligence reporting.*

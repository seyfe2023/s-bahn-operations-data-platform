# S-Bahn Operations Data Platform

A Python-based data engineering project that processes public VBB GTFS timetable data to build a structured S-Bahn Berlin dataset.

The project demonstrates batch data processing, data validation, Amazon S3 storage, PostgreSQL loading, pipeline monitoring, and automated testing.

## Project Overview

Public transport timetable data is distributed across multiple GTFS files. This project extracts S-Bahn Berlin services from the VBB dataset, prepares structured route and timetable data, validates the results, stores versioned output snapshots in Amazon S3, and loads the datasets into PostgreSQL.

The project simulates a small operational data platform using real public transport data.

## Architecture

```mermaid
flowchart TD
    A["VBB GTFS Static Dataset"] --> B["Local GTFS Files"]
    B --> C["Python and Pandas"]
    C --> D["S-Bahn Filtering"]
    D --> E["Data Transformation"]
    E --> F["Data Validation"]
    F --> G["Curated CSV Datasets"]
    G --> H["Amazon S3 Run Snapshots"]
    G --> I["PostgreSQL Database"]

    J["Pipeline Logging and Metrics"] -.-> C
    J -.-> D
    J -.-> E
    J -.-> H
    J -.-> I

    K["Pytest"] --> L["GitHub Actions CI"]
```

The original VBB GTFS source files are also preserved in the S3 `raw/` prefix. That initial raw-data upload was performed separately using the AWS CLI; the Python pipeline uploads the processed and curated output datasets.

## Technology Stack

| **Area** | **Technologies** |
| :--- | :--- |
| **Programming** | Python 3.11 |
| **Data Processing** | Pandas |
| **Cloud Storage** | Amazon S3 |
| **Database** | PostgreSQL 16 |
| **Database Driver** | Psycopg |
| **AWS Integration** | Boto3, AWS CLI |
| **Logging and Monitoring** | Python Logging, Pipeline Metrics |
| **Testing** | Pytest |
| **Continuous Integration** | GitHub Actions |
| **Version Control** | Git, GitHub |

## Pipeline Workflow

The pipeline executes the following stages:

1. **Build curated trips:** Read GTFS agency, routes, and trips files and select S-Bahn Berlin services.
2. **Validate trips:** Check the curated trip dataset before continuing.
3. **Extract timetable data:** Filter stop-time records in chunks and retain the required stops and parent stations.
4. **Validate timetable data:** Check the processed timetable datasets.
5. **Upload to S3:** Store generated datasets in a unique run-specific snapshot.
6. **Load PostgreSQL:** Load routes, trips, stops, and stop times into relational tables.
7. **Record metrics:** Log pipeline status, run ID, record counts, stage durations, and total execution time.

Each pipeline run creates a unique snapshot path:

```text
snapshots/YYYY-MM-DD/<run_id>/
├── curated/
│   └── s_bahn_trips.csv
└── processed/
    ├── s_bahn_stops.csv
    └── s_bahn_stop_times.csv
```

The timetable extraction processes stop-time records in chunks to avoid loading the entire large source file into memory.

## Database Model

PostgreSQL contains four related tables:

- `routes`: S-Bahn route information.
- `trips`: Scheduled trips associated with routes.
- `stops`: Stops, stations, and platform relationships.
- `stop_times`: Arrival and departure information for each trip stop.

Foreign keys maintain relationships between routes, trips, stops, and stop times.

GTFS timetable values are stored as strings because GTFS service times can extend beyond 24:00.

## Data Source and Attribution

The project uses the VBB GTFS Static timetable dataset.

- **Publisher:** VBB Verkehrsverbund Berlin-Brandenburg GmbH
- **Coverage:** Berlin and Brandenburg
- **Format:** GTFS text files
- **Licence:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Required attribution:** VBB Verkehrsverbund Berlin-Brandenburg GmbH

See [docs/data_sources.md](docs/data_sources.md) for source information, download details, and attribution.

Official source: [VBB open datasets](https://unternehmen.vbb.de/digitale-services/datensaetze/).

## Repository Structure

```text
s-bahn-operations-data-platform/
├── docs/
│   └── data_sources.md
├── README.md
├── requirements.txt
├── src/
│   ├── database/
│   │   ├── connection.py
│   │   ├── create_tables.py
│   │   ├── __init__.py
│   │   ├── load_curated_data.py
│   │   ├── load_timetable_data.py
│   │   ├── schema_backup.sql
│   │   └── schema.sql
│   ├── ingestion/
│   │   ├── __init__.py
│   │   └── upload_s3.py
│   ├── transformations/
│   │   ├── __init__.py
│   │   ├── build_curated.py
│   │   ├── build_curated_timetable.py
│   │   └── filter_sbahn.py
│   ├── validation/
│   │   ├── __init__.py
│   │   ├── gtfs_checks.py
│   │   └── timetable_checks.py
│   ├── __init__.py
│   ├── logging_config.py
│   ├── metrics.py
│   └── run_pipeline.py
└── tests/
      ├── __init__.py
      ├── test_database_integration.py
      ├── test_gtfs_checks.py
      ├── test_load_curated_data.py
      ├── test_pipeline.py
      └── test_upload_s3.py
```

Local datasets, generated output files, logs, and environment files are excluded from Git.

## Getting Started

### Prerequisites

- Python 3.11
- PostgreSQL
- An AWS account and an S3 bucket
- AWS CLI configured with credentials that can access the bucket

### 1. Clone the repository

```bash
git clone https://github.com/seyfe2023/s-bahn-operations-data-platform.git
cd s-bahn-operations-data-platform
```

### 2. Create and activate a Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sbahn_ops_test
DB_USER=your_postgres_user
DB_PASSWORD=your_postgres_password

S3_BUCKET_NAME=your_s3_bucket_name
AWS_REGION=eu-north-1
GTFS_DIR=/path/to/your/gtfs
```

Use your own PostgreSQL credentials, S3 bucket name, and AWS region. Do not commit `.env` or AWS credentials to GitHub.

Boto3 uses the standard AWS credential provider chain. Configure AWS CLI authentication before running the pipeline.

### 5. Prepare the GTFS source files

Download and extract the VBB GTFS Static dataset.

The project expects:

- `agency.txt`, `routes.txt`, and `trips.txt` in the project's `data/raw/` directory.
- `stops.txt` and `stop_times.txt` in the directory configured by `GTFS_DIR` in `src/transformations/build_curated_timetable.py`.

The current implementation sets `GTFS_DIR` to:

```text
/home/seyfe/Downloads/gtfs
```

Update `GTFS_DIR` in that module if your GTFS files are stored elsewhere. Place the required `agency.txt`, `routes.txt`, and `trips.txt` files in `data/raw/`.

### 6. Prepare PostgreSQL

Create the PostgreSQL database and user, then configure the connection details in `.env`.

Create the database tables using the project schema:

```bash
python -c "from src.database.create_tables import create_tables; create_tables()"
```

This command uses the database specified by `DB_NAME` in `.env`. Ensure that this database exists before running the command.

### 7. Configure Amazon S3

Create an S3 bucket and configure its name and region in `.env`.

The pipeline uploads generated datasets under run-specific snapshot paths. The bucket must be accessible to the AWS identity used by Boto3.

### 8. Run the pipeline

From the project root:

```bash
python -m src.run_pipeline
```

The pipeline currently uses `sbahn_ops_test` as its default PostgreSQL target.

### 9. Run tests

```bash
pytest -v
```

The integration tests require a running PostgreSQL instance and a test database configured for the test environment.

## Continuous Integration

GitHub Actions runs the test suite on pushes and pull requests to the `main` branch.

The workflow starts a PostgreSQL service container, installs the Python dependencies, and runs the tests.

The CI workflow tests the application; it does not deploy to AWS or upload data to S3.

## Monitoring and Reliability

The pipeline includes:

- Unique run IDs for tracking individual executions.
- Stage-level execution duration measurements.
- Total pipeline execution time.
- Record counts for routes, trips, stops, and stop times.
- Success and failure status logging.
- Exception logging for failed pipeline stages.
- Rotating application log files.

## Current Scope and Future Improvements

The current implementation focuses on batch processing of static timetable data.

Potential future extensions include:

- Real-time GTFS-Realtime ingestion.
- REST API access to curated timetable data.
- Infrastructure as Code.
- Additional operational monitoring and alerting.

## Author

  
Seyfemichael Beraki Araya


Junior Data & AI Engineer


GitHub: https://github.com/seyfe2023


LinkedIn: https://linkedin.com/in/seyfemichael-araya-a82290288/

mkdir -p docs

cat > docs/data_sources.md <<'EOF'
# Data Sources

## VBB GTFS Static Timetable Data

| Field | Details |
|---|---|
| Publisher | VBB Verkehrsverbund Berlin-Brandenburg GmbH |
| Dataset | VBB timetable data (GTFS Static) |
| Coverage | Berlin and Brandenburg public transport |
| Format | GTFS text files (`.txt`) |
| Download date | 2026-12-23 |
| S3 upload date | 2026-12-28 |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0) |

### Official sources

- VBB open datasets: https://unternehmen.vbb.de/digitale-services/datensaetze/
- Berlin Open Data: https://daten.berlin.de/datensaetze/vbb-fahrplandaten-via-gtfs
- Licence: https://creativecommons.org/licenses/by/4.0/

### Required attribution

VBB Verkehrsverbund Berlin-Brandenburg GmbH

The dataset is provided under the Creative Commons Attribution 4.0
International (CC BY 4.0) licence.

### Dataset usage in this project

The original VBB GTFS files are preserved in the S3 raw data layer.

This project filters the source data for S-Bahn Berlin
(`agency_id = 1`) and processes the relevant routes, trips,
stops and stop times.

The original source files are not modified during ingestion.

### S3 raw data location

`s3://s-bahn-ops-data-seyfe-20261224/raw/schedules/vbb_gtfs/2026-12-28/`
EOF
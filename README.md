# NYC Congestion Pricing Audit Pipeline 2025

A comprehensive Big Data pipeline for analyzing NYC's Manhattan Congestion Relief Zone Toll implementation using taxi trip records.

## 🎯 Project Overview

This project implements a full-scale audit of NYC's congestion pricing program (implemented Jan 5, 2025) using Big Data analytics on NYC TLC Trip Record Data. The pipeline analyzes 50+ million taxi trips to uncover insights into traffic flow, driver economics, revenue generation, and potential fraud.

## 📊 Key Features

- **Big Data Processing**: Uses Dask for distributed processing (no pandas for full dataset)
- **Automated Data Ingestion**: Scrapes and downloads NYC TLC parquet files
- **Ghost Trip Detection**: Identifies fraudulent trips using physics-based filters
- **Geospatial Analysis**: Maps congestion zone boundaries and border effects
- **Weather Integration**: Calculates rain elasticity of taxi demand
- **Interactive Dashboard**: Streamlit-based visualization platform
- **Automated Reporting**: Generates PDF audit reports with policy recommendations

## 🏗️ Architecture

```
nyc_congestion_audit/
├── pipeline.py                 # Main orchestrator
├── requirements.txt            # Dependencies
├── README.md                   # This file
├── src/
│   ├── config.py              # Configuration and constants
│   ├── data_ingestion.py      # Automated data downloading
│   ├── data_processing.py     # Big Data ETL with Dask
│   ├── congestion_analysis.py # Congestion zone analytics
│   ├── weather_analysis.py    # Rain elasticity calculations
│   ├── visualizations.py      # Chart and map generation
│   ├── report_generator.py    # PDF report creation
│   ├── dashboard.py           # Streamlit dashboard
│   └── content_generator.py   # Medium/LinkedIn content
├── data/
│   ├── raw/                   # Downloaded parquet files
│   ├── processed/             # Clean trip data
│   └── ghost_trips/           # Audit logs
├── outputs/                    # Analysis results (CSV)
├── visualizations/             # Charts and maps
└── reports/                    # PDF reports and content
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- 16GB+ RAM recommended (for Big Data processing)
- 50GB+ disk space (for raw data)

### Installation

```bash
# Clone or navigate to the project directory
cd nyc_congestion_audit

# Install dependencies
pip install -r requirements.txt
```

### Running the Pipeline

```bash
# Run the complete pipeline
python pipeline.py
```

This will execute all four phases:
1. **Phase 1**: Data Engineering (download, clean, detect ghost trips)
2. **Phase 2**: Congestion Zone Impact (geospatial analysis, leakage audit)
3. **Phase 3**: Visual Audit (heatmaps, charts, maps)
4. **Phase 4**: Rain Tax (weather integration, elasticity model)

### Launching the Dashboard

```bash
# After pipeline completes
streamlit run src/dashboard.py
```

The dashboard will open at `http://localhost:8501`

## 📈 Deliverables

### 1. Pipeline (`pipeline.py`)
- Modular ETL + Analysis pipeline
- Reproducible and scalable
- Comprehensive logging

### 2. Audit Report (`reports/audit_report.pdf`)
- Executive Summary
- Total 2025 surcharge revenue
- Rain elasticity score
- Top 5 suspicious vendors
- Policy recommendations

### 3. Interactive Dashboard
- **Tab 1**: Border Effect Map (Folium)
- **Tab 2**: Velocity Heatmaps (Before vs After)
- **Tab 3**: Tip % vs Surcharge
- **Tab 4**: Rain Elasticity Scatter Plots

### 4. Public Content
- Medium blog post (`reports/medium_blog_post.md`)
- LinkedIn post (`reports/linkedin_post.txt`)

## 🔍 Key Analyses

### Ghost Trip Detection

Three categories of suspicious trips:

1. **Impossible Physics**: Average speed > 65 MPH
2. **The Teleporter**: Trip < 1 minute AND fare > $20
3. **Stationary Ride**: Trip distance = 0 AND fare > 0

### Leakage Audit

- Identifies trips entering congestion zone without surcharge
- Calculates compliance rates by pickup location
- Highlights top 3 locations with missing surcharges

### Border Effect

- Maps % change in drop-offs at zones bordering 60th Street
- Compares Q1 2024 vs Q1 2025

### Rain Elasticity

- Fetches daily precipitation from Open-Meteo API
- Calculates correlation and regression
- Identifies wettest month and impact on demand

### Crowding Out Analysis

- Dual-axis chart: Surcharge (bar) vs Tip % (line)
- Analyzes monthly trends

## 🛠️ Tech Stack

### Big Data & Processing
- **Dask**: Distributed DataFrame processing
- **PyArrow**: Parquet file handling
- **Pandas**: Post-aggregation analysis

### Web Scraping
- **Requests**: HTTP client
- **BeautifulSoup**: HTML parsing

### Geospatial
- **GeoPandas**: Spatial data structures
- **Folium**: Interactive maps
- **PyDeck**: 3D visualizations

### Visualization
- **Matplotlib**: Static plots
- **Seaborn**: Statistical visualizations
- **Plotly**: Interactive charts

### Dashboard
- **Streamlit**: Web application framework
- **Streamlit-Folium**: Map integration

### Weather
- **Open-Meteo API**: Historical weather data
- **SciPy**: Statistical analysis

### Reporting
- **FPDF2**: PDF generation
- **Pillow**: Image processing

## 📋 Configuration

Edit `src/config.py` to customize:

- **Data sources**: TLC URLs, years, months
- **Congestion zone**: Location IDs, boundary definitions
- **Ghost trip thresholds**: Speed limits, fare thresholds
- **Visualization settings**: DPI, color palettes
- **Imputation weights**: If December 2025 data is missing

## 🔬 Methodology

### Data Sources

1. **NYC TLC Trip Record Data**
   - Yellow and Green taxi parquet files
   - 2024-2025 (with 2023 Dec for imputation)
   - https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

2. **Weather Data**
   - Open-Meteo Historical Weather API
   - Central Park, NY station
   - Daily precipitation and hours

3. **Taxi Zone Lookup**
   - NYC TLC Taxi Zone definitions
   - LocationID to zone mapping

### Processing Pipeline

1. **Ingestion**: Automated download of parquet files
2. **Standardization**: Unified schema across taxi types
3. **Cleaning**: Ghost trip detection and filtering
4. **Aggregation**: Dask-based groupby operations
5. **Visualization**: Pandas conversion after aggregation
6. **Reporting**: PDF generation with findings

### Missing Data Handling

If December 2025 data is unavailable:
- **Imputation**: Weighted average
  - 30% December 2023
  - 70% December 2024
- Dates adjusted to 2025

## 📊 Sample Outputs

### Revenue Statistics
```
Total Surcharge Revenue: $XX,XXX,XXX
Trips with Surcharge: X,XXX,XXX
Average Surcharge: $X.XX
```

### Rain Elasticity
```
Elasticity Score: X.XXXX
Correlation: X.XXXX
Rain Impact: +/-X.XX%
```

### Ghost Trips
```
Total Ghost Trips: XX,XXX
- Impossible Physics: XX,XXX
- Teleporter: XX,XXX
- Stationary Ride: XX,XXX
```

## 🎨 Visualizations

All visualizations are saved to `visualizations/`:

- `border_effect_map.html` - Interactive Folium map
- `velocity_heatmap_2024.png` - Q1 2024 speed heatmap
- `velocity_heatmap_2025.png` - Q1 2025 speed heatmap
- `tip_vs_surcharge.html` - Interactive Plotly chart
- `rain_elasticity_monthX.html` - Scatter plot with trend line
- `ghost_trips_summary.png` - Bar charts of fraud
- `q1_comparison.png` - Volume comparison chart

## 🚨 Important Notes

### Big Data Constraints

- **Cannot use pandas** for full dataset (50M+ rows)
- **Must use Dask** for all aggregations
- **Convert to pandas** only after aggregation
- **Sample data** for memory-intensive visualizations

### Reproducibility

- All code is modular (no monolithic notebooks)
- Logging to `pipeline.log`
- Deterministic random seeds where applicable
- Version-controlled configuration

### Data Privacy

- Uses publicly available aggregate data
- No personally identifiable information (PII)
- Complies with NYC TLC data usage terms

## 🤝 Contributing

This is a demonstration project. To extend:

1. Add more taxi types (FHV, HVFHV)
2. Integrate real-time data streams
3. Implement ML models for fraud detection
4. Add more geospatial visualizations
5. Expand to other cities

## 📝 License

This project uses publicly available data from NYC TLC and Open-Meteo. Please cite appropriately if using this methodology.

## 📧 Contact

For questions or collaboration:
- Medium: [Link to blog post]
- LinkedIn: [Link to profile]
- GitHub: [Link to repository]

## 🙏 Acknowledgments

- NYC Taxi & Limousine Commission for open data
- Open-Meteo for weather API
- Dask community for Big Data tools

---

**Built with ❤️ and Big Data**

*Last updated: February 2026*

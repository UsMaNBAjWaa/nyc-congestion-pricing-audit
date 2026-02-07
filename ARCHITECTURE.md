# NYC Congestion Pricing Audit Pipeline - Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    NYC CONGESTION PRICING AUDIT PIPELINE                    │
│                              pipeline.py                                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PHASE 1: DATA ENGINEERING                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────┐      ┌──────────────────┐      ┌─────────────────┐  │
│  │ data_ingestion.py│─────▶│data_processing.py│─────▶│  Ghost Trips    │  │
│  │                  │      │                  │      │   Detection     │  │
│  │ • Web Scraping   │      │ • Dask ETL       │      │                 │  │
│  │ • Download       │      │ • Standardize    │      │ • Physics       │  │
│  │ • Parquet Files  │      │ • Clean          │      │ • Teleporter    │  │
│  └──────────────────┘      └──────────────────┘      │ • Stationary    │  │
│                                                       └─────────────────┘  │
│                                                                             │
│  Input: NYC TLC URLs                Output: Clean Data + Ghost Logs        │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    PHASE 2: CONGESTION ZONE IMPACT                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │              congestion_analysis.py                                  │  │
│  │                                                                      │  │
│  │  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │  │
│  │  │  Geospatial    │  │    Leakage     │  │  Yellow vs     │       │  │
│  │  │   Mapping      │  │     Audit      │  │  Green Decline │       │  │
│  │  │                │  │                │  │                │       │  │
│  │  │ • Zone IDs     │  │ • Compliance   │  │ • Q1 2024 vs   │       │  │
│  │  │ • Boundaries   │  │ • Top 3 Leaks  │  │ • Q1 2025      │       │  │
│  │  │ • Border Zones │  │ • Revenue Loss │  │ • Volume Δ     │       │  │
│  │  └────────────────┘  └────────────────┘  └────────────────┘       │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  Output: Compliance CSVs, Revenue Stats, Q1 Comparison                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PHASE 3: VISUAL AUDIT                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                    visualizations.py                                 │  │
│  │                                                                      │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐   │  │
│  │  │   Border   │  │  Velocity  │  │    Tip     │  │    Q1      │   │  │
│  │  │   Effect   │  │  Heatmaps  │  │    vs      │  │ Comparison │   │  │
│  │  │    Map     │  │            │  │ Surcharge  │  │            │   │  │
│  │  │            │  │ • 2024 Q1  │  │            │  │ • Bar Chart│   │  │
│  │  │ • Folium   │  │ • 2025 Q1  │  │ • Dual Axis│  │ • % Change │   │  │
│  │  │ • 60th St  │  │ • Hour x   │  │ • Monthly  │  │            │   │  │
│  │  │ • Markers  │  │   Day      │  │            │  │            │   │  │
│  │  └────────────┘  └────────────┘  └────────────┘  └────────────┘   │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  Output: HTML Maps, PNG Charts, Interactive Plotly Visualizations           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PHASE 4: THE RAIN TAX                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                   weather_analysis.py                                │  │
│  │                                                                      │  │
│  │  ┌────────────────┐      ┌────────────────┐      ┌───────────────┐ │  │
│  │  │  Weather Data  │─────▶│  Merge with    │─────▶│  Elasticity   │ │  │
│  │  │   Fetching     │      │  Trip Counts   │      │  Calculation  │ │  │
│  │  │                │      │                │      │               │ │  │
│  │  │ • Open-Meteo   │      │ • Daily Join   │      │ • Correlation │ │  │
│  │  │ • Precipitation│      │ • Rain Category│      │ • Regression  │ │  │
│  │  │ • Central Park │      │ • Wettest Month│      │ • Impact %    │ │  │
│  │  └────────────────┘      └────────────────┘      └───────────────┘ │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  Output: Weather CSVs, Elasticity Metrics, Scatter Plots                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          DELIVERABLES GENERATION                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐   │
│  │ report_generator.py│  │    dashboard.py    │  │content_generator.py│   │
│  │                    │  │                    │  │                    │   │
│  │ • PDF Report       │  │ • Streamlit App    │  │ • Medium Blog      │   │
│  │ • Executive Summary│  │ • 4 Tabs           │  │ • LinkedIn Post    │   │
│  │ • Visualizations   │  │ • Interactive      │  │ • Key Metrics      │   │
│  │ • Recommendations  │  │ • Real-time        │  │ • Findings         │   │
│  └────────────────────┘  └────────────────────┘  └────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FINAL OUTPUTS                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  📁 data/                  📁 outputs/              📁 visualizations/      │
│    ├── raw/                  ├── compliance.csv      ├── maps.html         │
│    ├── processed/            ├── revenue.csv         ├── heatmaps.png      │
│    └── ghost_trips/          └── elasticity.csv      └── charts.png        │
│                                                                             │
│  📁 reports/                                                                │
│    ├── audit_report.pdf                                                    │
│    ├── executive_summary.csv                                               │
│    ├── medium_blog_post.md                                                 │
│    └── linkedin_post.txt                                                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘


═══════════════════════════════════════════════════════════════════════════════
                            DATA FLOW DIAGRAM
═══════════════════════════════════════════════════════════════════════════════

NYC TLC Website
      │
      │ (Web Scraping)
      ▼
Raw Parquet Files (50GB)
      │
      │ (Dask ETL)
      ▼
Standardized Schema
      │
      ├──────────────┐
      │              │
      ▼              ▼
Clean Trips    Ghost Trips
      │              │
      │              └──────▶ Audit Logs
      │
      ├──────────────┬──────────────┬──────────────┐
      │              │              │              │
      ▼              ▼              ▼              ▼
Congestion     Weather      Geospatial    Statistical
Analysis       Analysis     Analysis      Analysis
      │              │              │              │
      └──────────────┴──────────────┴──────────────┘
                     │
                     ▼
              Aggregated Metrics
                     │
                     ├──────────────┬──────────────┐
                     │              │              │
                     ▼              ▼              ▼
              Visualizations    Reports      Dashboard
                     │              │              │
                     └──────────────┴──────────────┘
                                    │
                                    ▼
                          Public Dissemination


═══════════════════════════════════════════════════════════════════════════════
                         TECHNOLOGY STACK LAYERS
═══════════════════════════════════════════════════════════════════════════════

┌─────────────────────────────────────────────────────────────────────────────┐
│ PRESENTATION LAYER                                                          │
│ • Streamlit Dashboard                                                       │
│ • PDF Reports (FPDF2)                                                       │
│ • Medium/LinkedIn Content                                                   │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│ VISUALIZATION LAYER                                                         │
│ • Matplotlib • Seaborn • Plotly                                             │
│ • Folium • PyDeck                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│ ANALYSIS LAYER                                                              │
│ • Pandas (post-aggregation)                                                 │
│ • NumPy • SciPy                                                             │
│ • GeoPandas                                                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│ BIG DATA PROCESSING LAYER                                                   │
│ • Dask (distributed computing)                                              │
│ • PyArrow (parquet I/O)                                                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│ DATA INGESTION LAYER                                                        │
│ • Requests (HTTP)                                                           │
│ • BeautifulSoup (scraping)                                                  │
│ • Open-Meteo API                                                            │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│ STORAGE LAYER                                                               │
│ • Parquet Files (columnar)                                                  │
│ • CSV Files (results)                                                       │
│ • HTML/PNG (visualizations)                                                 │
└─────────────────────────────────────────────────────────────────────────────┘


═══════════════════════════════════════════════════════════════════════════════
                           EXECUTION TIMELINE
═══════════════════════════════════════════════════════════════════════════════

[0:00] ──▶ Pipeline Start
         │
[0:05] ──▶ Data Ingestion Begins
         │   └─ Download 2024 Yellow Taxi Data
         │   └─ Download 2024 Green Taxi Data
         │   └─ Download 2025 Yellow Taxi Data
         │   └─ Download 2025 Green Taxi Data
         │   └─ Download 2023 Dec (imputation)
         │
[1:00] ──▶ Data Processing Begins
         │   └─ Schema Standardization
         │   └─ Ghost Trip Detection
         │   └─ Clean Data Export
         │
[1:20] ──▶ Congestion Analysis Begins
         │   └─ Zone Identification
         │   └─ Compliance Calculation
         │   └─ Leakage Audit
         │   └─ Q1 Comparison
         │
[1:40] ──▶ Visual Audit Begins
         │   └─ Heatmap Generation
         │   └─ Map Creation
         │   └─ Chart Building
         │
[1:50] ──▶ Weather Analysis Begins
         │   └─ API Fetch
         │   └─ Data Merge
         │   └─ Elasticity Calculation
         │
[2:00] ──▶ Deliverables Generation
         │   └─ PDF Report
         │   └─ Dashboard Prep
         │   └─ Content Creation
         │
[2:10] ──▶ Pipeline Complete ✓


═══════════════════════════════════════════════════════════════════════════════
                              MODULE DEPENDENCIES
═══════════════════════════════════════════════════════════════════════════════

config.py
    │
    ├──▶ data_ingestion.py
    │       │
    │       └──▶ data_processing.py
    │               │
    │               ├──▶ congestion_analysis.py
    │               │       │
    │               │       └──▶ visualizations.py
    │               │               │
    │               │               └──▶ report_generator.py
    │               │
    │               └──▶ weather_analysis.py
    │                       │
    │                       └──▶ visualizations.py
    │
    └──▶ dashboard.py
    └──▶ content_generator.py

pipeline.py (orchestrates all)


═══════════════════════════════════════════════════════════════════════════════
```

**Legend:**
- `─▶` : Data flow
- `┌─┐` : Module/Component
- `│` : Dependency
- `✓` : Completion checkpoint

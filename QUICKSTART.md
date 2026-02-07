# NYC Congestion Pricing Audit - Quick Start Guide

## 🚀 Getting Started in 5 Minutes

### Step 1: Install Dependencies (2 minutes)

```bash
cd nyc_congestion_audit
pip install -r requirements.txt
```

### Step 2: Verify Setup (30 seconds)

```bash
python setup.py
```

This will check:
- Python version (3.9+)
- All dependencies installed
- Disk space (50GB+ recommended)
- RAM (16GB+ recommended)
- Create necessary directories

### Step 3: Run the Pipeline (varies by data size)

```bash
python pipeline.py
```

**Note**: First run will download ~50GB of data. Subsequent runs use cached data.

**Expected runtime**:
- Data download: 30-60 minutes (first time only)
- Processing: 20-40 minutes
- Analysis: 10-20 minutes
- Visualization: 5-10 minutes
- **Total**: ~1-2 hours (first run), ~30-60 minutes (subsequent runs)

### Step 4: View Results

#### Option A: Interactive Dashboard
```bash
streamlit run src/dashboard.py
```
Opens at `http://localhost:8501`

#### Option B: PDF Report
```
reports/audit_report.pdf
```

#### Option C: Data Files
```
outputs/                        # CSV analysis results
visualizations/                 # Charts and maps
reports/                        # PDF and content
```

---

## 📋 What the Pipeline Does

### Phase 1: Data Engineering (30-60 min first run)
1. Downloads Yellow & Green taxi data for 2024-2025
2. Standardizes schemas across taxi types
3. Detects and filters ghost trips
4. Saves clean data to `data/processed/`

### Phase 2: Congestion Zone Analysis (10-20 min)
1. Identifies trips in/out of congestion zone
2. Calculates surcharge compliance rates
3. Finds top leakage locations
4. Compares Q1 2024 vs Q1 2025 volumes
5. Analyzes border effect at 60th Street

### Phase 3: Visual Audit (5-10 min)
1. Creates velocity heatmaps (before/after)
2. Generates border effect map
3. Builds tip vs surcharge chart
4. Produces Q1 comparison visualizations

### Phase 4: Rain Tax (5-10 min)
1. Fetches weather data from Open-Meteo
2. Merges with daily trip counts
3. Calculates rain elasticity of demand
4. Creates scatter plots and trend analysis

### Deliverables Generation (2-5 min)
1. PDF audit report with executive summary
2. Summary CSV with key metrics
3. Medium blog post (Markdown)
4. LinkedIn post (Text)

---

## 🎯 Quick Commands

### Run Individual Modules

```bash
# Just download data
python src/data_ingestion.py

# Just process data
python src/data_processing.py

# Just congestion analysis
python src/congestion_analysis.py

# Just weather analysis
python src/weather_analysis.py

# Just generate content
python src/content_generator.py
```

### Launch Dashboard Only

```bash
streamlit run src/dashboard.py
```

### Generate Content Only

```bash
python src/content_generator.py
```

---

## 📊 Expected Outputs

### Files Created

```
data/
├── raw/
│   ├── yellow_tripdata_2024-01.parquet
│   ├── yellow_tripdata_2024-02.parquet
│   ├── ... (24 files for 2024)
│   ├── green_tripdata_2024-01.parquet
│   └── ... (24 files for 2024)
├── processed/
│   ├── clean_trips_2024.parquet
│   └── clean_trips_2025.parquet
└── ghost_trips/
    ├── ghost_trips_2024.parquet
    ├── ghost_trips_2025.parquet
    ├── ghost_trips_summary_2024.csv
    └── ghost_trips_summary_2025.csv

outputs/
├── surcharge_compliance.csv
├── top_leakage_locations.csv
├── q1_volume_comparison.csv
├── border_effect.csv
├── surcharge_revenue_stats.csv
├── weather_data_2025.csv
├── weather_trips_merged_2025.csv
├── rain_elasticity_2025.csv
└── wettest_month_2025_monthX.csv

visualizations/
├── border_effect_map.html
├── velocity_heatmap_2024.png
├── velocity_heatmap_2025.png
├── tip_vs_surcharge.html
├── tip_vs_surcharge.png
├── rain_elasticity_monthX.html
├── rain_elasticity_monthX.png
├── ghost_trips_summary.png
└── q1_comparison.png

reports/
├── audit_report.pdf
├── executive_summary.csv
├── medium_blog_post.md
└── linkedin_post.txt
```

---

## 🔧 Troubleshooting

### Issue: "Module not found"
**Solution**: Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: "Out of memory"
**Solution**: Reduce sample size in config.py
```python
# In src/config.py, add:
SAMPLE_FRACTION = 0.5  # Use 50% of data
```

### Issue: "Download failed"
**Solution**: Check internet connection, retry
```bash
python src/data_ingestion.py
```

### Issue: "Missing December 2025 data"
**Solution**: Pipeline will auto-impute using 2023-2024 data

### Issue: "Streamlit won't start"
**Solution**: Check port availability
```bash
streamlit run src/dashboard.py --server.port 8502
```

---

## 💡 Tips for Success

### 1. **Start Small**
Test with one month first by editing `config.py`:
```python
MONTHS = [1]  # Just January
```

### 2. **Monitor Progress**
Watch the log file:
```bash
tail -f pipeline.log
```

### 3. **Save Intermediate Results**
The pipeline saves checkpoints. If it fails, you can resume.

### 4. **Use Cached Data**
Once downloaded, data is reused. Delete `data/raw/` to re-download.

### 5. **Customize Analysis**
Edit `src/config.py` to change:
- Congestion zone boundaries
- Ghost trip thresholds
- Visualization settings

---

## 📈 Next Steps After Pipeline Completes

### 1. Review the Report
```
reports/audit_report.pdf
```

### 2. Explore the Dashboard
```bash
streamlit run src/dashboard.py
```

### 3. Publish Content
- Edit `reports/medium_blog_post.md`
- Edit `reports/linkedin_post.txt`
- Add visualizations from `visualizations/`
- Publish!

### 4. Share Your Findings
- GitHub repository
- Medium blog
- LinkedIn post
- Twitter thread

---

## 🎓 Learning Resources

### Understanding the Code
1. Start with `pipeline.py` - main orchestrator
2. Read `src/config.py` - all constants
3. Explore `src/data_processing.py` - Big Data logic
4. Check `src/visualizations.py` - chart creation

### Big Data Concepts
- **Dask**: Parallel computing library
- **Parquet**: Columnar storage format
- **Lazy evaluation**: Computations deferred until needed
- **Partitioning**: Data split across multiple files

### Geospatial Analysis
- **LocationID**: NYC TLC zone identifiers
- **Congestion Zone**: Manhattan below 60th Street
- **Border Effect**: Changes at zone boundaries

---

## 🤝 Need Help?

### Common Questions

**Q: How long does it take?**
A: 1-2 hours first run, 30-60 min subsequent runs

**Q: How much data is downloaded?**
A: ~50GB for 2024-2025 Yellow & Green taxis

**Q: Can I use a subset of data?**
A: Yes! Edit `MONTHS` in `config.py`

**Q: What if I don't have 16GB RAM?**
A: Reduce sample sizes in pipeline.py

**Q: Can I run this on cloud?**
A: Yes! Works on AWS, GCP, Azure

---

## ✅ Success Checklist

- [ ] Dependencies installed
- [ ] Setup verification passed
- [ ] Pipeline completed without errors
- [ ] Dashboard launches successfully
- [ ] PDF report generated
- [ ] Visualizations created
- [ ] Content files generated
- [ ] Ready to publish!

---

**You're all set! Run `python pipeline.py` to begin. 🚀**

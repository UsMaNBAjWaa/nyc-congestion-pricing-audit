"""
Configuration module for NYC Congestion Pricing Audit Pipeline
Contains all constants, URLs, and configuration parameters
"""

import os
from pathlib import Path

# Project Paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
GHOST_TRIPS_DIR = DATA_DIR / "ghost_trips"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
REPORTS_DIR = PROJECT_ROOT / "reports"
VIZ_DIR = PROJECT_ROOT / "visualizations"

# Create directories if they don't exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, GHOST_TRIPS_DIR, 
                  OUTPUTS_DIR, REPORTS_DIR, VIZ_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# NYC TLC Data URLs
TLC_BASE_URL = "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
TLC_DATA_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"

# Data Configuration
TAXI_TYPES = ["yellow", "green"]
YEAR = 2025
MONTHS = list(range(1, 13))  # Jan to Dec

# Standardized Schema
SCHEMA_MAPPING = {
    'yellow': {
        'tpep_pickup_datetime': 'pickup_time',
        'tpep_dropoff_datetime': 'dropoff_time',
        'PULocationID': 'pickup_loc',
        'DOLocationID': 'dropoff_loc',
        'trip_distance': 'trip_distance',
        'fare_amount': 'fare',
        'total_amount': 'total_amount',
        'congestion_surcharge': 'congestion_surcharge',
        'VendorID': 'vendor_id',
        'tip_amount': 'tip_amount',
        'passenger_count': 'passenger_count'
    },
    'green': {
        'lpep_pickup_datetime': 'pickup_time',
        'lpep_dropoff_datetime': 'dropoff_time',
        'PULocationID': 'pickup_loc',
        'DOLocationID': 'dropoff_loc',
        'trip_distance': 'trip_distance',
        'fare_amount': 'fare',
        'total_amount': 'total_amount',
        'congestion_surcharge': 'congestion_surcharge',
        'VendorID': 'vendor_id',
        'tip_amount': 'tip_amount',
        'passenger_count': 'passenger_count'
    }
}

# Final Unified Schema
UNIFIED_SCHEMA = [
    'pickup_time', 'dropoff_time', 'pickup_loc', 'dropoff_loc',
    'trip_distance', 'fare', 'total_amount', 'congestion_surcharge',
    'vendor_id', 'tip_amount', 'passenger_count', 'taxi_type'
]

# Congestion Zone Configuration
CONGESTION_START_DATE = "2025-01-05"
MANHATTAN_BOROUGH_ID = 1
CONGESTION_ZONE_SOUTH_BOUND = 60  # 60th Street

# Manhattan Congestion Zone LocationIDs (below 60th St)
# Based on NYC TLC Taxi Zone Lookup Table
CONGESTION_ZONE_LOCATION_IDS = [
    4, 12, 13, 24, 41, 42, 43, 45, 48, 50, 68, 74, 75, 79, 87, 88, 90,
    100, 103, 104, 105, 107, 113, 114, 116, 120, 125, 127, 128, 137,
    140, 141, 142, 143, 144, 148, 151, 152, 153, 158, 161, 162, 163,
    164, 166, 170, 186, 194, 202, 209, 211, 224, 229, 230, 231, 232,
    233, 234, 236, 237, 238, 239, 243, 244, 246, 249, 261, 262, 263
]

# Border Zone LocationIDs (around 60th St)
BORDER_ZONE_LOCATION_IDS = [
    140, 141, 142, 143, 144, 148, 151, 152, 153, 158, 161, 162, 163, 164, 166, 170
]

# Ghost Trip Detection Thresholds
GHOST_TRIP_THRESHOLDS = {
    'max_speed_mph': 65,  # Impossible Physics
    'teleporter_min_fare': 20,  # The Teleporter
    'teleporter_max_duration_minutes': 1,
    'stationary_min_fare': 0  # Stationary Ride (distance = 0, fare > 0)
}

# Weather Data Configuration
WEATHER_STATION = "USW00094728"  # Central Park, NY
WEATHER_API_URL = "https://archive-api.open-meteo.com/v1/archive"

# Analysis Parameters
Q1_MONTHS = [1, 2, 3]
COMPARISON_YEARS = [2024, 2025]

# Imputation Weights (if Dec 2025 is missing)
IMPUTATION_WEIGHTS = {
    2023: 0.30,
    2024: 0.70
}

# Visualization Settings
PLOT_STYLE = 'seaborn-v0_8-darkgrid'
FIGURE_DPI = 300
COLOR_PALETTE = 'viridis'

# Dashboard Configuration
DASHBOARD_TITLE = "NYC Congestion Pricing Audit Dashboard 2025"
DASHBOARD_PORT = 8501

# Report Configuration
REPORT_TITLE = "NYC Congestion Pricing Audit Report 2025"
REPORT_AUTHOR = "Data Science Team"
EXECUTIVE_SUMMARY_SECTIONS = [
    "Total 2025 Surcharge Revenue",
    "Rain Elasticity Score",
    "Top 5 Suspicious Vendors (Ghost Trips)",
    "Policy Recommendations"
]

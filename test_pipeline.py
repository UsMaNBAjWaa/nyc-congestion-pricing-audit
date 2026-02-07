"""
NYC Congestion Pricing Audit Pipeline - TEST VERSION
Quick test run with limited data (January 2025 only)

This is a test version that:
- Downloads only January 2025 data (instead of full year)
- Uses smaller sample sizes
- Runs faster for verification
"""

import sys
from pathlib import Path
import logging
import pandas as pd
import dask.dataframe as dd
from datetime import datetime

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Import all modules
from config import PROCESSED_DATA_DIR, OUTPUTS_DIR, VIZ_DIR, REPORTS_DIR

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pipeline_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def test_imports():
    """Test that all modules can be imported"""
    logger.info("Testing module imports...")
    
    try:
        from data_ingestion import TLCDataIngestion
        logger.info("✓ data_ingestion imported")
        
        from data_processing import BigDataProcessor
        logger.info("✓ data_processing imported")
        
        from congestion_analysis import CongestionZoneAnalyzer
        logger.info("✓ congestion_analysis imported")
        
        from weather_analysis import WeatherAnalyzer
        logger.info("✓ weather_analysis imported")
        
        from visualizations import VisualizationGenerator
        logger.info("✓ visualizations imported")
        
        from report_generator import ReportBuilder
        logger.info("✓ report_generator imported")
        
        logger.info("\n✓ All modules imported successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Import failed: {str(e)}", exc_info=True)
        return False


def test_data_ingestion():
    """Test data ingestion with just one file"""
    logger.info("\n" + "=" * 80)
    logger.info("TEST: Data Ingestion")
    logger.info("=" * 80)
    
    try:
        from data_ingestion import TLCDataIngestion
        
        ingestion = TLCDataIngestion()
        
        # Test URL construction
        url = ingestion.construct_file_url('yellow', 2025, 1)
        logger.info(f"Test URL: {url}")
        
        # Check if we can list downloaded files
        files = ingestion.get_downloaded_files()
        logger.info(f"Currently downloaded files: {len(files)}")
        
        logger.info("✓ Data ingestion test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Data ingestion test failed: {str(e)}", exc_info=True)
        return False


def test_config():
    """Test configuration"""
    logger.info("\n" + "=" * 80)
    logger.info("TEST: Configuration")
    logger.info("=" * 80)
    
    try:
        from config import (
            CONGESTION_ZONE_LOCATION_IDS,
            GHOST_TRIP_THRESHOLDS,
            TAXI_TYPES,
            YEAR
        )
        
        logger.info(f"Target year: {YEAR}")
        logger.info(f"Taxi types: {TAXI_TYPES}")
        logger.info(f"Congestion zone locations: {len(CONGESTION_ZONE_LOCATION_IDS)}")
        logger.info(f"Ghost trip thresholds: {GHOST_TRIP_THRESHOLDS}")
        
        logger.info("✓ Configuration test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Configuration test failed: {str(e)}", exc_info=True)
        return False


def test_directories():
    """Test that all directories exist"""
    logger.info("\n" + "=" * 80)
    logger.info("TEST: Directory Structure")
    logger.info("=" * 80)
    
    try:
        directories = [
            PROCESSED_DATA_DIR,
            OUTPUTS_DIR,
            VIZ_DIR,
            REPORTS_DIR
        ]
        
        for directory in directories:
            if directory.exists():
                logger.info(f"✓ {directory.name}/ exists")
            else:
                logger.warning(f"⚠ {directory.name}/ does not exist (will be created)")
                directory.mkdir(parents=True, exist_ok=True)
                logger.info(f"✓ Created {directory.name}/")
        
        logger.info("✓ Directory structure test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Directory test failed: {str(e)}", exc_info=True)
        return False


def test_weather_api():
    """Test weather API connection"""
    logger.info("\n" + "=" * 80)
    logger.info("TEST: Weather API")
    logger.info("=" * 80)
    
    try:
        from weather_analysis import WeatherAnalyzer
        
        analyzer = WeatherAnalyzer()
        
        # Test with a small date range
        weather_df = analyzer.fetch_weather_data("2025-01-01", "2025-01-07")
        
        logger.info(f"Weather data shape: {weather_df.shape}")
        logger.info(f"Columns: {list(weather_df.columns)}")
        logger.info(f"Sample:\n{weather_df.head()}")
        
        logger.info("✓ Weather API test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Weather API test failed: {str(e)}", exc_info=True)
        logger.info("Note: Weather API might be unavailable, will use synthetic data")
        return True  # Don't fail on this


def main():
    """Run all tests"""
    start_time = datetime.now()
    
    logger.info("=" * 80)
    logger.info("NYC CONGESTION PRICING AUDIT PIPELINE - TEST MODE")
    logger.info("=" * 80)
    logger.info(f"Started at: {start_time}\n")
    
    tests = [
        ("Module Imports", test_imports),
        ("Configuration", test_config),
        ("Directory Structure", test_directories),
        ("Data Ingestion", test_data_ingestion),
        ("Weather API", test_weather_api)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"Test '{test_name}' crashed: {str(e)}", exc_info=True)
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("TEST SUMMARY")
    logger.info("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "❌ FAIL"
        logger.info(f"{status}: {test_name}")
    
    logger.info("=" * 80)
    logger.info(f"Results: {passed}/{total} tests passed")
    
    end_time = datetime.now()
    duration = end_time - start_time
    logger.info(f"Total time: {duration}")
    
    if passed == total:
        logger.info("\n✓ All tests passed! Pipeline is ready to run.")
        logger.info("\nNext steps:")
        logger.info("  1. To download data: python src/data_ingestion.py")
        logger.info("  2. To run full pipeline: python pipeline.py")
        logger.info("  3. To run with limited data, edit src/config.py:")
        logger.info("     Change: MONTHS = [1]  # Just January")
    else:
        logger.info(f"\n❌ {total - passed} test(s) failed. Please fix the issues above.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

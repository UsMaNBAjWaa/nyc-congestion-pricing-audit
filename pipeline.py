"""
NYC Congestion Pricing Audit Pipeline - Main Execution Script
Complete modular ETL + Analysis pipeline

This is the main orchestrator that runs all phases of the audit:
1. Data Ingestion
2. Big Data Processing
3. Congestion Zone Analysis
4. Weather Analysis
5. Visualization Generation
6. Report Generation

Author: Data Science Team
Date: 2025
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

import dask
# Configure Dask to avoid memory issues on local machine
# 'threads' usage with limited workers prevents overhead of many processes
dask.config.set(scheduler='threads') 


# Import all modules
from config import (
    PROCESSED_DATA_DIR, OUTPUTS_DIR, VIZ_DIR, REPORTS_DIR,
    YEAR, Q1_MONTHS
)
from data_ingestion import TLCDataIngestion
from data_processing import BigDataProcessor
from congestion_analysis import CongestionZoneAnalyzer
from weather_analysis import WeatherAnalyzer
from visualizations import VisualizationGenerator
from report_generator import ReportBuilder

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NYCCongestionAuditPipeline:
    """Main pipeline orchestrator"""
    
    def __init__(self):
        self.year = YEAR
        self.ingestion = TLCDataIngestion()
        self.processor = BigDataProcessor()
        self.congestion_analyzer = CongestionZoneAnalyzer()
        self.weather_analyzer = WeatherAnalyzer()
        self.viz_generator = VisualizationGenerator()
        self.report_builder = ReportBuilder()
        
        logger.info("=" * 80)
        logger.info("NYC CONGESTION PRICING AUDIT PIPELINE")
        logger.info("=" * 80)
    
    def phase1_data_engineering(self):
        """
        Phase 1: Big Data Engineering Layer
        - Automated data ingestion
        - Schema standardization
        - Ghost trip detection
        """
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 1: BIG DATA ENGINEERING LAYER")
        logger.info("=" * 80)
        
        # Step 1: Automated Data Ingestion
        logger.info("\n[1/3] Automated Data Ingestion...")
        downloaded_files = self.ingestion.download_comparison_years()
        logger.info(f"Downloaded {len(downloaded_files)} files")
        
        # Check for missing data
        missing = self.ingestion.check_missing_data()
        if missing:
            logger.warning(f"Missing {len(missing)} files - will proceed with available data")
        
        # Step 2: Process and Standardize Data
        logger.info("\n[2/3] Processing and Standardizing Data...")
        for year in [2024, 2025]:
            output_path = PROCESSED_DATA_DIR / f"clean_trips_{year}.parquet"
            if output_path.exists():
                logger.info(f"Clean data for {year} already exists. Skipping processing.")
            else:
                logger.info(f"Processing {year} data...")
                self.processor.process_and_save(year)
        
        # Step 3: Ghost Trip Detection
        logger.info("\n[3/3] Ghost Trip Detection Complete")
        logger.info("Ghost trips have been filtered and saved separately")
        
        logger.info("\n✓ Phase 1 Complete: Data Engineering Layer")
    
    def phase2_congestion_zone_impact(self):
        """
        Phase 2: Congestion Zone Impact Analysis
        - Geospatial mapping
        - Leakage audit
        - Yellow vs Green decline analysis
        """
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 2: CONGESTION ZONE IMPACT ANALYSIS")
        logger.info("=" * 80)
        
        # Run full congestion analysis
        logger.info("\n[1/1] Running Congestion Zone Analysis...")
        results = self.congestion_analyzer.run_full_analysis()
        
        if results:
            logger.info("\nCongestion Zone Analysis Results:")
            logger.info(f"- Compliance analysis: {len(results['compliance'])} locations analyzed")
            logger.info(f"- Top leakage locations: {len(results['top_leakage'])} identified")
            logger.info(f"- Q1 comparison: {len(results['q1_comparison'])} taxi types compared")
            logger.info(f"- Border effect: {len(results['border_effect'])} zones analyzed")
        
        logger.info("\n✓ Phase 2 Complete: Congestion Zone Impact")
        return results
    
    def phase3_visual_audit(self, congestion_results: dict):
        """
        Phase 3: Visual Audit
        - Border effect map
        - Velocity heatmaps
        - Crowding out analysis
        """
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 3: VISUAL AUDIT")
        logger.info("=" * 80)
        
        # Load processed data for visualizations
        logger.info("\n[1/4] Loading processed data...")
        ddf_2024 = dd.read_parquet(PROCESSED_DATA_DIR / "clean_trips_2024.parquet")
        ddf_2025 = dd.read_parquet(PROCESSED_DATA_DIR / "clean_trips_2025.parquet")
        
        # Filter for Q1
        logger.info("\n[2/4] Filtering Q1 data...")
        ddf_2024_q1 = ddf_2024[ddf_2024['pickup_time'].dt.month.isin(Q1_MONTHS)]
        ddf_2025_q1 = ddf_2025[ddf_2025['pickup_time'].dt.month.isin(Q1_MONTHS)]
        
        # Convert to pandas for visualization (after aggregation)
        logger.info("\n[3/4] Creating visualizations...")
        
        # Sample data for velocity heatmaps (to avoid memory issues)
        sample_2024 = ddf_2024_q1.sample(frac=0.1).compute()
        sample_2025 = ddf_2025_q1.sample(frac=0.1).compute()
        
        # Create velocity heatmaps
        self.viz_generator.create_velocity_heatmap(sample_2024, 2024, "Q1 (Before)")
        self.viz_generator.create_velocity_heatmap(sample_2025, 2025, "Q1 (After)")
        
        # Create border effect map
        if 'border_effect' in congestion_results:
            self.viz_generator.create_border_effect_map(congestion_results['border_effect'])
        
        # Create Q1 comparison chart
        if 'q1_comparison' in congestion_results:
            self.viz_generator.create_q1_comparison_chart(congestion_results['q1_comparison'])
        
        # Create tip vs surcharge chart (need to prepare monthly data)
        logger.info("\n[4/4] Creating tip vs surcharge analysis...")
        monthly_data = self._prepare_monthly_data(ddf_2025)
        if monthly_data is not None:
            self.viz_generator.create_tip_vs_surcharge_chart(monthly_data)
        
        logger.info("\n✓ Phase 3 Complete: Visual Audit")
    
    def phase4_rain_tax(self):
        """
        Phase 4: The Rain Tax
        - Weather data fetching
        - Elasticity model
        - Rain impact visualization
        """
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 4: THE RAIN TAX")
        logger.info("=" * 80)
        
        # Load 2025 data
        logger.info("\n[1/3] Loading 2025 trip data...")
        ddf_2025 = dd.read_parquet(PROCESSED_DATA_DIR / "clean_trips_2025.parquet")
        
        # Sample for weather analysis (to manage memory)
        logger.info("\n[2/3] Sampling data for weather analysis...")
        trips_sample = ddf_2025.sample(frac=0.2).compute()
        
        # Run weather analysis
        logger.info("\n[3/3] Running weather analysis...")
        weather_results = self.weather_analyzer.run_full_analysis(trips_sample, self.year)
        
        if weather_results:
            # Create rain elasticity visualization
            wettest_month = weather_results['elasticity_results']['wettest_month']
            self.viz_generator.create_rain_elasticity_scatter(
                weather_results['merged_data'],
                wettest_month
            )
        
        logger.info("\n✓ Phase 4 Complete: The Rain Tax")
        return weather_results
    
    def generate_deliverables(self, congestion_results: dict, weather_results: dict):
        """
        Generate all final deliverables
        - PDF report
        - Summary CSV
        - Dashboard (instructions)
        """
        logger.info("\n" + "=" * 80)
        logger.info("GENERATING DELIVERABLES")
        logger.info("=" * 80)
        
        # Load ghost trips summary
        logger.info("\n[1/4] Loading ghost trips data...")
        ghost_summary_path = Path(PROCESSED_DATA_DIR).parent / "ghost_trips" / "ghost_trips_summary_2025.csv"
        
        if ghost_summary_path.exists():
            ghost_summary = pd.read_csv(ghost_summary_path)
            
            # Create ghost trips visualization
            self.viz_generator.create_ghost_trips_summary(ghost_summary)
        else:
            ghost_summary = pd.DataFrame()
            logger.warning("Ghost trips summary not found")
        
        # Generate PDF report
        logger.info("\n[2/4] Generating PDF audit report...")
        
        revenue_stats = congestion_results.get('revenue_stats', {})
        elasticity_results = weather_results.get('elasticity_results', {}) if weather_results else {}
        top_leakage = congestion_results.get('top_leakage', pd.DataFrame())
        q1_comparison = congestion_results.get('q1_comparison', pd.DataFrame())
        
        report_path = self.report_builder.create_report(
            revenue_stats=revenue_stats,
            elasticity_results=elasticity_results,
            ghost_summary=ghost_summary,
            top_leakage=top_leakage,
            q1_comparison=q1_comparison
        )
        
        logger.info(f"PDF Report: {report_path}")
        
        # Generate summary CSV
        logger.info("\n[3/4] Generating executive summary CSV...")
        summary_path = self.report_builder.create_summary_csv(revenue_stats, elasticity_results)
        logger.info(f"Summary CSV: {summary_path}")
        
        # Dashboard instructions
        logger.info("\n[4/4] Dashboard ready for launch...")
        logger.info("To launch the Streamlit dashboard, run:")
        logger.info("  streamlit run src/dashboard.py")
        
        logger.info("\n✓ All Deliverables Generated")
    
    def _prepare_monthly_data(self, ddf: dd.DataFrame) -> pd.DataFrame:
        """Prepare monthly aggregated data for tip vs surcharge analysis"""
        try:
            # Add month column
            ddf_with_month = ddf.copy()
            ddf_with_month['month'] = ddf_with_month['pickup_time'].dt.month
            
            # Calculate monthly aggregates
            monthly_agg = ddf_with_month.groupby('month').agg({
                'congestion_surcharge': 'mean',
                'tip_amount': 'sum',
                'fare': 'sum'
            }).compute()
            
            # Calculate tip percentage
            monthly_agg['avg_tip_pct'] = (
                monthly_agg['tip_amount'] / monthly_agg['fare'] * 100
            )
            
            monthly_agg = monthly_agg.rename(columns={
                'congestion_surcharge': 'avg_surcharge'
            })
            
            monthly_agg = monthly_agg.reset_index()
            
            return monthly_agg
            
        except Exception as e:
            logger.error(f"Error preparing monthly data: {str(e)}")
            return None
    
    def run_full_pipeline(self):
        """Execute the complete pipeline"""
        start_time = datetime.now()
        
        logger.info(f"\nPipeline started at: {start_time}")
        
        try:
            # Phase 1: Data Engineering
            self.phase1_data_engineering()
            
            # Phase 2: Congestion Zone Impact
            congestion_results = self.phase2_congestion_zone_impact()
            
            # Phase 3: Visual Audit
            self.phase3_visual_audit(congestion_results)
            
            # Phase 4: Rain Tax
            weather_results = self.phase4_rain_tax()
            
            # Generate Deliverables
            self.generate_deliverables(congestion_results, weather_results)
            
            end_time = datetime.now()
            duration = end_time - start_time
            
            logger.info("\n" + "=" * 80)
            logger.info("PIPELINE COMPLETE!")
            logger.info("=" * 80)
            logger.info(f"Total execution time: {duration}")
            logger.info(f"\nOutputs saved to:")
            logger.info(f"  - Data: {PROCESSED_DATA_DIR}")
            logger.info(f"  - Analysis: {OUTPUTS_DIR}")
            logger.info(f"  - Visualizations: {VIZ_DIR}")
            logger.info(f"  - Reports: {REPORTS_DIR}")
            logger.info("\nNext steps:")
            logger.info("  1. Review the PDF report in the reports/ directory")
            logger.info("  2. Launch the dashboard: streamlit run src/dashboard.py")
            logger.info("  3. Create Medium blog post and LinkedIn content")
            
        except Exception as e:
            logger.error(f"\n❌ Pipeline failed: {str(e)}", exc_info=True)
            raise


def main():
    """Main entry point"""
    pipeline = NYCCongestionAuditPipeline()
    pipeline.run_full_pipeline()


if __name__ == "__main__":
    main()

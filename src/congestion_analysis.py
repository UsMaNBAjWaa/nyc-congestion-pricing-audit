"""
Congestion Zone Impact Analysis Module
Handles geospatial analysis, leakage audit, and zone comparisons
"""

import dask.dataframe as dd
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
import logging

from config import (
    PROCESSED_DATA_DIR, OUTPUTS_DIR, CONGESTION_ZONE_LOCATION_IDS,
    BORDER_ZONE_LOCATION_IDS, CONGESTION_START_DATE, Q1_MONTHS
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CongestionZoneAnalyzer:
    """Analyzes congestion zone impact and compliance"""
    
    def __init__(self):
        self.processed_data_dir = PROCESSED_DATA_DIR
        self.outputs_dir = OUTPUTS_DIR
        self.congestion_zone_ids = CONGESTION_ZONE_LOCATION_IDS
        self.border_zone_ids = BORDER_ZONE_LOCATION_IDS
        self.congestion_start = pd.Timestamp(CONGESTION_START_DATE)
    
    def load_clean_data(self, year: int) -> dd.DataFrame:
        """Load processed clean data for a year"""
        file_path = self.processed_data_dir / f"clean_trips_{year}.parquet"
        
        if not file_path.exists():
            logger.error(f"Clean data not found for {year}")
            return None
        
        logger.info(f"Loading clean data for {year}")
        ddf = dd.read_parquet(file_path, engine='pyarrow')
        
        return ddf
    
    def identify_zone_trips(self, ddf: dd.DataFrame) -> dd.DataFrame:
        """
        Identify trips in/out of congestion zone
        
        Args:
            ddf: Dask DataFrame
            
        Returns:
            DataFrame with zone flags added
        """
        logger.info("Identifying congestion zone trips...")
        
        # Flag trips starting in congestion zone
        ddf['pickup_in_zone'] = ddf['pickup_loc'].isin(self.congestion_zone_ids)
        
        # Flag trips ending in congestion zone
        ddf['dropoff_in_zone'] = ddf['dropoff_loc'].isin(self.congestion_zone_ids)
        
        # Flag trips entering zone (outside -> inside)
        ddf['entering_zone'] = (~ddf['pickup_in_zone']) & ddf['dropoff_in_zone']
        
        # Flag trips within zone
        ddf['within_zone'] = ddf['pickup_in_zone'] & ddf['dropoff_in_zone']
        
        # Flag trips leaving zone
        ddf['leaving_zone'] = ddf['pickup_in_zone'] & (~ddf['dropoff_in_zone'])
        
        return ddf
    
    def calculate_surcharge_compliance(self, ddf: dd.DataFrame) -> pd.DataFrame:
        """
        Calculate surcharge compliance rate for trips entering the zone
        
        Args:
            ddf: Dask DataFrame with zone flags
            
        Returns:
            Pandas DataFrame with compliance statistics
        """
        logger.info("Calculating surcharge compliance...")
        
        # Filter for trips after congestion pricing started
        post_congestion = ddf[ddf['pickup_time'] >= self.congestion_start]
        
        # Filter for trips entering the zone
        entering_zone = post_congestion[post_congestion['entering_zone']]
        
        # Group by pickup location
        compliance_by_location = entering_zone.groupby('pickup_loc').agg({
            'congestion_surcharge': ['count', 'sum', 'mean'],
            'total_amount': 'sum'
        }).compute()
        
        # Flatten column names
        compliance_by_location.columns = [
            'total_trips', 'surcharge_sum', 'avg_surcharge', 'total_revenue'
        ]
        
        # Calculate compliance rate (trips with surcharge > 0)
        surcharge_counts = entering_zone.groupby('pickup_loc').apply(
            lambda x: (x['congestion_surcharge'] > 0).sum(),
            meta=('surcharge_count', 'int64')
        ).compute()
        
        compliance_by_location['trips_with_surcharge'] = surcharge_counts
        compliance_by_location['compliance_rate'] = (
            compliance_by_location['trips_with_surcharge'] / 
            compliance_by_location['total_trips'] * 100
        )
        
        # Calculate missing surcharge count
        compliance_by_location['missing_surcharges'] = (
            compliance_by_location['total_trips'] - 
            compliance_by_location['trips_with_surcharge']
        )
        
        # Sort by missing surcharges (descending)
        compliance_by_location = compliance_by_location.sort_values(
            'missing_surcharges', ascending=False
        )
        
        logger.info(f"Overall compliance rate: {compliance_by_location['compliance_rate'].mean():.2f}%")
        
        return compliance_by_location
    
    def get_top_leakage_locations(self, compliance_df: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
        """
        Get top N locations with highest missing surcharges
        
        Args:
            compliance_df: Compliance DataFrame from calculate_surcharge_compliance
            top_n: Number of top locations to return
            
        Returns:
            Top N locations DataFrame
        """
        top_locations = compliance_df.head(top_n)
        
        logger.info(f"Top {top_n} pickup locations with missing surcharges:")
        for idx, row in top_locations.iterrows():
            logger.info(f"  Location {idx}: {row['missing_surcharges']:,.0f} missing surcharges "
                       f"({row['compliance_rate']:.2f}% compliance)")
        
        return top_locations
    
    def compare_q1_volumes(self, ddf_2024: dd.DataFrame, ddf_2025: dd.DataFrame) -> pd.DataFrame:
        """
        Compare Q1 trip volumes entering the zone between 2024 and 2025
        
        Args:
            ddf_2024: 2024 data
            ddf_2025: 2025 data
            
        Returns:
            Comparison DataFrame
        """
        logger.info("Comparing Q1 2024 vs Q1 2025 trip volumes...")
        
        # Filter for Q1 months
        ddf_2024_q1 = ddf_2024[ddf_2024['pickup_time'].dt.month.isin(Q1_MONTHS)]
        ddf_2025_q1 = ddf_2025[ddf_2025['pickup_time'].dt.month.isin(Q1_MONTHS)]
        
        # Add zone flags
        ddf_2024_q1 = self.identify_zone_trips(ddf_2024_q1)
        ddf_2025_q1 = self.identify_zone_trips(ddf_2025_q1)
        
        # Count trips entering zone by taxi type
        volumes_2024 = ddf_2024_q1[ddf_2024_q1['entering_zone']].groupby('taxi_type').size().compute()
        volumes_2025 = ddf_2025_q1[ddf_2025_q1['entering_zone']].groupby('taxi_type').size().compute()
        
        # Create comparison DataFrame
        comparison = pd.DataFrame({
            'Q1_2024': volumes_2024,
            'Q1_2025': volumes_2025
        })
        
        comparison['absolute_change'] = comparison['Q1_2025'] - comparison['Q1_2024']
        comparison['percent_change'] = (
            (comparison['Q1_2025'] - comparison['Q1_2024']) / comparison['Q1_2024'] * 100
        )
        
        logger.info("Q1 Volume Comparison:")
        logger.info(f"\n{comparison}")
        
        return comparison
    
    def calculate_border_effect(self, ddf_2024: dd.DataFrame, ddf_2025: dd.DataFrame) -> pd.DataFrame:
        """
        Calculate % change in drop-offs for border zones
        
        Args:
            ddf_2024: 2024 data
            ddf_2025: 2025 data
            
        Returns:
            Border effect DataFrame
        """
        logger.info("Calculating border effect...")
        
        # Filter for Q1
        ddf_2024_q1 = ddf_2024[ddf_2024['pickup_time'].dt.month.isin(Q1_MONTHS)]
        ddf_2025_q1 = ddf_2025[ddf_2025['pickup_time'].dt.month.isin(Q1_MONTHS)]
        
        # Count drop-offs in border zones
        dropoffs_2024 = ddf_2024_q1[
            ddf_2024_q1['dropoff_loc'].isin(self.border_zone_ids)
        ].groupby('dropoff_loc').size().compute()
        
        dropoffs_2025 = ddf_2025_q1[
            ddf_2025_q1['dropoff_loc'].isin(self.border_zone_ids)
        ].groupby('dropoff_loc').size().compute()
        
        # Create comparison DataFrame
        border_effect = pd.DataFrame({
            'dropoffs_2024': dropoffs_2024,
            'dropoffs_2025': dropoffs_2025
        })
        
        border_effect['percent_change'] = (
            (border_effect['dropoffs_2025'] - border_effect['dropoffs_2024']) / 
            border_effect['dropoffs_2024'] * 100
        )
        
        border_effect = border_effect.sort_values('percent_change', ascending=False)
        
        logger.info(f"Average border zone change: {border_effect['percent_change'].mean():.2f}%")
        
        return border_effect
    
    def calculate_total_surcharge_revenue(self, ddf: dd.DataFrame) -> Dict[str, float]:
        """
        Calculate total surcharge revenue for 2025
        
        Args:
            ddf: 2025 Dask DataFrame
            
        Returns:
            Dictionary with revenue statistics
        """
        logger.info("Calculating total surcharge revenue...")
        
        # Filter for post-congestion pricing
        post_congestion = ddf[ddf['pickup_time'] >= self.congestion_start]
        
        # Calculate total surcharge revenue
        total_revenue = post_congestion['congestion_surcharge'].sum().compute()
        
        # Calculate by taxi type
        revenue_by_type = post_congestion.groupby('taxi_type')['congestion_surcharge'].sum().compute()
        
        # Calculate by month
        post_congestion['month'] = post_congestion['pickup_time'].dt.month
        revenue_by_month = post_congestion.groupby('month')['congestion_surcharge'].sum().compute()
        
        # Count trips with surcharge
        trips_with_surcharge = (post_congestion['congestion_surcharge'] > 0).sum().compute()
        total_trips = post_congestion.shape[0].compute()
        
        revenue_stats = {
            'total_revenue': total_revenue,
            'yellow_revenue': revenue_by_type.get('yellow', 0),
            'green_revenue': revenue_by_type.get('green', 0),
            'trips_with_surcharge': trips_with_surcharge,
            'total_trips': total_trips,
            'avg_surcharge': total_revenue / trips_with_surcharge if trips_with_surcharge > 0 else 0,
            'monthly_revenue': revenue_by_month.to_dict()
        }
        
        logger.info(f"Total 2025 surcharge revenue: ${total_revenue:,.2f}")
        logger.info(f"Trips with surcharge: {trips_with_surcharge:,} ({trips_with_surcharge/total_trips*100:.2f}%)")
        
        return revenue_stats
    
    def run_full_analysis(self):
        """Run complete congestion zone analysis"""
        logger.info("Starting full congestion zone analysis...")
        
        # Load data
        ddf_2024 = self.load_clean_data(2024)
        ddf_2025 = self.load_clean_data(2025)
        
        if ddf_2024 is None or ddf_2025 is None:
            logger.error("Cannot proceed without both years of data")
            return
        
        # Add zone flags
        ddf_2025 = self.identify_zone_trips(ddf_2025)
        
        # 1. Calculate surcharge compliance
        compliance_df = self.calculate_surcharge_compliance(ddf_2025)
        compliance_df.to_csv(self.outputs_dir / "surcharge_compliance.csv")
        
        # 2. Get top leakage locations
        top_leakage = self.get_top_leakage_locations(compliance_df, top_n=3)
        top_leakage.to_csv(self.outputs_dir / "top_leakage_locations.csv")
        
        # 3. Compare Q1 volumes
        q1_comparison = self.compare_q1_volumes(ddf_2024, ddf_2025)
        q1_comparison.to_csv(self.outputs_dir / "q1_volume_comparison.csv")
        
        # 4. Calculate border effect
        border_effect = self.calculate_border_effect(ddf_2024, ddf_2025)
        border_effect.to_csv(self.outputs_dir / "border_effect.csv")
        
        # 5. Calculate total revenue
        revenue_stats = self.calculate_total_surcharge_revenue(ddf_2025)
        
        # Save revenue stats
        revenue_df = pd.DataFrame([revenue_stats])
        revenue_df.to_csv(self.outputs_dir / "surcharge_revenue_stats.csv", index=False)
        
        logger.info("Congestion zone analysis complete!")
        
        return {
            'compliance': compliance_df,
            'top_leakage': top_leakage,
            'q1_comparison': q1_comparison,
            'border_effect': border_effect,
            'revenue_stats': revenue_stats
        }


def main():
    """Main execution function"""
    logger.info("Starting Congestion Zone Analysis")
    
    analyzer = CongestionZoneAnalyzer()
    results = analyzer.run_full_analysis()
    
    logger.info("Analysis complete!")


if __name__ == "__main__":
    main()

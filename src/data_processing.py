"""
Big Data Processing Module using Dask
Handles ETL, schema unification, and ghost trip detection
"""

import dask.dataframe as dd
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple
import logging

from config import (
    RAW_DATA_DIR, PROCESSED_DATA_DIR, GHOST_TRIPS_DIR,
    SCHEMA_MAPPING, UNIFIED_SCHEMA, GHOST_TRIP_THRESHOLDS,
    TAXI_TYPES, YEAR, IMPUTATION_WEIGHTS, CONGESTION_START_DATE
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BigDataProcessor:
    """Handles Big Data processing using Dask"""
    
    def __init__(self):
        self.raw_data_dir = RAW_DATA_DIR
        self.processed_data_dir = PROCESSED_DATA_DIR
        self.ghost_trips_dir = GHOST_TRIPS_DIR
        
    def load_and_standardize(self, file_path: Path, taxi_type: str) -> dd.DataFrame:
        """
        Load a parquet file and standardize schema
        
        Args:
            file_path: Path to parquet file
            taxi_type: 'yellow' or 'green'
            
        Returns:
            Dask DataFrame with standardized schema
        """
        logger.info(f"Loading and standardizing: {file_path.name}")
        
        try:
            # Load with Dask
            ddf = dd.read_parquet(file_path, engine='pyarrow')
            
            # Get schema mapping for this taxi type
            schema_map = SCHEMA_MAPPING[taxi_type]
            
            # Select and rename columns
            available_cols = [col for col in schema_map.keys() if col in ddf.columns]
            ddf_subset = ddf[available_cols]
            
            # Rename to unified schema
            rename_dict = {old: schema_map[old] for old in available_cols}
            ddf_renamed = ddf_subset.rename(columns=rename_dict)
            
            # Add taxi_type column
            ddf_renamed['taxi_type'] = taxi_type
            
            # Ensure all unified schema columns exist
            for col in UNIFIED_SCHEMA:
                if col not in ddf_renamed.columns:
                    ddf_renamed[col] = np.nan
            
            # Select only unified schema columns
            ddf_final = ddf_renamed[UNIFIED_SCHEMA]
            
            return ddf_final
            
        except Exception as e:
            logger.error(f"Error processing {file_path.name}: {str(e)}")
            return None
    
    def load_all_data(self, year: int, taxi_types: List[str] = None) -> dd.DataFrame:
        """
        Load and combine all data for a specific year
        
        Args:
            year: Year to load
            taxi_types: List of taxi types (default: ['yellow', 'green'])
            
        Returns:
            Combined Dask DataFrame
        """
        if taxi_types is None:
            taxi_types = TAXI_TYPES
        
        logger.info(f"Loading all data for {year}")
        
        all_dfs = []
        
        for taxi_type in taxi_types:
            pattern = f"{taxi_type}_tripdata_{year}-*.parquet"
            files = sorted(self.raw_data_dir.glob(pattern))
            
            logger.info(f"Found {len(files)} files for {taxi_type} {year}")
            
            for file_path in files:
                ddf = self.load_and_standardize(file_path, taxi_type)
                if ddf is not None:
                    all_dfs.append(ddf)
        
        if all_dfs:
            combined = dd.concat(all_dfs, axis=0, interleave_partitions=True)
            logger.info(f"Combined dataset shape: {combined.shape[0].compute()} rows")
            return combined
        else:
            logger.error(f"No data loaded for {year}")
            return None
    
    def detect_ghost_trips(self, ddf: dd.DataFrame) -> Tuple[dd.DataFrame, dd.DataFrame]:
        """
        Detect and separate ghost trips based on audit criteria
        
        Args:
            ddf: Input Dask DataFrame
            
        Returns:
            Tuple of (clean_data, ghost_trips)
        """
        logger.info("Detecting ghost trips...")
        
        # Calculate trip duration in minutes
        ddf = ddf.assign(
            trip_duration_minutes=(ddf['dropoff_time'] - ddf['pickup_time']).dt.total_seconds() / 60
        )
        
        # Calculate average speed in MPH
        ddf = ddf.assign(
            avg_speed_mph=ddf['trip_distance'] / (ddf['trip_duration_minutes'] / 60)
        )
        
        # Define ghost trip conditions
        
        # 1. Impossible Physics: Average speed > 65 MPH
        impossible_physics = ddf['avg_speed_mph'] > GHOST_TRIP_THRESHOLDS['max_speed_mph']
        
        # 2. The Teleporter: Trip < 1 minute AND fare > $20
        teleporter = (
            (ddf['trip_duration_minutes'] < GHOST_TRIP_THRESHOLDS['teleporter_max_duration_minutes']) &
            (ddf['fare'] > GHOST_TRIP_THRESHOLDS['teleporter_min_fare'])
        )
        
        # 3. Stationary Ride: Trip distance = 0 AND fare > 0
        stationary = (
            (ddf['trip_distance'] == 0) &
            (ddf['fare'] > GHOST_TRIP_THRESHOLDS['stationary_min_fare'])
        )
        
        # Combine all ghost trip conditions
        is_ghost = impossible_physics | teleporter | stationary
        
        # Add ghost trip type labels using where (Dask-compatible)
        # Initialize with empty string
        ghost_type = dd.from_pandas(pd.Series([''] * len(ddf), name='ghost_type'), npartitions=ddf.npartitions)
        
        # Use map_partitions to assign ghost types (Dask-compatible approach)
        def assign_ghost_types(df):
            # Operate on the pandas dataframe partition directly
            # We create the new column first
            df = df.copy() # Keep copy to avoid SettingWithCopy warnings but Dask might separate anyway
            df['ghost_type'] = ''
            
            # Calculate conditions on this partition
            impossible = df['avg_speed_mph'] > GHOST_TRIP_THRESHOLDS['max_speed_mph']
            tele = (df['trip_duration_minutes'] < GHOST_TRIP_THRESHOLDS['teleporter_max_duration_minutes']) & \
                   (df['fare'] > GHOST_TRIP_THRESHOLDS['teleporter_min_fare'])
            stat = (df['trip_distance'] == 0) & (df['fare'] > GHOST_TRIP_THRESHOLDS['stationary_min_fare'])
            
            # Assign labels
            df.loc[impossible, 'ghost_type'] = 'Impossible Physics'
            df.loc[tele, 'ghost_type'] = 'Teleporter'
            df.loc[stat, 'ghost_type'] = 'Stationary Ride'
            
            return df
        
        # Apply the function to add ghost_type column
        ddf = ddf.map_partitions(assign_ghost_types, meta=ddf._meta.assign(ghost_type=''))
        
        # Separate ghost trips from clean data
        ghost_trips = ddf[is_ghost]
        clean_data = ddf[~is_ghost]
        
        # Apply the function to add ghost_type column
        # meta needs to include the new column
        meta = ddf._meta.copy()
        meta['ghost_type'] = ''
        
        ddf = ddf.map_partitions(assign_ghost_types, meta=meta)
        
        # Separate ghost trips from clean data
        ghost_trips = ddf[is_ghost]
        clean_data = ddf[~is_ghost]
        
        # NOTE: Skipped eager compute() for counts to save memory
        logger.info("Ghost trip detection configured (lazy evaluation)")
        
        return clean_data, ghost_trips
    
    def save_ghost_trips(self, ghost_trips: dd.DataFrame, year: int):
        """
        Save ghost trips to separate files for audit
        
        Args:
            ghost_trips: Dask DataFrame of ghost trips
            year: Year of the data
        """
        logger.info("Saving ghost trips audit log...")
        
        output_path = self.ghost_trips_dir / f"ghost_trips_{year}.parquet"
        
        # Select descriptive columns + audit fields to reduce memory usage
        # We include vendor_id for the "Top 5 Suspicious Vendors" analysis
        columns_to_save = [
            'pickup_time', 'dropoff_time', 'pickup_loc', 'dropoff_loc',
            'trip_distance', 'fare', 'total_amount', 'congestion_surcharge',
            'vendor_id', 'ghost_type'
        ]
        
        # Ensure only available columns are selected
        cols = [c for c in columns_to_save if c in ghost_trips.columns]
        ghost_trips_subset = ghost_trips[cols]
        
        # Save without index to avoid expensive index alignment and memory issues
        # This writes partitions directly
        try:
            ghost_trips_subset.to_parquet(
                output_path,
                engine='pyarrow',
                compression='snappy',
                write_index=False
            )
            logger.info(f"Ghost trips saved to: {output_path}")
        except Exception as e:
            logger.error(f"Failed to save ghost trips parquet: {e}")
        
        # Also save summary statistics if possible
        try:
            # We use the subset for aggregation which might differ slightly if cols were missing, 
            # but usually they are present.
            # We check if fare/trip_distance exist
            agg_dict = {}
            if 'fare' in ghost_trips_subset.columns:
                agg_dict['fare'] = ['count', 'sum', 'mean']
            if 'trip_distance' in ghost_trips_subset.columns:
                agg_dict['trip_distance'] = 'mean'
            
            if agg_dict:
                summary = ghost_trips_subset.groupby(['ghost_type', 'vendor_id']).agg(agg_dict).compute()
                
                summary_path = self.ghost_trips_dir / f"ghost_trips_summary_{year}.csv"
                summary.to_csv(summary_path)
                logger.info(f"Ghost trips summary saved to: {summary_path}")
        except Exception as e:
            logger.warning(f"Could not save ghost trip summary due to memory: {e}")
    
    def impute_december_data(self) -> dd.DataFrame:
        """
        Impute December 2025 data if missing
        Uses weighted average: 30% Dec 2023 + 70% Dec 2024
        
        Returns:
            Imputed December 2025 Dask DataFrame
        """
        logger.info("Checking if December 2025 data needs imputation...")
        
        dec_2025_files = list(self.raw_data_dir.glob("*_tripdata_2025-12.parquet"))
        
        if dec_2025_files:
            logger.info("December 2025 data exists, no imputation needed")
            return None
        
        logger.info("December 2025 data missing, performing imputation...")
        
        # Load December 2023 and 2024 data
        dec_2023_dfs = []
        dec_2024_dfs = []
        
        for taxi_type in TAXI_TYPES:
            # Dec 2023
            file_2023 = self.raw_data_dir / f"{taxi_type}_tripdata_2023-12.parquet"
            if file_2023.exists():
                ddf_2023 = self.load_and_standardize(file_2023, taxi_type)
                if ddf_2023 is not None:
                    dec_2023_dfs.append(ddf_2023)
            
            # Dec 2024
            file_2024 = self.raw_data_dir / f"{taxi_type}_tripdata_2024-12.parquet"
            if file_2024.exists():
                ddf_2024 = self.load_and_standardize(file_2024, taxi_type)
                if ddf_2024 is not None:
                    dec_2024_dfs.append(ddf_2024)
        
        if not dec_2023_dfs or not dec_2024_dfs:
            logger.error("Cannot impute: missing historical December data")
            return None
        
        # Combine data
        combined_2023 = dd.concat(dec_2023_dfs, axis=0)
        combined_2024 = dd.concat(dec_2024_dfs, axis=0)
        
        # Sample based on weights
        sample_2023 = combined_2023.sample(frac=IMPUTATION_WEIGHTS[2023])
        sample_2024 = combined_2024.sample(frac=IMPUTATION_WEIGHTS[2024])
        
        # Combine samples
        imputed = dd.concat([sample_2023, sample_2024], axis=0)
        
        # Update dates to December 2025
        imputed['pickup_time'] = imputed['pickup_time'].map_partitions(
            lambda s: s + pd.DateOffset(years=2),
            meta=('pickup_time', 'datetime64[ns]')
        )
        imputed['dropoff_time'] = imputed['dropoff_time'].map_partitions(
            lambda s: s + pd.DateOffset(years=2),
            meta=('dropoff_time', 'datetime64[ns]')
        )
        
        logger.info("December 2025 data imputed successfully")
        
        return imputed
    
    def process_and_save(self, year: int):
        """
        Complete processing pipeline: load, clean, detect ghost trips, save
        
        Args:
            year: Year to process
        """
        logger.info(f"Starting complete processing for {year}")
        
        # Load all data
        ddf = self.load_all_data(year)
        
        if ddf is None:
            logger.error(f"No data to process for {year}")
            return
        
        # Handle December imputation if needed
        if year == 2025:
            imputed_dec = self.impute_december_data()
            if imputed_dec is not None:
                ddf = dd.concat([ddf, imputed_dec], axis=0)
        
        # Detect ghost trips
        clean_data, ghost_trips = self.detect_ghost_trips(ddf)
        
        # Save ghost trips
        self.save_ghost_trips(ghost_trips, year)
        
        # Save clean data
        output_path = self.processed_data_dir / f"clean_trips_{year}.parquet"
        logger.info(f"Saving clean data to: {output_path}")
        
        clean_data.to_parquet(
            output_path,
            engine='pyarrow',
            compression='snappy'
        )
        
        logger.info(f"Processing complete for {year}")


def main():
    """Main execution function"""
    logger.info("Starting Big Data Processing Pipeline")
    
    processor = BigDataProcessor()
    
    # Process 2024 and 2025 data
    for year in [2024, 2025]:
        processor.process_and_save(year)
    
    logger.info("Big Data Processing Complete!")


if __name__ == "__main__":
    main()

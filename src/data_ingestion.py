"""
Data Ingestion Module for NYC TLC Trip Data
Handles automated scraping and downloading of parquet files
"""

import requests
from bs4 import BeautifulSoup
import re
from pathlib import Path
from tqdm import tqdm
import time
from typing import List, Tuple
import logging

from config import (
    TLC_DATA_URL, RAW_DATA_DIR, TAXI_TYPES, YEAR, MONTHS,
    IMPUTATION_WEIGHTS, COMPARISON_YEARS
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TLCDataIngestion:
    """Handles downloading and organizing NYC TLC trip data"""
    
    def __init__(self):
        self.base_url = TLC_DATA_URL
        self.raw_data_dir = RAW_DATA_DIR
        
    def construct_file_url(self, taxi_type: str, year: int, month: int) -> str:
        """
        Construct the URL for a specific taxi data file
        
        Args:
            taxi_type: 'yellow' or 'green'
            year: Year (e.g., 2025)
            month: Month (1-12)
            
        Returns:
            Full URL to the parquet file
        """
        month_str = f"{month:02d}"
        filename = f"{taxi_type}_tripdata_{year}-{month_str}.parquet"
        return f"{self.base_url}/{filename}"
    
    def download_file(self, url: str, destination: Path) -> bool:
        """
        Download a file from URL to destination
        
        Args:
            url: Source URL
            destination: Destination file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Downloading: {url}")
            response = requests.get(url, stream=True, timeout=300)
            
            if response.status_code == 200:
                total_size = int(response.headers.get('content-length', 0))
                
                with open(destination, 'wb') as f:
                    with tqdm(total=total_size, unit='B', unit_scale=True, 
                             desc=destination.name) as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                
                logger.info(f"Successfully downloaded: {destination.name}")
                return True
            else:
                logger.warning(f"Failed to download {url}: Status {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error downloading {url}: {str(e)}")
            return False
    
    def download_year_data(self, year: int, taxi_types: List[str] = None) -> List[Path]:
        """
        Download all data for a specific year
        
        Args:
            year: Year to download
            taxi_types: List of taxi types (default: ['yellow', 'green'])
            
        Returns:
            List of successfully downloaded file paths
        """
        if taxi_types is None:
            taxi_types = TAXI_TYPES
            
        downloaded_files = []
        
        for taxi_type in taxi_types:
            logger.info(f"Downloading {taxi_type} taxi data for {year}")
            
            for month in MONTHS:
                url = self.construct_file_url(taxi_type, year, month)
                filename = f"{taxi_type}_tripdata_{year}-{month:02d}.parquet"
                destination = self.raw_data_dir / filename
                
                # Skip if file already exists
                if destination.exists():
                    logger.info(f"File already exists: {filename}")
                    downloaded_files.append(destination)
                    continue
                
                # Download the file
                if self.download_file(url, destination):
                    downloaded_files.append(destination)
                else:
                    logger.warning(f"Could not download {filename}")
                
                # Be respectful to the server
                time.sleep(1)
        
        return downloaded_files
    
    def download_comparison_years(self) -> List[Path]:
        """
        Download data for comparison years (2024) and target year (2025)
        
        Returns:
            List of all downloaded file paths
        """
        all_files = []
        
        # Download 2024 data for comparison
        logger.info("Downloading 2024 data for comparison...")
        files_2024 = self.download_year_data(2024)
        all_files.extend(files_2024)
        
        # Download 2025 data (main analysis)
        logger.info("Downloading 2025 data...")
        files_2025 = self.download_year_data(2025)
        all_files.extend(files_2025)
        
        # Download Dec 2023 for potential imputation
        logger.info("Downloading Dec 2023 for imputation fallback...")
        for taxi_type in TAXI_TYPES:
            url = self.construct_file_url(taxi_type, 2023, 12)
            filename = f"{taxi_type}_tripdata_2023-12.parquet"
            destination = self.raw_data_dir / filename
            
            if not destination.exists():
                if self.download_file(url, destination):
                    all_files.append(destination)
            else:
                all_files.append(destination)
            
            time.sleep(1)
        
        return all_files
    
    def check_missing_data(self) -> List[Tuple[str, int, int]]:
        """
        Check for missing data files
        
        Returns:
            List of tuples (taxi_type, year, month) for missing files
        """
        missing = []
        
        for year in [2023, 2024, 2025]:
            months_to_check = [12] if year == 2023 else MONTHS
            
            for taxi_type in TAXI_TYPES:
                for month in months_to_check:
                    filename = f"{taxi_type}_tripdata_{year}-{month:02d}.parquet"
                    filepath = self.raw_data_dir / filename
                    
                    if not filepath.exists():
                        missing.append((taxi_type, year, month))
        
        return missing
    
    def get_downloaded_files(self, year: int = None, taxi_type: str = None) -> List[Path]:
        """
        Get list of downloaded files, optionally filtered
        
        Args:
            year: Filter by year (optional)
            taxi_type: Filter by taxi type (optional)
            
        Returns:
            List of file paths
        """
        pattern = "*_tripdata_*.parquet"
        files = list(self.raw_data_dir.glob(pattern))
        
        if year:
            files = [f for f in files if f"-{year}-" in f.name or f"_{year}-" in f.name]
        
        if taxi_type:
            files = [f for f in files if f.name.startswith(taxi_type)]
        
        return sorted(files)


def main():
    """Main execution function for data ingestion"""
    logger.info("Starting NYC TLC Data Ingestion Pipeline")
    
    ingestion = TLCDataIngestion()
    
    # Download all required data
    downloaded_files = ingestion.download_comparison_years()
    
    logger.info(f"Total files downloaded: {len(downloaded_files)}")
    
    # Check for missing data
    missing = ingestion.check_missing_data()
    if missing:
        logger.warning(f"Missing {len(missing)} files:")
        for taxi_type, year, month in missing:
            logger.warning(f"  - {taxi_type} {year}-{month:02d}")
    else:
        logger.info("All required data files are available!")
    
    return downloaded_files


if __name__ == "__main__":
    main()

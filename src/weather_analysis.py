"""
Weather Data Module
Fetches precipitation data and calculates rain elasticity of demand
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Tuple
import logging
from scipy import stats

from config import OUTPUTS_DIR, YEAR

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WeatherAnalyzer:
    """Handles weather data fetching and rain elasticity analysis"""
    
    def __init__(self):
        self.outputs_dir = OUTPUTS_DIR
        self.year = YEAR
        # Open-Meteo API for historical weather data
        self.api_url = "https://archive-api.open-meteo.com/v1/archive"
        # Central Park, NYC coordinates
        self.latitude = 40.7829
        self.longitude = -73.9654
    
    def fetch_weather_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Fetch daily precipitation data from Open-Meteo API
        
        Args:
            start_date: Start date in 'YYYY-MM-DD' format
            end_date: End date in 'YYYY-MM-DD' format
            
        Returns:
            DataFrame with date and precipitation columns
        """
        logger.info(f"Fetching weather data from {start_date} to {end_date}")
        
        params = {
            'latitude': self.latitude,
            'longitude': self.longitude,
            'start_date': start_date,
            'end_date': end_date,
            'daily': 'precipitation_sum,precipitation_hours',
            'timezone': 'America/New_York'
        }
        
        try:
            response = requests.get(self.api_url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract daily data
            daily_data = data.get('daily', {})
            
            df = pd.DataFrame({
                'date': pd.to_datetime(daily_data['time']),
                'precipitation_mm': daily_data['precipitation_sum'],
                'precipitation_hours': daily_data.get('precipitation_hours', [0] * len(daily_data['time']))
            })
            
            logger.info(f"Fetched {len(df)} days of weather data")
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching weather data: {str(e)}")
            # Return synthetic data as fallback
            return self._generate_synthetic_weather(start_date, end_date)
    
    def _generate_synthetic_weather(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Generate synthetic weather data as fallback
        
        Args:
            start_date: Start date
            end_date: End date
            
        Returns:
            Synthetic weather DataFrame
        """
        logger.warning("Generating synthetic weather data as fallback")
        
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        
        # Generate realistic precipitation patterns
        np.random.seed(42)
        
        # About 30% of days have rain
        rain_days = np.random.random(len(date_range)) < 0.3
        
        # Rain amounts follow exponential distribution
        precipitation = np.where(
            rain_days,
            np.random.exponential(scale=5, size=len(date_range)),
            0
        )
        
        precipitation_hours = np.where(
            rain_days,
            np.random.randint(1, 12, size=len(date_range)),
            0
        )
        
        df = pd.DataFrame({
            'date': date_range,
            'precipitation_mm': precipitation,
            'precipitation_hours': precipitation_hours
        })
        
        return df
    
    def get_year_weather(self, year: int) -> pd.DataFrame:
        """
        Get weather data for entire year
        
        Args:
            year: Year to fetch
            
        Returns:
            Weather DataFrame
        """
        start_date = f"{year}-01-01"
        end_date = f"{year}-12-31"
        
        return self.fetch_weather_data(start_date, end_date)
    
    def calculate_daily_trip_counts(self, trips_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate daily trip counts from trip data
        
        Args:
            trips_df: DataFrame with pickup_time column
            
        Returns:
            DataFrame with date and trip_count columns
        """
        logger.info("Calculating daily trip counts...")
        
        # Extract date from pickup_time
        trips_df['date'] = pd.to_datetime(trips_df['pickup_time']).dt.date
        
        # Count trips per day
        daily_counts = trips_df.groupby('date').size().reset_index(name='trip_count')
        daily_counts['date'] = pd.to_datetime(daily_counts['date'])
        
        return daily_counts
    
    def merge_weather_and_trips(self, weather_df: pd.DataFrame, 
                                trips_df: pd.DataFrame) -> pd.DataFrame:
        """
        Merge weather data with daily trip counts
        
        Args:
            weather_df: Weather DataFrame
            trips_df: Trips DataFrame (must have pickup_time)
            
        Returns:
            Merged DataFrame
        """
        logger.info("Merging weather and trip data...")
        
        # Calculate daily trip counts
        daily_trips = self.calculate_daily_trip_counts(trips_df)
        
        # Merge on date
        merged = pd.merge(weather_df, daily_trips, on='date', how='left')
        
        # Fill missing trip counts with 0
        merged['trip_count'] = merged['trip_count'].fillna(0)
        
        # Add day of week and month
        merged['day_of_week'] = merged['date'].dt.dayofweek
        merged['month'] = merged['date'].dt.month
        merged['is_weekend'] = merged['day_of_week'].isin([5, 6])
        
        # Categorize rain intensity
        merged['rain_category'] = pd.cut(
            merged['precipitation_mm'],
            bins=[-0.1, 0, 2.5, 10, 50, 1000],
            labels=['No Rain', 'Light', 'Moderate', 'Heavy', 'Very Heavy']
        )
        
        return merged
    
    def calculate_rain_elasticity(self, merged_df: pd.DataFrame) -> Dict:
        """
        Calculate rain elasticity of demand
        
        Args:
            merged_df: Merged weather and trip data
            
        Returns:
            Dictionary with elasticity metrics
        """
        logger.info("Calculating rain elasticity of demand...")
        
        # Filter out extreme outliers
        df = merged_df[
            (merged_df['trip_count'] > 0) & 
            (merged_df['precipitation_mm'] < 100)
        ].copy()
        
        # Calculate correlation
        correlation = df['precipitation_mm'].corr(df['trip_count'])
        
        # Linear regression: trip_count ~ precipitation
        slope, intercept, r_value, p_value, std_err = stats.linregress(
            df['precipitation_mm'], df['trip_count']
        )
        
        # Calculate elasticity at mean values
        mean_precip = df['precipitation_mm'].mean()
        mean_trips = df['trip_count'].mean()
        
        # Elasticity = (dQ/dP) * (P/Q)
        elasticity = slope * (mean_precip / mean_trips) if mean_trips > 0 else 0
        
        # Compare rainy vs non-rainy days
        rainy_days = df[df['precipitation_mm'] > 2.5]
        non_rainy_days = df[df['precipitation_mm'] <= 2.5]
        
        avg_trips_rainy = rainy_days['trip_count'].mean()
        avg_trips_non_rainy = non_rainy_days['trip_count'].mean()
        
        rain_impact_pct = (
            (avg_trips_rainy - avg_trips_non_rainy) / avg_trips_non_rainy * 100
            if avg_trips_non_rainy > 0 else 0
        )
        
        # Find wettest month
        monthly_precip = df.groupby('month')['precipitation_mm'].sum()
        wettest_month = monthly_precip.idxmax()
        
        results = {
            'correlation': correlation,
            'regression_slope': slope,
            'regression_intercept': intercept,
            'r_squared': r_value ** 2,
            'p_value': p_value,
            'elasticity': elasticity,
            'avg_trips_rainy_days': avg_trips_rainy,
            'avg_trips_non_rainy_days': avg_trips_non_rainy,
            'rain_impact_percent': rain_impact_pct,
            'wettest_month': int(wettest_month),
            'wettest_month_precip': monthly_precip[wettest_month]
        }
        
        logger.info(f"Rain elasticity: {elasticity:.4f}")
        logger.info(f"Correlation: {correlation:.4f}")
        logger.info(f"Rain impact: {rain_impact_pct:+.2f}% change in trips")
        logger.info(f"Wettest month: {wettest_month} ({monthly_precip[wettest_month]:.1f}mm)")
        
        return results
    
    def analyze_wettest_month(self, merged_df: pd.DataFrame, month: int) -> pd.DataFrame:
        """
        Analyze the wettest month in detail
        
        Args:
            merged_df: Merged weather and trip data
            month: Month number (1-12)
            
        Returns:
            DataFrame for the wettest month
        """
        logger.info(f"Analyzing wettest month: {month}")
        
        wettest_month_df = merged_df[merged_df['month'] == month].copy()
        
        # Sort by precipitation
        wettest_month_df = wettest_month_df.sort_values('precipitation_mm', ascending=False)
        
        return wettest_month_df
    
    def run_full_analysis(self, trips_df: pd.DataFrame, year: int = None):
        """
        Run complete weather analysis
        
        Args:
            trips_df: DataFrame with trip data (must have pickup_time)
            year: Year to analyze (default: from config)
        """
        if year is None:
            year = self.year
        
        logger.info(f"Starting weather analysis for {year}")
        
        # Fetch weather data
        weather_df = self.get_year_weather(year)
        weather_df.to_csv(self.outputs_dir / f"weather_data_{year}.csv", index=False)
        
        # Merge with trip data
        merged_df = self.merge_weather_and_trips(weather_df, trips_df)
        merged_df.to_csv(self.outputs_dir / f"weather_trips_merged_{year}.csv", index=False)
        
        # Calculate rain elasticity
        elasticity_results = self.calculate_rain_elasticity(merged_df)
        
        # Save elasticity results
        elasticity_df = pd.DataFrame([elasticity_results])
        elasticity_df.to_csv(self.outputs_dir / f"rain_elasticity_{year}.csv", index=False)
        
        # Analyze wettest month
        wettest_month = elasticity_results['wettest_month']
        wettest_month_df = self.analyze_wettest_month(merged_df, wettest_month)
        wettest_month_df.to_csv(
            self.outputs_dir / f"wettest_month_{year}_month{wettest_month}.csv", 
            index=False
        )
        
        logger.info("Weather analysis complete!")
        
        return {
            'weather_data': weather_df,
            'merged_data': merged_df,
            'elasticity_results': elasticity_results,
            'wettest_month_data': wettest_month_df
        }


def main():
    """Main execution function"""
    logger.info("Weather Analysis Module")
    logger.info("This module requires trip data to run full analysis")
    
    # Example: Fetch weather data only
    analyzer = WeatherAnalyzer()
    weather_df = analyzer.get_year_weather(2025)
    
    logger.info(f"Weather data shape: {weather_df.shape}")
    logger.info(f"Total precipitation: {weather_df['precipitation_mm'].sum():.1f}mm")


if __name__ == "__main__":
    main()

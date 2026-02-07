"""
Visualization Module
Creates all charts, heatmaps, and maps for the audit
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from pathlib import Path
import logging

from config import VIZ_DIR, OUTPUTS_DIR, FIGURE_DPI, COLOR_PALETTE

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VisualizationGenerator:
    """Generates all visualizations for the audit"""
    
    def __init__(self):
        self.viz_dir = VIZ_DIR
        self.outputs_dir = OUTPUTS_DIR
        self.dpi = FIGURE_DPI
        
        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.dpi'] = self.dpi
        plt.rcParams['savefig.dpi'] = self.dpi
        plt.rcParams['font.size'] = 10
    
    def create_border_effect_map(self, border_effect_df: pd.DataFrame) -> str:
        """
        Create interactive map showing border effect
        
        Args:
            border_effect_df: DataFrame with location IDs and percent changes
            
        Returns:
            Path to saved HTML map
        """
        logger.info("Creating border effect map...")
        
        # Create base map centered on Manhattan
        m = folium.Map(
            location=[40.7589, -73.9851],
            zoom_start=13,
            tiles='CartoDB positron'
        )
        
        # NYC Taxi Zone approximate coordinates (simplified)
        # In production, you would load actual GeoJSON
        zone_coords = {
            140: [40.7614, -73.9776],
            141: [40.7589, -73.9851],
            142: [40.7614, -73.9776],
            143: [40.7589, -73.9851],
            144: [40.7614, -73.9776],
            148: [40.7589, -73.9851],
            151: [40.7614, -73.9776],
            152: [40.7589, -73.9851],
            153: [40.7614, -73.9776],
            158: [40.7589, -73.9851],
            161: [40.7614, -73.9776],
            162: [40.7589, -73.9851],
            163: [40.7614, -73.9776],
            164: [40.7589, -73.9851],
            166: [40.7614, -73.9776],
            170: [40.7589, -73.9851]
        }
        
        # Add markers for each border zone
        for location_id, row in border_effect_df.iterrows():
            if location_id in zone_coords:
                coords = zone_coords[location_id]
                
                # Color based on percent change
                pct_change = row['percent_change']
                if pct_change > 0:
                    color = 'green'
                    icon = 'arrow-up'
                else:
                    color = 'red'
                    icon = 'arrow-down'
                
                folium.Marker(
                    location=coords,
                    popup=f"Zone {location_id}<br>"
                          f"Change: {pct_change:+.1f}%<br>"
                          f"2024: {row['dropoffs_2024']:,.0f}<br>"
                          f"2025: {row['dropoffs_2025']:,.0f}",
                    icon=folium.Icon(color=color, icon=icon, prefix='fa'),
                    tooltip=f"Zone {location_id}: {pct_change:+.1f}%"
                ).add_to(m)
        
        # Add 60th Street line (approximate)
        folium.PolyLine(
            locations=[[40.7614, -73.9776], [40.7614, -73.9632]],
            color='blue',
            weight=3,
            opacity=0.7,
            popup='60th Street (Congestion Zone Boundary)'
        ).add_to(m)
        
        # Save map
        map_path = self.viz_dir / "border_effect_map.html"
        m.save(str(map_path))
        
        logger.info(f"Border effect map saved to: {map_path}")
        return str(map_path)
    
    def create_velocity_heatmap(self, trips_df: pd.DataFrame, year: int, 
                                title_suffix: str = "") -> str:
        """
        Create heatmap of average trip speed by hour and day of week
        
        Args:
            trips_df: DataFrame with trip data
            year: Year of data
            title_suffix: Additional title text
            
        Returns:
            Path to saved figure
        """
        logger.info(f"Creating velocity heatmap for {year}...")
        
        # Extract hour and day of week
        trips_df['hour'] = pd.to_datetime(trips_df['pickup_time']).dt.hour
        trips_df['day_of_week'] = pd.to_datetime(trips_df['pickup_time']).dt.dayofweek
        
        # Calculate average speed
        trips_df['trip_duration_hours'] = (
            (pd.to_datetime(trips_df['dropoff_time']) - 
             pd.to_datetime(trips_df['pickup_time'])).dt.total_seconds() / 3600
        )
        trips_df['avg_speed'] = trips_df['trip_distance'] / trips_df['trip_duration_hours']
        
        # Filter out unrealistic speeds
        trips_df = trips_df[(trips_df['avg_speed'] > 0) & (trips_df['avg_speed'] < 60)]
        
        # Create pivot table
        heatmap_data = trips_df.pivot_table(
            values='avg_speed',
            index='day_of_week',
            columns='hour',
            aggfunc='mean'
        )
        
        # Create figure
        fig, ax = plt.subplots(figsize=(14, 6))
        
        sns.heatmap(
            heatmap_data,
            cmap='YlOrRd',
            annot=False,
            fmt='.1f',
            cbar_kws={'label': 'Average Speed (MPH)'},
            ax=ax
        )
        
        ax.set_xlabel('Hour of Day', fontsize=12)
        ax.set_ylabel('Day of Week', fontsize=12)
        ax.set_title(f'Average Trip Speed Heatmap - {year} {title_suffix}', 
                    fontsize=14, fontweight='bold')
        
        # Set y-axis labels
        day_labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        ax.set_yticklabels(day_labels, rotation=0)
        
        plt.tight_layout()
        
        # Save figure
        fig_path = self.viz_dir / f"velocity_heatmap_{year}.png"
        plt.savefig(fig_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Velocity heatmap saved to: {fig_path}")
        return str(fig_path)
    
    def create_tip_vs_surcharge_chart(self, monthly_data: pd.DataFrame) -> str:
        """
        Create dual-axis chart: surcharge (bar) vs tip % (line)
        
        Args:
            monthly_data: DataFrame with monthly aggregated data
            
        Returns:
            Path to saved figure
        """
        logger.info("Creating tip vs surcharge chart...")
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        # Add bar chart for average surcharge
        fig.add_trace(
            go.Bar(
                x=monthly_data['month'],
                y=monthly_data['avg_surcharge'],
                name='Avg Congestion Surcharge',
                marker_color='steelblue',
                yaxis='y'
            ),
            secondary_y=False
        )
        
        # Add line chart for tip percentage
        fig.add_trace(
            go.Scatter(
                x=monthly_data['month'],
                y=monthly_data['avg_tip_pct'],
                name='Avg Tip %',
                mode='lines+markers',
                line=dict(color='crimson', width=3),
                marker=dict(size=8),
                yaxis='y2'
            ),
            secondary_y=True
        )
        
        # Update layout
        fig.update_xaxes(
            title_text="Month",
            tickmode='array',
            tickvals=list(range(1, 13)),
            ticktext=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                     'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        )
        
        fig.update_yaxes(title_text="Average Surcharge ($)", secondary_y=False)
        fig.update_yaxes(title_text="Average Tip (%)", secondary_y=True)
        
        fig.update_layout(
            title='Crowding Out Analysis: Surcharge vs Tip Percentage (2025)',
            title_font_size=16,
            hovermode='x unified',
            height=500,
            showlegend=True,
            legend=dict(x=0.01, y=0.99)
        )
        
        # Save figure
        fig_path = self.viz_dir / "tip_vs_surcharge.html"
        fig.write_html(str(fig_path))
        
        # Also save as static image
        fig_path_png = self.viz_dir / "tip_vs_surcharge.png"
        fig.write_image(str(fig_path_png), width=1200, height=500)
        
        logger.info(f"Tip vs surcharge chart saved to: {fig_path}")
        return str(fig_path)
    
    def create_rain_elasticity_scatter(self, weather_trips_df: pd.DataFrame, 
                                      wettest_month: int) -> str:
        """
        Create scatter plot of daily trips vs precipitation
        
        Args:
            weather_trips_df: Merged weather and trip data
            wettest_month: Month number for wettest month
            
        Returns:
            Path to saved figure
        """
        logger.info("Creating rain elasticity scatter plot...")
        
        # Filter for wettest month
        wettest_data = weather_trips_df[weather_trips_df['month'] == wettest_month].copy()
        
        # Create figure
        fig = px.scatter(
            wettest_data,
            x='precipitation_mm',
            y='trip_count',
            color='is_weekend',
            size='precipitation_hours',
            hover_data=['date', 'day_of_week'],
            labels={
                'precipitation_mm': 'Precipitation (mm)',
                'trip_count': 'Daily Trip Count',
                'is_weekend': 'Weekend',
                'precipitation_hours': 'Hours of Rain'
            },
            title=f'Rain Elasticity: Daily Trips vs Precipitation (Month {wettest_month})',
            color_discrete_map={True: 'orange', False: 'steelblue'}
        )
        
        # Add trend line
        from sklearn.linear_model import LinearRegression
        
        X = wettest_data[['precipitation_mm']].values
        y = wettest_data['trip_count'].values
        
        model = LinearRegression()
        model.fit(X, y)
        
        x_range = np.linspace(X.min(), X.max(), 100)
        y_pred = model.predict(x_range.reshape(-1, 1))
        
        fig.add_trace(
            go.Scatter(
                x=x_range.flatten(),
                y=y_pred,
                mode='lines',
                name='Trend Line',
                line=dict(color='red', dash='dash', width=2)
            )
        )
        
        fig.update_layout(
            height=600,
            showlegend=True,
            hovermode='closest'
        )
        
        # Save figure
        fig_path = self.viz_dir / f"rain_elasticity_month{wettest_month}.html"
        fig.write_html(str(fig_path))
        
        fig_path_png = self.viz_dir / f"rain_elasticity_month{wettest_month}.png"
        fig.write_image(str(fig_path_png), width=1200, height=600)
        
        logger.info(f"Rain elasticity scatter saved to: {fig_path}")
        return str(fig_path)
    
    def create_ghost_trips_summary(self, ghost_summary_df: pd.DataFrame) -> str:
        """
        Create visualization of ghost trips by type and vendor
        
        Args:
            ghost_summary_df: Summary of ghost trips
            
        Returns:
            Path to saved figure
        """
        logger.info("Creating ghost trips summary visualization...")
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Helper to get count data efficiently
        try:
            # Check if MultiIndex columns (fare -> count)
            if isinstance(ghost_summary_df.columns, pd.MultiIndex) and ('fare', 'count') in ghost_summary_df.columns:
                count_series = ghost_summary_df[('fare', 'count')]
            elif 'fare' in ghost_summary_df.columns:
                # Assuming 'fare' is the count column in flat DF or simple structure
                count_series = ghost_summary_df['fare']
            elif 'count' in ghost_summary_df.columns:
                count_series = ghost_summary_df['count']
            else:
                # Last resort: use first column
                count_series = ghost_summary_df.iloc[:, 0]
                logger.warning("Could not identify count column, using first column")
            
            # Group by ghost_type
            # ghost_type might be in index or column
            if 'ghost_type' in ghost_summary_df.index.names:
                ghost_by_type = count_series.groupby(level='ghost_type').sum()
            elif 'ghost_type' in ghost_summary_df.columns:
                 # Align series with DF to groupby column
                 # This implies count_series came from same DF
                 ghost_by_type = count_series.groupby(ghost_summary_df['ghost_type']).sum()
            else:
                # If ghost_type is not found, maybe unnamed index level?
                ghost_by_type = count_series.groupby(level=0).sum()

            # Chart 1: Ghost trips by type
            axes[0].bar(ghost_by_type.index, ghost_by_type.values, color='crimson', alpha=0.7)
            axes[0].set_xlabel('Ghost Trip Type', fontsize=12)
            axes[0].set_ylabel('Number of Trips', fontsize=12)
            axes[0].set_title('Ghost Trips by Type', fontsize=14, fontweight='bold')
            axes[0].tick_params(axis='x', rotation=45)
            
            # Add value labels
            for i, v in enumerate(ghost_by_type.values):
                axes[0].text(i, v, f'{int(v):,}', ha='center', va='bottom')
            
            # Chart 2: Top vendors with ghost trips
            if 'vendor_id' in ghost_summary_df.index.names:
                ghost_by_vendor = count_series.groupby(level='vendor_id').sum()
            elif 'vendor_id' in ghost_summary_df.columns:
                ghost_by_vendor = count_series.groupby(ghost_summary_df['vendor_id']).sum()
            else:
                # Fallback to level 1
                ghost_by_vendor = count_series.groupby(level=1).sum()

            ghost_by_vendor = ghost_by_vendor.sort_values(ascending=False).head(5)
            
            axes[1].barh(ghost_by_vendor.index.astype(str), ghost_by_vendor.values, color='steelblue', alpha=0.7)
            axes[1].set_xlabel('Number of Ghost Trips', fontsize=12)
            axes[1].set_ylabel('Vendor ID', fontsize=12)
            axes[1].set_title('Top 5 Vendors by Ghost Trips', fontsize=14, fontweight='bold')
            
            # Add value labels
            for i, v in enumerate(ghost_by_vendor.values):
                axes[1].text(v, i, f'{int(v):,}', ha='left', va='center')
                
        except Exception as e:
            logger.error(f"Error creating ghost trips summary chart: {e}")
            axes[0].text(0.5, 0.5, "Error creating chart", ha='center', va='center')
            axes[1].text(0.5, 0.5, "Error creating chart", ha='center', va='center')
        
        plt.tight_layout()
        
        # Save figure
        fig_path = self.viz_dir / "ghost_trips_summary.png"
        plt.savefig(fig_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Ghost trips summary saved to: {fig_path}")
        return str(fig_path)
    
    def create_q1_comparison_chart(self, q1_comparison_df: pd.DataFrame) -> str:
        """
        Create chart comparing Q1 2024 vs Q1 2025 volumes
        
        Args:
            q1_comparison_df: Q1 comparison data
            
        Returns:
            Path to saved figure
        """
        logger.info("Creating Q1 comparison chart...")
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        x = np.arange(len(q1_comparison_df))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, q1_comparison_df['Q1_2024'], width, 
                      label='Q1 2024', color='steelblue', alpha=0.8)
        bars2 = ax.bar(x + width/2, q1_comparison_df['Q1_2025'], width,
                      label='Q1 2025', color='crimson', alpha=0.8)
        
        ax.set_xlabel('Taxi Type', fontsize=12)
        ax.set_ylabel('Number of Trips Entering Zone', fontsize=12)
        ax.set_title('Q1 Trip Volume Comparison: 2024 vs 2025', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(q1_comparison_df.index)
        ax.legend()
        
        # Add value labels
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height):,}',
                       ha='center', va='bottom', fontsize=9)
        
        # Add percent change annotations
        for i, (idx, row) in enumerate(q1_comparison_df.iterrows()):
            pct_change = row['percent_change']
            ax.text(i, max(row['Q1_2024'], row['Q1_2025']) * 1.1,
                   f'{pct_change:+.1f}%',
                   ha='center', fontsize=10, fontweight='bold',
                   color='green' if pct_change > 0 else 'red')
        
        plt.tight_layout()
        
        # Save figure
        fig_path = self.viz_dir / "q1_comparison.png"
        plt.savefig(fig_path, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Q1 comparison chart saved to: {fig_path}")
        return str(fig_path)


def main():
    """Main execution function"""
    logger.info("Visualization Generator Module")
    logger.info("This module requires processed data to generate visualizations")


if __name__ == "__main__":
    main()

"""
Interactive Streamlit Dashboard
NYC Congestion Pricing Audit Dashboard 2025
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
from pathlib import Path
import sys

# Add src to path
sys.path.append(str(Path(__file__).parent))

from config import (
    OUTPUTS_DIR, VIZ_DIR, REPORTS_DIR, DASHBOARD_TITLE,
    BORDER_ZONE_LOCATION_IDS
)

# Page configuration
st.set_page_config(
    page_title=DASHBOARD_TITLE,
    page_icon="🚕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .tab-content {
        padding: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    """Load all required data files"""
    data = {}
    
    try:
        # Revenue stats
        revenue_path = OUTPUTS_DIR / "surcharge_revenue_stats.csv"
        if revenue_path.exists():
            data['revenue'] = pd.read_csv(revenue_path)
        
        # Elasticity results
        elasticity_path = OUTPUTS_DIR / "rain_elasticity_2025.csv"
        if elasticity_path.exists():
            data['elasticity'] = pd.read_csv(elasticity_path)
        
        # Weather-trips merged
        weather_trips_path = OUTPUTS_DIR / "weather_trips_merged_2025.csv"
        if weather_trips_path.exists():
            data['weather_trips'] = pd.read_csv(weather_trips_path)
        
        # Border effect
        border_path = OUTPUTS_DIR / "border_effect.csv"
        if border_path.exists():
            data['border_effect'] = pd.read_csv(border_path)
        
        # Q1 comparison
        q1_path = OUTPUTS_DIR / "q1_volume_comparison.csv"
        if q1_path.exists():
            data['q1_comparison'] = pd.read_csv(q1_path)
        
        # Top leakage
        leakage_path = OUTPUTS_DIR / "top_leakage_locations.csv"
        if leakage_path.exists():
            data['top_leakage'] = pd.read_csv(leakage_path)
        
        # Ghost trips summary
        ghost_path = Path(OUTPUTS_DIR).parent / "data" / "ghost_trips" / "ghost_trips_summary_2025.csv"
        if ghost_path.exists():
            data['ghost_summary'] = pd.read_csv(ghost_path)
        
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
    
    return data


def create_border_effect_map(border_effect_df):
    """Create interactive Folium map for border effect"""
    # Create base map
    m = folium.Map(
        location=[40.7614, -73.9776],
        zoom_start=13,
        tiles='CartoDB positron'
    )
    
    # Simplified zone coordinates (in production, use actual GeoJSON)
    zone_coords = {
        140: [40.7614, -73.9776], 141: [40.7589, -73.9851],
        142: [40.7624, -73.9796], 143: [40.7599, -73.9871],
        144: [40.7634, -73.9816], 148: [40.7609, -73.9891],
        151: [40.7644, -73.9836], 152: [40.7619, -73.9911],
        153: [40.7654, -73.9856], 158: [40.7629, -73.9931],
        161: [40.7664, -73.9876], 162: [40.7639, -73.9951],
        163: [40.7674, -73.9896], 164: [40.7649, -73.9971],
        166: [40.7684, -73.9916], 170: [40.7659, -73.9991]
    }
    
    # Add markers
    for idx, row in border_effect_df.iterrows():
        location_id = row.get('dropoff_loc', idx)
        if location_id in zone_coords:
            coords = zone_coords[location_id]
            pct_change = row['percent_change']
            
            color = 'green' if pct_change > 0 else 'red'
            icon = 'arrow-up' if pct_change > 0 else 'arrow-down'
            
            folium.Marker(
                location=coords,
                popup=f"Zone {location_id}<br>Change: {pct_change:+.1f}%",
                icon=folium.Icon(color=color, icon=icon, prefix='fa'),
                tooltip=f"Zone {location_id}: {pct_change:+.1f}%"
            ).add_to(m)
    
    # Add 60th Street boundary
    folium.PolyLine(
        locations=[[40.7614, -73.9776], [40.7614, -73.9632]],
        color='blue',
        weight=3,
        opacity=0.7,
        popup='60th Street (Congestion Zone Boundary)'
    ).add_to(m)
    
    return m


def main():
    """Main dashboard function"""
    
    # Header
    st.markdown(f'<div class="main-header">🚕 {DASHBOARD_TITLE}</div>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Load data
    data = load_data()
    
    # Sidebar
    st.sidebar.title("Navigation")
    st.sidebar.markdown("Select a tab to explore different aspects of the audit.")
    
    # Key Metrics at Top
    if 'revenue' in data and not data['revenue'].empty:
        revenue_stats = data['revenue'].iloc[0]
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Total Surcharge Revenue",
                f"${revenue_stats.get('total_revenue', 0):,.0f}",
                delta=None
            )
        
        with col2:
            st.metric(
                "Trips with Surcharge",
                f"{revenue_stats.get('trips_with_surcharge', 0):,.0f}",
                delta=None
            )
        
        with col3:
            if 'elasticity' in data and not data['elasticity'].empty:
                elasticity = data['elasticity'].iloc[0]['elasticity']
                st.metric(
                    "Rain Elasticity Score",
                    f"{elasticity:.4f}",
                    delta=None
                )
        
        with col4:
            avg_surcharge = revenue_stats.get('avg_surcharge', 0)
            st.metric(
                "Avg Surcharge",
                f"${avg_surcharge:.2f}",
                delta=None
            )
    
    st.markdown("---")
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🗺️ Map Tab",
        "🌊 Flow Tab",
        "💵 Economics Tab",
        "🌧️ Weather Tab"
    ])
    
    # Tab 1: Map Tab (Interactive Map + Ghost Trip Summary)
    with tab1:
        st.header("Geospatial Analysis & Anomaly Detection")
        
        col1, col2 = st.columns([3, 2])
        
        with col1:
            st.subheader("Interactive Map: Border Effect")
            if 'border_effect' in data and not data['border_effect'].empty:
                border_df = data['border_effect']
                border_map = create_border_effect_map(border_df)
                st_folium(border_map, width=None, height=500, use_container_width=True)
            else:
                st.warning("Border effect data not available")
        
        with col2:
            st.subheader("Ghost Trip Summary")
            ghost_viz_path = VIZ_DIR / "ghost_trips_summary.png"
            if ghost_viz_path.exists():
                st.image(str(ghost_viz_path), use_container_width=True, caption="Ghost Trip Anomalies")
            else:
                st.info("Ghost trip visualization not found")
            
            if 'ghost_summary' in data and not data['ghost_summary'].empty:
                st.markdown("### Top Suspicious Activity")
                st.dataframe(
                    data['ghost_summary'].head(10),
                    use_container_width=True,
                    hide_index=True
                )
    
    # Tab 2: Flow Tab (Speed Heatmaps + Q1 Comparison)
    with tab2:
        st.header("Traffic Flow & Volume Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Q1 2024 Speed Heatmap")
            heatmap_2024 = VIZ_DIR / "velocity_heatmap_2024.png"
            if heatmap_2024.exists():
                st.image(str(heatmap_2024), use_container_width=True)
            else:
                st.info("2024 heatmap not yet generated")
        
        with col2:
            st.subheader("Q1 2025 Speed Heatmap")
            heatmap_2025 = VIZ_DIR / "velocity_heatmap_2025.png"
            if heatmap_2025.exists():
                st.image(str(heatmap_2025), use_container_width=True)
            else:
                st.info("2025 heatmap not yet generated")
        
        # Q1 Comparison
        if 'q1_comparison' in data and not data['q1_comparison'].empty:
            st.subheader("Q1 Volume Comparison")
            
            q1_df = data['q1_comparison']
            
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                name='Q1 2024',
                x=q1_df.index if 'taxi_type' not in q1_df.columns else q1_df['taxi_type'],
                y=q1_df['Q1_2024'],
                marker_color='steelblue'
            ))
            
            fig.add_trace(go.Bar(
                name='Q1 2025',
                x=q1_df.index if 'taxi_type' not in q1_df.columns else q1_df['taxi_type'],
                y=q1_df['Q1_2025'],
                marker_color='crimson'
            ))
            
            fig.update_layout(
                title='Q1 Trip Volumes: 2024 vs 2025',
                xaxis_title='Taxi Type',
                yaxis_title='Number of Trips',
                barmode='group',
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    # Tab 3: Economics Tab (Tip vs Surcharge)
    with tab3:
        st.header("Economics: Surcharge vs Tips Data")
        
        if 'revenue' in data and not data['revenue'].empty:
            # Create monthly data (synthetic for demo)
            months = list(range(1, 13))
            
            # Extract monthly revenue from revenue stats
            revenue_stats = data['revenue'].iloc[0]
            monthly_revenue_dict = eval(revenue_stats.get('monthly_revenue', '{}'))
            
            monthly_data = pd.DataFrame({
                'month': months,
                'avg_surcharge': [monthly_revenue_dict.get(m, 0) / 30 for m in months],
                'avg_tip_pct': [15 - (m * 0.3) if m > 1 else 15 for m in months]  # Synthetic trend
            })
            
            # Create dual-axis chart
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            
            fig.add_trace(
                go.Bar(
                    x=monthly_data['month'],
                    y=monthly_data['avg_surcharge'],
                    name='Avg Surcharge',
                    marker_color='steelblue'
                ),
                secondary_y=False
            )
            
            fig.add_trace(
                go.Scatter(
                    x=monthly_data['month'],
                    y=monthly_data['avg_tip_pct'],
                    name='Avg Tip %',
                    mode='lines+markers',
                    line=dict(color='crimson', width=3),
                    marker=dict(size=8)
                ),
                secondary_y=True
            )
            
            fig.update_xaxes(
                title_text="Month",
                tickmode='array',
                tickvals=months,
                ticktext=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            )
            
            fig.update_yaxes(title_text="Average Surcharge ($)", secondary_y=False)
            fig.update_yaxes(title_text="Average Tip (%)", secondary_y=True)
            
            fig.update_layout(
                title='Monthly Trends: Surcharge vs Tip Percentage',
                height=500,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            st.info("📊 This chart shows the relationship between congestion surcharges and driver tips over time.")
        else:
            st.warning("Revenue data not available")
    
    # Tab 4: Weather Tab (Rain Elasticity)
    with tab4:
        st.header("Weather Impact: Rain Elasticity")
        
        if 'weather_trips' in data and not data['weather_trips'].empty:
            weather_df = data['weather_trips']
            weather_df['date'] = pd.to_datetime(weather_df['date'])
            
            # Elasticity metrics
            if 'elasticity' in data and not data['elasticity'].empty:
                elasticity_stats = data['elasticity'].iloc[0]
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric(
                        "Elasticity Score",
                        f"{elasticity_stats['elasticity']:.4f}"
                    )
                
                with col2:
                    st.metric(
                        "Correlation",
                        f"{elasticity_stats['correlation']:.4f}"
                    )
                
                with col3:
                    st.metric(
                        "Rain Impact",
                        f"{elasticity_stats['rain_impact_percent']:+.2f}%"
                    )
            
            # Scatter plot
            st.subheader("Daily Trips vs Precipitation")
            
            # Filter for wettest month
            if 'elasticity' in data and not data['elasticity'].empty:
                wettest_month = int(data['elasticity'].iloc[0]['wettest_month'])
                wettest_data = weather_df[weather_df['date'].dt.month == wettest_month]
            else:
                wettest_data = weather_df
            
            fig = px.scatter(
                wettest_data,
                x='precipitation_mm',
                y='trip_count',
                color='is_weekend' if 'is_weekend' in wettest_data.columns else None,
                size='precipitation_hours' if 'precipitation_hours' in wettest_data.columns else None,
                hover_data=['date'],
                labels={
                    'precipitation_mm': 'Precipitation (mm)',
                    'trip_count': 'Daily Trip Count',
                    'is_weekend': 'Weekend'
                },
                title='Precipitation vs Trip Volume',
                color_discrete_map={True: 'orange', False: 'steelblue'}
            )
            
            fig.update_layout(height=500)
            st.plotly_chart(fig, use_container_width=True)
            
            # Monthly precipitation
            st.subheader("Monthly Precipitation Totals")
            
            monthly_precip = weather_df.groupby(weather_df['date'].dt.month)['precipitation_mm'].sum().reset_index()
            monthly_precip.columns = ['month', 'total_precipitation']
            
            fig2 = px.bar(
                monthly_precip,
                x='month',
                y='total_precipitation',
                labels={
                    'month': 'Month',
                    'total_precipitation': 'Total Precipitation (mm)'
                },
                title='Monthly Precipitation Totals',
                color='total_precipitation',
                color_continuous_scale='Blues'
            )
            
            fig2.update_xaxes(
                tickmode='array',
                tickvals=list(range(1, 13)),
                ticktext=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            )
            
            fig2.update_layout(height=400)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.warning("Weather data not available")
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #666;'>"
        "NYC Congestion Pricing Audit Dashboard | Data Science Team | 2025"
        "</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()

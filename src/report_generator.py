"""
Report Generation Module
Creates PDF audit report with executive summary and findings
"""

from fpdf import FPDF
import pandas as pd
from pathlib import Path
from datetime import datetime
import logging

from config import REPORTS_DIR, VIZ_DIR, REPORT_TITLE, REPORT_AUTHOR

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AuditReportGenerator(FPDF):
    """Custom PDF report generator for NYC Congestion Pricing Audit"""
    
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
        
    def header(self):
        """Page header"""
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, REPORT_TITLE, 0, 1, 'C')
        self.ln(5)
        
    def footer(self):
        """Page footer"""
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')
        
    def chapter_title(self, title: str):
        """Add chapter title"""
        self.set_font('Arial', 'B', 14)
        self.set_fill_color(200, 220, 255)
        self.cell(0, 10, title, 0, 1, 'L', 1)
        self.ln(4)
        
    def sanitize_text(self, text: str) -> str:
        """Sanitize text to remove incompatible characters"""
        replacements = {
            '•': '-',
            '–': '-',
            '—': '-',
            '"': '"',
            '"': '"',
            ''': "'",
            ''': "'"
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text.encode('latin-1', 'replace').decode('latin-1')

    def chapter_body(self, body: str):
        """Add chapter body text"""
        self.set_font('Arial', '', 11)
        self.multi_cell(0, 6, self.sanitize_text(body))
        self.ln()
        
    def add_metric_box(self, label: str, value: str, x_pos: float = None):
        """Add a metric box"""
        if x_pos:
            self.set_x(x_pos)
        
        self.set_fill_color(240, 240, 240)
        self.set_font('Arial', 'B', 10)
        self.cell(85, 8, self.sanitize_text(label), 1, 0, 'L', 1)
        self.set_font('Arial', '', 10)
        self.cell(0, 8, self.sanitize_text(value), 1, 1, 'L')


class ReportBuilder:
    """Builds the complete audit report"""
    
    def __init__(self):
        self.reports_dir = REPORTS_DIR
        self.viz_dir = VIZ_DIR
        
    def create_report(self, revenue_stats: dict, elasticity_results: dict,
                     ghost_summary: pd.DataFrame, top_leakage: pd.DataFrame,
                     q1_comparison: pd.DataFrame) -> str:
        """
        Create complete PDF audit report
        
        Args:
            revenue_stats: Revenue statistics dictionary
            elasticity_results: Rain elasticity results
            ghost_summary: Ghost trips summary
            top_leakage: Top leakage locations
            q1_comparison: Q1 volume comparison
            
        Returns:
            Path to generated PDF
        """
        logger.info("Generating audit report PDF...")
        
        pdf = AuditReportGenerator()
        pdf.add_page()
        
        # Title Page
        pdf.set_font('Arial', 'B', 24)
        pdf.ln(40)
        pdf.cell(0, 20, REPORT_TITLE, 0, 1, 'C')
        
        pdf.set_font('Arial', 'I', 14)
        pdf.cell(0, 10, f'Generated: {datetime.now().strftime("%B %d, %Y")}', 0, 1, 'C')
        pdf.cell(0, 10, f'Author: {REPORT_AUTHOR}', 0, 1, 'C')
        
        # Executive Summary
        pdf.add_page()
        pdf.chapter_title('EXECUTIVE SUMMARY')
        
        summary_text = (
            "This report presents a comprehensive audit of the NYC Manhattan Congestion "
            "Relief Zone Toll implemented on January 5, 2025. The analysis covers traffic "
            "flow patterns, driver economics, revenue generation, and potential fraud detection "
            "using Big Data analytics on NYC TLC Trip Record Data."
        )
        pdf.chapter_body(summary_text)
        
        # Key Findings Section
        pdf.chapter_title('KEY FINDINGS')
        
        # 1. Total Surcharge Revenue
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 8, '1. Total 2025 Surcharge Revenue', 0, 1)
        pdf.ln(2)
        
        total_revenue = revenue_stats.get('total_revenue', 0)
        trips_with_surcharge = revenue_stats.get('trips_with_surcharge', 0)
        avg_surcharge = revenue_stats.get('avg_surcharge', 0)
        
        pdf.add_metric_box('Total Revenue Collected:', f'${total_revenue:,.2f}')
        pdf.add_metric_box('Trips with Surcharge:', f'{trips_with_surcharge:,}')
        pdf.add_metric_box('Average Surcharge Amount:', f'${avg_surcharge:.2f}')
        pdf.ln(5)
        
        revenue_text = (
            f"The congestion pricing program generated ${total_revenue:,.2f} in surcharge "
            f"revenue from {trips_with_surcharge:,} trips in 2025. The average surcharge "
            f"per applicable trip was ${avg_surcharge:.2f}."
        )
        pdf.chapter_body(revenue_text)
        
        # 2. Rain Elasticity Score
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 8, '2. Rain Elasticity of Demand', 0, 1)
        pdf.ln(2)
        
        elasticity = elasticity_results.get('elasticity', 0)
        correlation = elasticity_results.get('correlation', 0)
        rain_impact = elasticity_results.get('rain_impact_percent', 0)
        
        pdf.add_metric_box('Elasticity Score:', f'{elasticity:.4f}')
        pdf.add_metric_box('Correlation Coefficient:', f'{correlation:.4f}')
        pdf.add_metric_box('Rain Impact on Trips:', f'{rain_impact:+.2f}%')
        pdf.ln(5)
        
        elasticity_text = (
            f"The rain elasticity analysis reveals a {abs(elasticity):.4f} elasticity score, "
            f"indicating that precipitation {'increases' if elasticity > 0 else 'decreases'} "
            f"taxi demand. On rainy days (>2.5mm precipitation), trip volumes change by "
            f"{rain_impact:+.2f}% compared to non-rainy days."
        )
        pdf.chapter_body(elasticity_text)
        
        # 3. Ghost Trips / Suspicious Vendors
        pdf.add_page()
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 8, '3. Top 5 Suspicious Vendors (Ghost Trips)', 0, 1)
        pdf.ln(2)
        
        # Normalize dataframe for easier access
        df = ghost_summary.copy()
        try:
            # Flatten MultiIndex Columns
            if isinstance(df.columns, pd.MultiIndex):
                # Join levels with underscore, ignoring empty levels
                new_cols = []
                for c in df.columns:
                    parts = [str(p) for p in c if p and "Unnamed" not in str(p)]
                    new_cols.append("_".join(parts))
                df.columns = new_cols
                
            # Reset Index if needed to make vendor_id a column
            if isinstance(df.index, pd.MultiIndex) or df.index.name == 'vendor_id':
                df = df.reset_index()
            elif 'vendor_id' not in df.columns and 'vendor_id' in df.index.names:
                df = df.reset_index()

            # Identify count and sum columns
            # Look for columns starting with fare_count, fare_sum or similar
            fare_count_col = next((c for c in df.columns if 'fare' in c and 'count' in c), None)
            fare_sum_col = next((c for c in df.columns if 'fare' in c and 'sum' in c), None)
            
            # Fallback if normalization failed to produce expected names
            if not fare_count_col and 'count' in df.columns: fare_count_col = 'count'
            if not fare_count_col and 'fare' in df.columns: fare_count_col = 'fare'
            
            if not fare_sum_col and 'sum' in df.columns: fare_sum_col = 'sum'
            
            if fare_count_col and 'vendor_id' in df.columns:
                # Get top 5 vendors
                vendor_ghost_counts = df.groupby('vendor_id')[fare_count_col].sum().sort_values(ascending=False).head(5)
                
                pdf.set_font('Arial', 'B', 10)
                pdf.cell(40, 8, 'Vendor ID', 1, 0, 'C', True)
                pdf.cell(60, 8, 'Ghost Trips', 1, 0, 'C', True)
                pdf.cell(0, 8, 'Total Fraudulent Fare', 1, 1, 'C', True)
                
                pdf.set_font('Arial', '', 10)
                for vendor_id, count in vendor_ghost_counts.items():
                    # Get sum for this vendor
                    total_fare = 0
                    if fare_sum_col:
                        vendor_data = df[df['vendor_id'] == vendor_id]
                        total_fare = vendor_data[fare_sum_col].sum()
                    
                    pdf.cell(40, 8, str(vendor_id), 1, 0, 'C')
                    pdf.cell(60, 8, f'{int(count):,}', 1, 0, 'C')
                    pdf.cell(0, 8, f'${total_fare:,.2f}', 1, 1, 'C')
            
                pdf.ln(5)
                
                total_ghost_trips = df[fare_count_col].sum()
            else:
                pdf.chapter_body("Could not parse vendor data due to schema mismatch.")
                total_ghost_trips = 0
                
        except Exception as e:
            logger.error(f"Error generating ghost trip table: {e}")
            pdf.chapter_body(f"Error generating table: {e}")
            total_ghost_trips = 0

        ghost_text = (
            f"The audit identified {total_ghost_trips:,} ghost trips across three categories: "
            f"Impossible Physics (>65 MPH), Teleporter (<1 min, >$20), and Stationary Rides "
            f"(0 distance, >$0 fare). The top 5 vendors account for the majority of suspicious activity."
        )
        pdf.chapter_body(ghost_text)
        
        # 4. Policy Recommendations
        pdf.chapter_title('4. POLICY RECOMMENDATIONS')
        
        recommendations = []
        
        # Recommendation based on compliance
        if top_leakage is not None and len(top_leakage) > 0:
            avg_compliance = top_leakage['compliance_rate'].mean()
            if avg_compliance < 80:
                recommendations.append(
                    f"- ENFORCEMENT: Compliance rate at top leakage locations is only "
                    f"{avg_compliance:.1f}%. Increase enforcement and automated detection "
                    f"for trips entering the congestion zone from these areas."
                )
        
        # Recommendation based on Q1 comparison
        if q1_comparison is not None and len(q1_comparison) > 0:
            total_decline = q1_comparison['percent_change'].mean()
            if total_decline < -10:
                recommendations.append(
                    f"- ECONOMIC IMPACT: Q1 2025 shows a {abs(total_decline):.1f}% decline "
                    f"in trips entering the zone. Consider economic relief programs for taxi "
                    f"drivers and monitor for mode shift to other transportation."
                )
        
        # Recommendation based on ghost trips
        if total_ghost_trips > 1000:
            recommendations.append(
                f"- FRAUD PREVENTION: {total_ghost_trips:,} ghost trips detected. Implement "
                f"real-time validation algorithms and audit high-risk vendors quarterly."
            )
        
        # Recommendation based on rain elasticity
        if abs(rain_impact) > 10:
            recommendations.append(
                f"- DYNAMIC PRICING: Rain increases demand by {abs(rain_impact):.1f}%. "
                f"Consider weather-based surge pricing or incentives for drivers during "
                f"inclement weather to improve service availability."
            )
        
        # Add general recommendation
        recommendations.append(
            "- DATA QUALITY: Continue monthly data audits and maintain ghost trip "
            "detection pipeline to ensure revenue integrity and fair enforcement."
        )
        
        for rec in recommendations:
            pdf.set_font('Arial', '', 11)
            pdf.multi_cell(0, 6, pdf.sanitize_text(rec))
            pdf.ln(3)
        
        # Methodology Section
        pdf.add_page()
        pdf.chapter_title('METHODOLOGY')
        
        methodology_text = (
            "This audit employed a Big Data pipeline using Dask for distributed processing "
            "of NYC TLC Trip Record Data (parquet format). The analysis covered:\n\n"
            "- Data Ingestion: Automated scraping and downloading of 2024-2025 Yellow and Green taxi data\n"
            "- Schema Standardization: Unified data model across taxi types and time periods\n"
            "- Ghost Trip Detection: Physics-based filters for impossible speeds, teleportation, and stationary rides\n"
            "- Geospatial Analysis: LocationID mapping to identify congestion zone boundaries\n"
            "- Weather Integration: Open-Meteo API for daily precipitation data\n"
            "- Statistical Analysis: Correlation, regression, and elasticity calculations\n\n"
            "All aggregations were performed in Dask before conversion to Pandas for visualization, "
            "ensuring scalability and reproducibility."
        )
        pdf.chapter_body(methodology_text)
        
        # Data Sources
        pdf.chapter_title('DATA SOURCES')
        
        sources_text = (
            "- NYC Taxi & Limousine Commission (TLC) Trip Record Data\n"
            "  https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page\n\n"
            "- Open-Meteo Historical Weather API\n"
            "  https://open-meteo.com/\n\n"
            "- NYC TLC Taxi Zone Lookup Table\n"
            "  https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip\n"
        )
        pdf.chapter_body(sources_text)
        
        # Add visualizations if available
        pdf.add_page()
        pdf.chapter_title('VISUALIZATIONS')
        
        # Check for visualization files
        viz_files = [
            ('q1_comparison.png', 'Q1 2024 vs 2025 Volume Comparison'),
            ('ghost_trips_summary.png', 'Ghost Trips Analysis'),
            ('velocity_heatmap_2024.png', 'Trip Velocity Heatmap 2024'),
            ('velocity_heatmap_2025.png', 'Trip Velocity Heatmap 2025')
        ]
        
        for viz_file, caption in viz_files:
            viz_path = self.viz_dir / viz_file
            if viz_path.exists():
                pdf.set_font('Arial', 'I', 10)
                pdf.cell(0, 6, caption, 0, 1, 'C')
                pdf.image(str(viz_path), x=10, w=190)
                pdf.ln(5)
        
        # Save PDF
        output_path = self.reports_dir / "audit_report.pdf"
        pdf.output(str(output_path))
        
        logger.info(f"Audit report saved to: {output_path}")
        return str(output_path)
    
    def create_summary_csv(self, revenue_stats: dict, elasticity_results: dict) -> str:
        """
        Create CSV summary of key metrics
        
        Args:
            revenue_stats: Revenue statistics
            elasticity_results: Elasticity results
            
        Returns:
            Path to CSV file
        """
        summary_data = {
            'Metric': [
                'Total Surcharge Revenue',
                'Trips with Surcharge',
                'Average Surcharge',
                'Rain Elasticity Score',
                'Rain Correlation',
                'Rain Impact on Trips (%)',
                'Wettest Month'
            ],
            'Value': [
                f"${revenue_stats.get('total_revenue', 0):,.2f}",
                f"{revenue_stats.get('trips_with_surcharge', 0):,}",
                f"${revenue_stats.get('avg_surcharge', 0):.2f}",
                f"{elasticity_results.get('elasticity', 0):.4f}",
                f"{elasticity_results.get('correlation', 0):.4f}",
                f"{elasticity_results.get('rain_impact_percent', 0):+.2f}",
                f"{elasticity_results.get('wettest_month', 0)}"
            ]
        }
        
        summary_df = pd.DataFrame(summary_data)
        output_path = self.reports_dir / "executive_summary.csv"
        summary_df.to_csv(output_path, index=False)
        
        logger.info(f"Executive summary CSV saved to: {output_path}")
        return str(output_path)


def main():
    """Main execution function"""
    logger.info("Report Generation Module")
    logger.info("This module requires analysis results to generate reports")


if __name__ == "__main__":
    main()

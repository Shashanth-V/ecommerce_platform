import os
import sys

# Ensure project root is in python search path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from src.config.config import app_settings
from src.database.connection import db_manager
from src.services.analytics_service import AnalyticsService

# Page configuration
st.set_page_config(
    page_title="E-Commerce Analytics Engine",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    .main {
        background-color: #0f111a;
        color: #ffffff;
    }
    
    /* Elegant Title Header with gradient */
    .title-container {
        padding: 1.5rem;
        background: linear-gradient(135deg, #1e1e30 0%, #111122 100%);
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        margin-bottom: 2rem;
        border-left: 5px solid #8a2be2;
    }
    
    .title-container h1 {
        margin: 0;
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(to right, #ffffff, #a855f7, #6366f1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .title-container p {
        margin: 0.5rem 0 0 0;
        color: #94a3b8;
        font-size: 1rem;
    }
    
    /* KPI Card styling with Glassmorphism */
    .kpi-card {
        background: rgba(30, 30, 50, 0.45);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(4px);
        transition: transform 0.3s ease, border-color 0.3s ease;
    }
    
    .kpi-card:hover {
        transform: translateY(-5px);
        border-color: rgba(138, 43, 226, 0.4);
    }
    
    .kpi-title {
        color: #94a3b8;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-bottom: 0.5rem;
    }
    
    .kpi-value {
        font-size: 1.8rem;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 0.25rem;
    }
    
    .kpi-value-highlighted {
        background: linear-gradient(135deg, #a855f7 0%, #6366f1 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .status-badge {
        display: inline-block;
        padding: 0.2rem 0.5rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .status-healthy {
        background-color: rgba(16, 185, 129, 0.2);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .status-offline {
        background-color: rgba(239, 68, 68, 0.2);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
</style>
""", unsafe_allow_html=True)

# API vs Direct DB Mode detection
API_BASE_URL = f"http://{app_settings.API_HOST}:{app_settings.API_PORT}"

@st.cache_data(ttl=60)
def fetch_analytics_data(endpoint: str):
    """Attempts to fetch from API, else queries database directly."""
    try:
        response = requests.get(f"{API_BASE_URL}/analytics/{endpoint}", timeout=2)
        if response.status_code == 200:
            return response.json(), "API"
    except Exception:
        pass

    # Database Fallback
    try:
        with db_manager.session_scope() as session:
            service = AnalyticsService(session)
            
            # Map dashboard endpoints to exact AnalyticsService methods
            method_mapper = {
                "kpis": "get_core_kpis",
                "monthly-revenue": "get_monthly_revenue_report",
                "regional-sales": "get_regional_sales",
                "top-products": "get_top_selling_products",
                "customer-retention": "get_customer_retention_metrics",
                "order-trends": "get_order_trends"
            }
            
            method_name = method_mapper.get(endpoint, f"get_{endpoint.replace('-', '_')}")
            method = getattr(service, method_name)
            
            if endpoint == "top-products":
                return method(limit=10), "DATABASE"
            return method(), "DATABASE"
    except Exception as e:
        st.error(f"Error fetching data for {endpoint}: {e}")
        return None, "FAILED"

# Dashboard Header
api_health_status = "offline"
health_badge_class = "status-offline"
health_text = "Offline (Local DB Engine)"

try:
    health_resp = requests.get(f"{API_BASE_URL}/", timeout=1)
    if health_resp.status_code == 200:
        api_health_status = "healthy"
        health_badge_class = "status-healthy"
        health_text = "Active (FastAPI Gateway)"
except Exception:
    pass

st.markdown(f"""
<div class="title-container">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <h1>E-Commerce ETL & Analytics Platform</h1>
        <div>
            <span class="status-badge {health_badge_class}">Gateway Status: {health_text}</span>
        </div>
    </div>
    <p>Production-style metrics, aggregation layers, and customer segment insights.</p>
</div>
""", unsafe_allow_html=True)

# Fetch Core KPIs
kpi_data, source = fetch_analytics_data("kpis")

if kpi_data:
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">💰 Total Revenue</div>
            <div class="kpi-value kpi-value-highlighted">${kpi_data['total_revenue_usd']:,.2f}</div>
            <div style="font-size: 0.8rem; color: #64748b;">Standardized in USD</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">🛒 Total Orders</div>
            <div class="kpi-value">{kpi_data['total_orders']:,}</div>
            <div style="font-size: 0.8rem; color: #64748b;">Historical transactions</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">👥 Active Customers</div>
            <div class="kpi-value">{kpi_data['active_customers']:,}</div>
            <div style="font-size: 0.8rem; color: #64748b;">Unique buyers</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">📈 Average Order Value</div>
            <div class="kpi-value">${kpi_data['average_order_value_usd']:,.2f}</div>
            <div style="font-size: 0.8rem; color: #64748b;">Per completed order</div>
        </div>
        """, unsafe_allow_html=True)
else:
    st.warning("⚠️ No data available. Make sure the ETL pipeline has been executed at least once.")

st.markdown("<br>", unsafe_allow_html=True)

# Tab Layout
tab_overview, tab_products, tab_customers, tab_explorer = st.tabs([
    "📈 Overview & Trends", "📦 Product Analytics", "👥 Customer Retention", "🔍 Transaction Explorer"
])

# Plotly theme configuration
plotly_template = "plotly_dark"
color_discrete_sequence = ["#a855f7", "#6366f1", "#10b981", "#f59e0b", "#ec4899"]

# ----------------- OVERVIEW TAB -----------------
with tab_overview:
    col_chart1, col_chart2 = st.columns([2, 1])
    
    with col_chart1:
        st.subheader("Daily Order & Revenue Trends")
        trends_data, _ = fetch_analytics_data("order-trends")
        if trends_data:
            df_trends = pd.DataFrame(trends_data)
            df_trends['date'] = pd.to_datetime(df_trends['date'])
            
            # Multi-axis trend chart
            fig_trends = go.Figure()
            fig_trends.add_trace(go.Scatter(
                x=df_trends['date'], y=df_trends['revenue'],
                name="Revenue (USD)", line=dict(color="#a855f7", width=3),
                yaxis="y1"
            ))
            fig_trends.add_trace(go.Bar(
                x=df_trends['date'], y=df_trends['order_count'],
                name="Orders Count", marker_color="rgba(99, 102, 241, 0.4)",
                yaxis="y2"
            ))
            
            fig_trends.update_layout(
                template=plotly_template,
                yaxis=dict(title=dict(text="Revenue (USD)", font=dict(color="#a855f7")), tickfont=dict(color="#a855f7")),
                yaxis2=dict(title=dict(text="Orders", font=dict(color="#6366f1")), tickfont=dict(color="#6366f1"), overlaying="y", side="right"),
                legend=dict(x=0.01, y=0.99),
                margin=dict(l=40, r=40, t=20, b=40),
                height=380
            )
            st.plotly_chart(fig_trends, use_container_width=True)
        else:
            st.info("No trend data found")

    with col_chart2:
        st.subheader("Regional Performance")
        regional_data, _ = fetch_analytics_data("regional-sales")
        if regional_data:
            df_regional = pd.DataFrame(regional_data)
            fig_reg = px.pie(
                df_regional, values="revenue", names="region",
                hole=0.4, color_discrete_sequence=color_discrete_sequence
            )
            fig_reg.update_layout(
                template=plotly_template,
                margin=dict(l=20, r=20, t=20, b=20),
                height=380,
                legend=dict(orientation="h", y=-0.1)
            )
            st.plotly_chart(fig_reg, use_container_width=True)

    # Monthly revenue charts
    st.subheader("Monthly Revenue Growth")
    monthly_data, _ = fetch_analytics_data("monthly-revenue")
    if monthly_data:
        df_monthly = pd.DataFrame(monthly_data)
        fig_mon = px.bar(
            df_monthly, x="year_month", y="revenue",
            text_auto=".2s", color="revenue", color_continuous_scale="RdPu"
        )
        fig_mon.update_layout(template=plotly_template, height=300, margin=dict(t=20, b=20))
        st.plotly_chart(fig_mon, use_container_width=True)

# ----------------- PRODUCT TAB -----------------
with tab_products:
    st.subheader("Product Performance Matrix")
    prods_data, _ = fetch_analytics_data("top-products")
    if prods_data:
        df_prods = pd.DataFrame(prods_data)
        
        col_p1, col_p2 = st.columns([3, 2])
        with col_p1:
            fig_prods = px.bar(
                df_prods, x="revenue", y="name", orientation="h",
                color="units_sold", hover_data=["sku", "category"],
                labels={"name": "Product Name", "revenue": "Total Revenue (USD)"},
                color_continuous_scale="Purples",
                title="Top Products by Generated Revenue"
            )
            fig_prods.update_layout(template=plotly_template, height=400)
            st.plotly_chart(fig_prods, use_container_width=True)
            
        with col_p2:
            st.markdown("#### Best-Selling Product Grid")
            st.dataframe(
                df_prods[["sku", "name", "category", "units_sold", "revenue"]].rename(columns={
                    "sku": "SKU", "name": "Name", "category": "Category",
                    "units_sold": "Quantity Sold", "revenue": "Revenue ($)"
                }),
                use_container_width=True,
                hide_index=True
            )
    else:
        st.info("No product analytics data found")

# ----------------- CUSTOMERS TAB -----------------
with tab_customers:
    col_c1, col_c2 = st.columns([1, 2])
    with col_c1:
        st.subheader("Retention Metrics")
        ret_data, _ = fetch_analytics_data("customer-retention")
        if ret_data:
            st.markdown(f"""
            <div style="padding: 1.5rem; background: rgba(30,30,50,0.3); border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);">
                <h4 style="margin-top:0;">Cohort Highlights</h4>
                <p><b>Total Customers:</b> {ret_data['total_customers']}</p>
                <p><b>Repeat Customers:</b> {ret_data['repeat_customers']}</p>
                <hr style="border-color: rgba(255,255,255,0.1);"/>
                <div style="text-align:center;">
                    <div style="font-size: 2.5rem; font-weight:800; color:#10b981;">{ret_data['retention_rate_pct']}%</div>
                    <div style="font-size: 0.85rem; color:#94a3b8; text-transform:uppercase;">Loyalty / Repeat Rate</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("No customer retention data")

    with col_c2:
        st.subheader("Cohort Analysis Context")
        st.markdown("""
        * **Retention Rate Definition**: The percentage of unique customers who have made **two or more distinct purchases** historically.
        * **High Retention Insights**: Higher repeat-purchase rates indicate strong product satisfaction, robust brand loyalty, and recurring sales predictability.
        * **Next Steps**: Target low-retention regions (revealed in the Overview tab) with region-specific promotional campaigns to bolster repeat customer cohorts.
        """)

# ----------------- EXPLORER TAB -----------------
with tab_explorer:
    st.subheader("Transaction & Customer Database Search")
    
    # Live Search filters
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        status_filter = st.selectbox("Filter by Status", ["All", "COMPLETED", "PENDING", "CANCELLED"])
    with col_f2:
        cust_search = st.text_input("Filter by Customer UUID", placeholder="e.g. CUST-001")
        
    try:
        # Load orders with query filters
        with db_manager.session_scope() as session:
            service = AnalyticsService(session)
            query = session.query(
                Order.order_uuid,
                Customer.customer_uuid,
                Customer.name.label("customer_name"),
                Order.order_date,
                Order.total_amount,
                Order.currency,
                Order.status
            ).join(Customer, Customer.id == Order.customer_id)
            
            if status_filter != "All":
                query = query.filter(Order.status == status_filter)
            if cust_search.strip():
                query = query.filter(Customer.customer_uuid == cust_search.strip())
                
            orders_list = query.order_by(Order.order_date.desc()).limit(100).all()
            
            if orders_list:
                df_orders = pd.DataFrame([
                    {
                        "Order UUID": o.order_uuid,
                        "Customer UUID": o.customer_uuid,
                        "Customer Name": o.customer_name,
                        "Order Date": o.order_date.strftime("%Y-%m-%d %H:%M:%S"),
                        "Total (USD)": f"${o.total_amount:,.2f}",
                        "Original Currency": o.currency,
                        "Status": o.status
                    }
                    for o in orders_list
                ])
                st.dataframe(df_orders, use_container_width=True, hide_index=True)
            else:
                st.info("No matching transactions found.")
    except Exception as e:
        st.error(f"Error loading search grid: {e}")

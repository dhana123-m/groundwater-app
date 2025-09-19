import streamlit as st
import pandas as pd
import joblib
from datetime import datetime, date
import time
import plotly.express as px
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet

# --- Page Config ---
st.set_page_config(
    page_title="GROUNDWATER RESOURCE EVALUATION",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Helpers ---
@st.cache_data
def load_data(path="data/groundwater_data.csv"):
    df = pd.read_csv(path)
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
    return df

@st.cache_data
def load_models(path="all_borewells_models.pkl"):
    try:
        return joblib.load(path)
    except Exception:
        return {}

def get_date_list(df):
    if "Date" in df.columns:
        dates = sorted(df["Date"].dropna().unique())
        return dates
    return []

# --- Load data & models ---
with st.spinner("Loading dataset & models..."):
    df = load_data()
    models = load_models()

if df.empty:
    st.error("Dataset not found or empty. Place 'data/groundwater_data.csv' in the app folder.")

# Prepare borewell list and columns
borewells = sorted(df["Borewell_NAME"].unique()) if "Borewell_NAME" in df.columns else []
measurement_cols = [c for c in ["Water_Level_m", "Temperature_C", "Rainfall_mm", "pH", "Dissolved_Oxygen_mg_L"] if c in df.columns]

# --- Sidebar / Navigation ---
st.sidebar.title("💧 Groundwater System")

# Borewell selector at the top of navigation
selected_borewell = st.sidebar.selectbox("Select Borewell", borewells, index=borewells.index("A") if "A" in borewells else 0)

page = st.sidebar.radio("Navigation", ["Dashboard", "Forecast", "Map", "Alerts", "Settings"], index=0)

# --- Top Bar Header ---
st.markdown("# GROUNDWATER RESOURCE EVALUATION USING DWLR DATA")

unique_dates = get_date_list(df)
if unique_dates:
    idx = int(time.time() // 30) % len(unique_dates)
    rotating_date = unique_dates[idx]
    st.markdown(f"### Date: {rotating_date.strftime('%Y-%m-%d')}")
else:
    rotating_date = date.today()
    st.markdown(f"### Date: {rotating_date.strftime('%Y-%m-%d')}")

# --- Custom CSS for animated metric boxes ---
st.markdown("""
    <style>
    .metric-box {
        background-color: #1f77b4; /* Dashboard color */
        padding: 15px;
        border-radius: 12px;
        text-align: center;
        color: white;
        box-shadow: 0px 4px 12px rgba(0,0,0,0.2);
        transition: transform 0.3s ease-in-out;
    }
    .metric-box:hover {
        transform: scale(1.05);
        box-shadow: 0px 6px 16px rgba(0,0,0,0.3);
    }
    </style>
""", unsafe_allow_html=True)

# -------------------- DASHBOARD --------------------
if page == "Dashboard":
    st.subheader("📊 Dashboard")

    if not selected_borewell:
        st.warning("No borewells found in the dataset.")
    else:
        bw_df = df[df["Borewell_NAME"] == selected_borewell].copy()
        bw_df["Date"] = pd.to_datetime(bw_df["Date"], errors="coerce")
        bw_df = bw_df.sort_values("Date")

        # Latest day for metrics
        day_df = bw_df[bw_df["Date"] == rotating_date]
        if day_df.empty:
            rotating_datetime = datetime.combine(rotating_date, datetime.min.time())
            day_df = bw_df[bw_df["Date"] <= rotating_datetime]
            if not day_df.empty:
                latest_date = day_df["Date"].max()
                day_df = day_df[day_df["Date"] == latest_date]

        if day_df.empty:
            st.info("No data available for this borewell on or before the shown date.")
        else:
            latest = day_df.iloc[-1]

            # Animated metric boxes (color updated)
            col1, col2, col3, col4, col5 = st.columns(5)
            if "Water_Level_m" in day_df.columns:
                col1.markdown(f"<div class='metric-box'>💦 <br>Water Level (m)<br><b>{latest['Water_Level_m']:.2f}</b></div>", unsafe_allow_html=True)
            if "Temperature_C" in day_df.columns:
                col2.markdown(f"<div class='metric-box'>🌡 <br>Temperature (°C)<br><b>{latest['Temperature_C']:.2f}</b></div>", unsafe_allow_html=True)
            if "Rainfall_mm" in day_df.columns:
                col3.markdown(f"<div class='metric-box'>🌧 <br>Rainfall (mm)<br><b>{latest['Rainfall_mm']:.2f}</b></div>", unsafe_allow_html=True)
            if "pH" in day_df.columns:
                col4.markdown(f"<div class='metric-box'>🧪 <br>pH<br><b>{latest['pH']:.2f}</b></div>", unsafe_allow_html=True)
            if "Dissolved_Oxygen_mg_L" in day_df.columns:
                col5.markdown(f"<div class='metric-box'>🫁 <br>DO (mg/L)<br><b>{latest['Dissolved_Oxygen_mg_L']:.2f}</b></div>", unsafe_allow_html=True)

            # Last 30 days for graphs
            recent = bw_df[bw_df["Date"] >= (bw_df["Date"].max() - pd.Timedelta(days=30))]

            # Water Level (line)
            if "Water_Level_m" in recent.columns:
                fig = px.line(recent, x="Date", y="Water_Level_m",
                              title="💦 Water Level (Last 30 days)",
                              markers=True, color_discrete_sequence=["blue"])
                st.plotly_chart(fig, use_container_width=True)

            # Temperature (line, red)
            if "Temperature_C" in recent.columns:
                fig = px.line(recent, x="Date", y="Temperature_C",
                              title="🌡 Temperature (Last 30 days)",
                              markers=True, color_discrete_sequence=["red"])
                st.plotly_chart(fig, use_container_width=True)

            # Rainfall (bar)
            if "Rainfall_mm" in recent.columns:
                fig = px.bar(recent, x="Date", y="Rainfall_mm",
                             title="🌧 Rainfall (Last 30 days)",
                             color_discrete_sequence=["lightblue"])
                st.plotly_chart(fig, use_container_width=True)

            # pH (line, orange)
            if "pH" in recent.columns:
                fig = px.line(recent, x="Date", y="pH",
                              title="🧪 pH (Last 30 days)",
                              markers=True, color_discrete_sequence=["orange"])
                st.plotly_chart(fig, use_container_width=True)

            # Dissolved Oxygen (line, purple)
            if "Dissolved_Oxygen_mg_L" in recent.columns:
                fig = px.line(recent, x="Date", y="Dissolved_Oxygen_mg_L",
                              title="🫁 Dissolved Oxygen (Last 30 days)",
                              markers=True, color_discrete_sequence=["purple"])
                st.plotly_chart(fig, use_container_width=True)

# -------------------- FORECAST --------------------
elif page == "Forecast":
    st.subheader("🔮 Forecast")
    forecast_days = st.selectbox("Forecast horizon (days)", [7, 14], index=1)
    run = st.button("📡 Generate Forecast")

    if run:
        if selected_borewell not in models:
            st.error("No trained model found for this borewell.")
        else:
            start = datetime.combine(get_date_list(df)[-1], datetime.min.time()) if get_date_list(df) else datetime.today()
            future_dates = pd.date_range(start=start, periods=forecast_days + 1, inclusive='right')
            forecast_df = pd.DataFrame({"Date": future_dates})

            if "Water_Level_m" in measurement_cols and "Water_Level_m" in models[selected_borewell]:
                model = models[selected_borewell]["Water_Level_m"]
                try:
                    pred = model.predict(pd.DataFrame({"ds": future_dates}))
                    forecast_df["Water_Level_m"] = pred["yhat"].values
                except Exception as e:
                    st.error(f"Model prediction failed: {e}")

            if "Water_Level_m" in forecast_df:
                figf = px.line(forecast_df, x="Date", y="Water_Level_m", title=f"{selected_borewell} - {forecast_days}-day Forecast", markers=True, color_discrete_sequence=["blue"])
                st.plotly_chart(figf, use_container_width=True)

# -------------------- MAP --------------------
elif page == "Map":
    st.subheader("🗺 Borewell Map (interactive)")
    try:
        import folium
        from streamlit_folium import st_folium
    except Exception:
        st.warning("Please install folium & streamlit-folium to use the map")
        st.stop()

    if "Latitude" in df.columns and "Longitude" in df.columns:
        bw_df = df[df["Borewell_NAME"] == selected_borewell]
        center = [bw_df["Latitude"].mean(), bw_df["Longitude"].mean()]
        m = folium.Map(location=center, zoom_start=10, tiles="CartoDB positron")

        for _, row in bw_df.iterrows():
            popup = folium.Popup(html=f"<b>{row['Borewell_NAME']}</b><br>Date: {row['Date']}<br>Water Level: {row.get('Water_Level_m', 'N/A')} m", max_width=300)
            marker = folium.CircleMarker(location=[row['Latitude'], row['Longitude']], radius=6, color="blue", fill=True, fill_opacity=0.8, popup=popup)
            marker.add_to(m)

        st_folium(m, width=1000, height=600)
    else:
        st.warning("Dataset missing Latitude/Longitude columns")

# -------------------- ALERTS --------------------
elif page == "Alerts":
    st.subheader("🚨 Alerts")
    if "Water_Level_m" not in df.columns:
        st.warning("No Water_Level_m column found.")
    else:
        threshold = st.slider("Low water level threshold (m)", min_value=0.0, max_value=20.0, value=5.0, step=0.5)
        bw_df = df[df["Borewell_NAME"] == selected_borewell]
        low_df = bw_df[bw_df["Water_Level_m"] < threshold]

        if low_df.empty:
            st.success("✅ No alerts! Borewell is above the threshold.")
        else:
            st.error(f"⚠ {len(low_df)} records found with water level below {threshold} m")
            st.dataframe(low_df[["Date", "Borewell_NAME", "Water_Level_m"]])
            fig_alert = px.line(low_df, x="Date", y="Water_Level_m", title="Low Water Level Alerts", color_discrete_sequence=["red"])
            st.plotly_chart(fig_alert, use_container_width=True)

# -------------------- SETTINGS --------------------
elif page == "Settings":
    st.subheader("⚙ Settings")
    st.markdown("Download a snapshot of the dataset up to a selected date as PDF.")

    dates = get_date_list(df)
    if dates:
        max_date = max(dates)
        sel_date = st.date_input("Select end date for download", value=max_date, min_value=min(dates), max_value=max(dates))

        if st.button("📥 Prepare PDF"):
            filtered = df[(df["Date"] <= sel_date) & (df["Borewell_NAME"] == selected_borewell)]
            file_name = f"{selected_borewell}upto{sel_date}.pdf"

            styles = getSampleStyleSheet()
            doc = SimpleDocTemplate(file_name, pagesize=A4)
            elements = [Paragraph(f"Groundwater Data for Borewell {selected_borewell} upto {sel_date}", styles['Title'])]

            table_data = [filtered.columns.tolist()] + filtered.astype(str).values.tolist()
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
            ]))
            elements.append(table)
            doc.build(elements)

            with open(file_name, "rb") as f:
                st.download_button("⬇ Download PDF", f, file_name=file_name, mime="application/pdf")
    else:
        st.info("No date column available to select.")

# Footer
st.markdown("---")
st.caption("Made with ❤ — Groundwater Resource Evaluation using DWLR data")
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud, STOPWORDS
import matplotlib.pyplot as plt
import re
import os

# 1. Page Configuration & Styling
st.set_page_config(
    page_title="Digital Payment Adoption Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS to inject the premium banking warm-beige and navy colorway
st.markdown("""
<style>
    .stApp {
        background-color: #F7F5F0;
        color: #213448;
    }
    h1, h2, h3 {
        color: #213448 !important;
        font-family: 'Georgia', serif;
        font-weight: 700;
    }
    .metric-card {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        border-left: 5px solid #213448;
        text-align: center;
    }
    .metric-value {
        font-size: 28px;
        font-weight: bold;
        color: #CE7F20;
    }
    .metric-label {
        font-size: 14px;
        color: #547792;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
</style>
""", unsafe_allow_html=True)

# Color definitions for Plotly charts
navy = "#213448"
steel_blue = "#547792"
light_blue = "#94B4C1"
warm_beige = "#EAE0CF"
burnt_orange = "#CE7F20"

# 2. Cache Data Loading with Priority Paths
@st.cache_data
def load_data():
    paths = [
        'DigitalPaymentAdoption_Cleaned.xlsx',
        '/content/DigitalPaymentAdoption_Cleaned.xlsx',
        '/content/drive/MyDrive/Onlinebanking/DigitalPaymentAdoption_Cleaned.xlsx'
    ]
    for path in paths:
        if os.path.exists(path):
            try:
                return pd.read_excel(path)
            except Exception:
                continue
    return None

df = load_data()

if df is None:
    st.title("🏦 Digital Payment Adoption Research Portal")
    st.error("❌ Could not find DigitalPaymentAdoption_Cleaned.xlsx in standard paths.")
    uploaded_file = st.file_uploader("Please upload the Excel file manually:", type=["xlsx"])
    if uploaded_file is not None:
        df = pd.read_excel(uploaded_file)
    else:
        st.stop()

# Identify exact column locations dynamically
demographic_cols = [c for c in df.columns if any(x in c.lower() for x in ['age', 'gender', 'university', 'study level', 'income', 'allowance'])][:5]
usage_cols = [c for c in df.columns if any(x in c.lower() for x in ['use digital', 'payment services', 'frequently', 'purposes', 'spend'])]
attitude_cols = [c for c in df.columns if any(x in c.lower() for x in ['convenient', 'easy to', 'save time', 'confident', 'worry', 'trust', 'safely', 'influence', 'internet', 'charges', 'continue', 'prefer'])]
feedback_cols = [c for c in df.columns if any(x in c.lower() for x in ['challenges', 'improvements', 'comments', 'suggestions'])]

# 3. Sidebar Filtering
st.sidebar.image("https://images.unsplash.com/photo-1559526324-4b87b5e36e44?auto=format&fit=crop&w=100&q=80", width=80)
st.sidebar.markdown("### **Research Filters**")

all_unis = ["All"] + list(df[demographic_cols[2]].dropna().unique())
selected_uni = st.sidebar.selectbox("🏫 University:", all_unis)

all_genders = ["All"] + list(df[demographic_cols[1]].dropna().unique())
selected_gender = st.sidebar.selectbox("👥 Gender:", all_genders)

# Filter dynamic dataset
filtered_df = df.copy()
if selected_uni != "All":
    filtered_df = filtered_df[filtered_df[demographic_cols[2]] == selected_uni]
if selected_gender != "All":
    filtered_df = filtered_df[filtered_df[demographic_cols[1]] == selected_gender]

# 4. Portal Layout
st.title("🏦 Digital Payment Adoption Research Portal")
st.markdown("**Interactive Executive Dashboard**")

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Overview Metrics",
    "🎓 Demographics Profile",
    "💳 Usage Behaviour",
    "🧠 Perception Mapping"
])

# TAB 1: OVERVIEW METRICS
with tab1:
    st.markdown("### KPI Scorecard")
    m1, m2, m3 = st.columns(3)
    
    total_responses = len(filtered_df)
    yes_count = filtered_df[usage_cols[0]].astype(str).str.strip().str.lower().eq('yes').sum() if total_responses > 0 else 0
    adoption_rate = (yes_count / total_responses * 100) if total_responses > 0 else 0.0
    
    with m1:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Survey Respondents</div><div class="metric-value">{total_responses:,}</div></div>', unsafe_allow_html=True)
    with m2:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Overall Adoption Rate</div><div class="metric-value">{adoption_rate:.1f}%</div></div>', unsafe_allow_html=True)
    with m3:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Total Clean Columns</div><div class="metric-value">{len(df.columns)}</div></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    fig_adopt = px.bar(filtered_df[usage_cols[0]].value_counts().reset_index(), x='count', y=usage_cols[0], orientation='h', color=usage_cols[0], color_discrete_sequence=[navy, burnt_orange], title="Adoption Profile (Yes/No)")
    st.plotly_chart(fig_adopt, use_container_width=True)

# TAB 2: DEMOGRAPHICS
with tab2:
    st.markdown("### Demographics & Segmentation Overview")
    c1, c2 = st.columns(2)
    with c1:
        fig_age = px.histogram(filtered_df, x=demographic_cols[0], color_discrete_sequence=[steel_blue], title="Age Group Counts")
        st.plotly_chart(fig_age, use_container_width=True)
    with c2:
        fig_gender = px.histogram(filtered_df, x=demographic_cols[1], color_discrete_sequence=[light_blue], title="Gender Profiles")
        st.plotly_chart(fig_gender, use_container_width=True)

# TAB 3: USAGE BEHAVIOUR
with tab3:
    st.markdown("### Payment Ecosystem Breakdown")
    services_series = filtered_df[usage_cols[1]].dropna().astype(str).str.split(r'[,;|]').explode().str.strip()
    services_series = services_series[(services_series != "") & (services_series.str.lower() != 'unknown')]
    if not services_series.empty:
        counts = services_series.value_counts().reset_index()
        counts.columns = ["Service", "Responses"]
        fig_tree = px.treemap(counts, path=["Service"], values="Responses", color="Responses", color_continuous_scale="Teal", title="Ecosystem Treemap")
        st.plotly_chart(fig_tree, use_container_width=True)
    else:
        st.warning("No service options matched criteria.")

# TAB 4: PERCEPTION MAPPING (LIKERT)
with tab4:
    st.markdown("### Attitude Divergence Metrics")
    likert_map = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "neither agree nor disagree": 3, "agree": 4, "strongly agree": 5}
    def parse_likert(val):
        if pd.isna(val): return np.nan
        s = str(val).strip().lower()
        for k, v in likert_map.items():
            if k in s: return v
        match = re.match(r'^\s*([1-5])', s)
        return int(match.group(1)) if match else np.nan

    likert_data = pd.DataFrame(index=filtered_df.index)
    for col in attitude_cols:
        likert_data[col] = filtered_df[col].apply(parse_likert)
    
    scores = likert_data.mean().round(2).reset_index()
    scores.columns = ["Survey Question Statement", "Average Scale Score"]
    st.dataframe(scores, use_container_width=True)

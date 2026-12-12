import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud, STOPWORDS
import matplotlib.pyplot as plt
import re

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
        color: #2CE7F20;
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

# 2. Optimized Cache Data Loading
@st.cache_data
def load_data():
    # Attempt to load newly cleaned and standardized dataset
    paths = [
        '/content/drive/MyDrive/Onlinebanking/DigitalPaymentAdoption_Cleaned.xlsx',
        '/content/drive/MyDrive/Onlinebanking/cleaned_data.csv',
        'DigitalPaymentAdoption_Cleaned.xlsx'
    ]
    for path in paths:
        try:
            if path.endswith('.xlsx'):
                return pd.read_excel(path)
            else:
                return pd.read_csv(path)
        except Exception:
            continue
    return None

df = load_data()

if df is None:
    st.title("🏦 Digital Payment Adoption Research Portal")
    st.info("💡 **No dataset detected in standard paths.** Please upload your cleaned survey data to begin.")
    uploaded_file = st.file_uploader("Upload 'DigitalPaymentAdoption_Cleaned.xlsx' or 'cleaned_data.csv' here:", type=["xlsx", "csv"])
    if uploaded_file is not None:
        if uploaded_file.name.endswith('.xlsx'):
            df = pd.read_excel(uploaded_file)
        else:
            df = pd.read_csv(uploaded_file)
    else:
        st.stop()

# Standardized columns identifying dictionary
demographic_cols = [c for c in df.columns if any(x in c.lower() for x in ['age', 'gender', 'university', 'study level', 'income', 'allowance'])][:5]
usage_cols = [c for c in df.columns if any(x in c.lower() for x in ['use digital', 'payment services', 'frequently', 'purposes', 'spend'])]
attitude_cols = [c for c in df.columns if any(x in c.lower() for x in ['convenient', 'easy to', 'save time', 'confident', 'worry', 'trust', 'safely', 'influence', 'internet', 'charges', 'continue', 'prefer'])]
feedback_cols = [c for c in df.columns if any(x in c.lower() for x in ['challenges', 'improvements', 'comments', 'suggestions'])]

# 3. Sidebar Filtering Implementation
st.sidebar.image("https://images.unsplash.com/photo-1559526324-4b87b5e36e44?auto=format&fit=crop&w=100&q=80", width=80)
st.sidebar.markdown(f"### **Research Filters**")

# Add "All" options for filters to maintain analytical flexibility
all_unis = ["All"] + list(df[demographic_cols[2]].dropna().unique())
selected_uni = st.sidebar.selectbox("🏫 University:", all_unis)

all_genders = ["All"] + list(df[demographic_cols[1]].dropna().unique())
selected_gender = st.sidebar.selectbox("👥 Gender:", all_genders)

all_levels = ["All"] + list(df[demographic_cols[3]].dropna().unique())
selected_level = st.sidebar.selectbox("🎓 Current Study Level:", all_levels)

# Reset Filters Option
if st.sidebar.button("🔄 Reset All Filters"):
    st.rerun()

# Filter DataFrame based on user selections
filtered_df = df.copy()
if selected_uni != "All":
    filtered_df = filtered_df[filtered_df[demographic_cols[2]] == selected_uni]
if selected_gender != "All":
    filtered_df = filtered_df[filtered_df[demographic_cols[1]] == selected_gender]
if selected_level != "All":
    filtered_df = filtered_df[filtered_df[demographic_cols[3]] == selected_level]

# 4. Primary Research Portal Layout
st.title("🏦 Digital Payment Adoption Survey Dashboard")
st.markdown("**Academic Research Analytical Portal** | Synthetic Survey Baseline (N=2,500 students)")

# Main Dashboard Section Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Overview Metrics", 
    "🎓 Demographic Profile", 
    "💳 Payment Behaviour", 
    "🧠 Research Insights", 
    "🔍 Clean Data Explorer"
])

# SECTION A: OVERVIEW
with tab1:
    st.markdown("### Key Performance Indicators (KPIs)")
    
    # Layout Metrics Row
    m1, m2, m3, m4 = st.columns(4)
    
    total_n = len(filtered_df)
    # Clean and resolve adoption percentages dynamically
    yes_count = filtered_df[usage_cols[0]].astype(str).str.strip().str.lower().eq('yes').sum() if len(filtered_df) > 0 else 0
    adopt_rate = (yes_count / total_n * 100) if total_n > 0 else 0.0
    
    freq_col = usage_cols[2]
    top_freq = filtered_df[freq_col].mode().iloc[0] if len(filtered_df) > 0 and not filtered_df[freq_col].empty else "N/A"
    
    age_col = demographic_cols[0]
    top_age = filtered_df[age_col].mode().iloc[0] if len(filtered_df) > 0 and not filtered_df[age_col].empty else "N/A"

    with m1:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Survey Sample Size</div><div class="metric-value">{total_n:,}</div></div>', unsafe_allow_html=True)
    with m2:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Digital Adoption Rate</div><div class="metric-value">{adopt_rate:.1f}%</div></div>', unsafe_allow_html=True)
    with m3:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Top Usage Frequency</div><div class="metric-value">{top_freq}</div></div>', unsafe_allow_html=True)
    with m4:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Dominant Age Group</div><div class="metric-value">{top_age}</div></div>', unsafe_allow_html=True)

    st.markdown("---")
    
    # Adoption Visual Block (Waffle Chart Alternative / Adoption Proportion Bar)
    st.markdown("#### Adoption Proportion Profile")
    adopt_summary = filtered_df[usage_cols[0]].value_counts().reset_index()
    adopt_summary.columns = ['Status', 'Responses']
    fig_adopt_bar = px.bar(
        adopt_summary, x='Responses', y='Status', orientation='h',
        color='Status', color_discrete_map={'Yes': navy, 'No': burnt_orange},
        title="Digital Payment Adoption Rate Profile"
    )
    st.plotly_chart(fig_adopt_bar, use_container_width=True)

# SECTION B: RESPONDENT DEMOGRAPHICS
with tab2:
    st.markdown("### Demographic & Academic Profiles")
    c1, c2 = st.columns(2)
    
    with c1:
        fig_age = px.histogram(
            filtered_df, x=demographic_cols[0], 
            color_discrete_sequence=[steel_blue], title="Age Group Distribution Plot"
        ).update_layout(template="plotly_white")
        st.plotly_chart(fig_age, use_container_width=True)
        
    with c2:
        fig_level = px.histogram(
            filtered_df, x=demographic_cols[3],
            color_discrete_sequence=[light_blue], title="Academic Year Distribution Plot"
        ).update_layout(template="plotly_white")
        st.plotly_chart(fig_level, use_container_width=True)

    # University Distribution
    st.markdown("#### University Representations")
    uni_counts = filtered_df[demographic_cols[2]].value_counts().reset_index().head(15)
    uni_counts.columns = ['University', 'Count']
    fig_uni = px.bar(
        uni_counts, y='University', x='Count', orientation='h',
        color='Count', color_continuous_scale="Blues",
        title="Top 15 Represented Universities (Cleaned & Standardized)"
    ).update_layout(yaxis=dict(autorange="reversed"), template="plotly_white")
    st.plotly_chart(fig_uni, use_container_width=True)

# SECTION C: PAYMENT BEHAVIOUR
with tab3:
    st.markdown("### Consumer Payment Behavior & Ecosystem Mapping")
    
    # Dynamic Sankey Flow
    st.markdown("#### Catagorical Adoption Path (Sankey Flow Chart)")
    flow_data = filtered_df[[demographic_cols[0], usage_cols[0], usage_cols[2]]].copy().dropna()
    if not flow_data.empty:
        flow_data = flow_data.astype(str)
        age_nodes = ["Age: " + x for x in flow_data[demographic_cols[0]].unique()]
        adopt_nodes = ["Adoption: " + x for x in flow_data[usage_cols[0]].unique()]
        freq_nodes = ["Frequency: " + x for x in flow_data[usage_cols[2]].unique()]
        
        labels = age_nodes + adopt_nodes + freq_nodes
        node_map = {n: i for i, n in enumerate(labels)}
        
        source, target, value = [], [], []
        for _, row in flow_data.groupby([demographic_cols[0], usage_cols[0]]).size().reset_index(name='C').iterrows():
            source.append(node_map["Age: " + row[demographic_cols[0]]])
            target.append(node_map["Adoption: " + row[usage_cols[0]]])
            value.append(row['C'])
        for _, row in flow_data.groupby([usage_cols[0], usage_cols[2]]).size().reset_index(name='C').iterrows():
            source.append(node_map["Adoption: " + row[usage_cols[0]]])
            target.append(node_map["Frequency: " + row[usage_cols[2]]])
            value.append(row['C'])
            
        fig_sankey = go.Figure(go.Sankey(
            node=dict(pad=15, thickness=20, label=labels, color=navy),
            link=dict(source=source, target=target, value=value, color=light_blue)
        )).update_layout(height=450, template="plotly_white")
        st.plotly_chart(fig_sankey, use_container_width=True)
    else:
        st.warning("No flow mapping possible for the current filter subset.")

    # Spend and Service Mapping via Treemaps
    st.markdown("#### Digital Payment Service Usage Distribution (Multi-Select Ecosystem)")
    service_series = filtered_df[usage_cols[1]].dropna().astype(str).str.split(r'[,;|]').explode().str.strip()
    service_series = service_series[(service_series != "") & (service_series.str.lower() != 'unknown')]
    if not service_series.empty:
        service_counts = service_series.value_counts().reset_index()
        service_counts.columns = ["Service", "Mentions"]
        fig_tree = px.treemap(
            service_counts, path=["Service"], values="Mentions", 
            color="Mentions", color_continuous_scale="Teal"
        )
        st.plotly_chart(fig_tree, use_container_width=True)
    else:
        st.warning("No payment service feedback found in the current selection.")

# SECTION D: RESEARCH INSIGHTS (ATTITUDE ANALYSIS)
with tab4:
    st.markdown("### Student Perception Metrics & Attitudinal Modeling")
    
    # Safely Build & Display Likert Convergences
    likert_map = {
        "strongly disagree": 1, "disagree": 2, "neutral": 3, 
        "neither agree nor disagree": 3, "agree": 4, "strongly agree": 5
    }
    def parse_lik_response(val):
        if pd.isna(val): return np.nan
        s = str(val).strip().lower()
        for l, sc in likert_map.items():
            if l in s: return sc
        match = re.match(r'^
*([1-5])', s)
        return int(match.group(1)) if match else np.nan

    likert_converted = pd.DataFrame(index=filtered_df.index)
    for col in attitude_cols:
        likert_converted[col] = filtered_df[col].apply(parse_lik_response)
        
    st.markdown("#### Diverging Likert Chart Analysis (Perception Statements)")
    labels_mapping = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}
    color_palette = {1: "#B94B4B", 2: "#E59B83", 3: "#D5D5D5", 4: "#75B9A4", 5: "#237A65"}
    
    fig_likert = go.Figure()
    for score in range(1, 6):
        percentages = []
        for col in attitude_cols:
            counts = likert_converted[col].value_counts()
            tot = likert_converted[col].notna().sum()
            pct = (counts.get(score, 0) / tot * 100) if tot else 0.0
            if score in [1, 2]:
                pct *= -1
            percentages.append(pct)
            
        fig_likert.add_trace(go.Bar(
            name=labels_mapping[score], y=[c.split(". ")[-1] for c in attitude_cols], x=percentages, orientation='h',
            marker_color=color_palette[score], hovertemplate="%{y}<br>%{x:.1f}%<extra></extra>"
        ))
        
    fig_likert.update_layout(barmode="relative", xaxis_title="Disagreement (-) vs. Agreement (+)", template="plotly_white", height=550)
    fig_likert.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_likert, use_container_width=True)
    
    # Correlation Matrix Plot
    st.markdown("#### Pearson Attitude Matrix (Correlations Map)")
    corr_matrix = likert_converted.corr()
    if not corr_matrix.empty:
        fig_heat = px.imshow(
            corr_matrix, text_auto=".2f", color_continuous_scale="RdBu", range_color=[-1, 1],
            labels=dict(color="Pearson r"), title="Linear Correlation of Attitude Scores"
        )
        st.plotly_chart(fig_heat, use_container_width=True)
    else:
        st.warning("Insufficient numerical items selected to perform correlation checks.")

# SECTION E: SEARCHABLE CLEAN DATA EXPLORER
with tab5:
    st.markdown("### Research Data Explorer & Export Matrix")
    st.markdown(f"Showing {len(filtered_df):,} out of {len(df):,} survey responses.")
    
    st.dataframe(filtered_df.head(250))
    
    # Allow direct academic CSV exports
    csv_data = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Filtered Survey Data as CSV",
        data=csv_data,
        file_name='Filtered_DigitalPayment_Data.csv',
        mime='text/csv'
    )

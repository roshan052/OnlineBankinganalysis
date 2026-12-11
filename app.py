import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud, STOPWORDS
import matplotlib.pyplot as plt
import re
import os

# Configure page styling and title
st.set_page_config(
    page_title="Digital Payment Adoption Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Main App Header
st.title("📊 Student Digital Payment Adoption Dashboard")
st.markdown("An interactive visual analytics platform to understand adoption rates, customer perception, and common user pain points.")
st.markdown("---")

# Load dataset robustly
@st.cache_data
def load_dataset():
    paths = [
        "/content/drive/MyDrive/Onlinebanking/cleaned_data.csv",
        "cleaned_data.csv"
    ]
    for path in paths:
        if os.path.exists(path):
            return pd.read_csv(path)
    return None

df = load_dataset()

# Uploader fallback for local machine / Streamlit Cloud hosting
if df is None:
    st.info("💡 **No dataset detected automatically.** Please upload the 'cleaned_data.csv' file below to view the dashboard.")
    uploaded_file = st.file_uploader("Upload cleaned_data.csv", type=["csv"])
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
    else:
        st.stop()

# Sidebar Metrics
st.sidebar.header("📈 Survey Quick Statistics")
total_surveyed = len(df)
adoption_pct = (df.iloc[:, 5].str.strip().str.lower() == 'yes').sum() / total_surveyed * 100

st.sidebar.metric("Total Respondents", f"{total_surveyed:,}")
st.sidebar.metric("Adoption Rate", f"{adoption_pct:.1f}%")

# Identify Column Groups
demographic_cols = df.columns[:5].tolist()
usage_cols = df.columns[5:10].tolist()
attitude_cols = df.columns[10:22].tolist()
feedback_cols = df.columns[22:25].tolist()

# Application Navigation
tab1, tab2, tab3, tab4 = st.tabs([
    "👥 Demographic Segmentation", 
    "💳 Usage & Service Ecosystem", 
    "🧠 Attitudinal Analysis (Likert)", 
    "💬 Feedback & Obstacles"
])

with tab1:
    st.subheader("Participant Profile")
    col1, col2 = st.columns(2)
    with col1:
        fig_age = px.pie(df, names=demographic_cols[0], title="Age Groups", hole=0.4, color_discrete_sequence=px.colors.sequential.Teal)
        st.plotly_chart(fig_age, use_container_width=True)
    with col2:
        fig_gender = px.pie(df, names=demographic_cols[1], title="Gender Profile", hole=0.4, color_discrete_sequence=px.colors.sequential.Mint)
        st.plotly_chart(fig_gender, use_container_width=True)
        
    fig_uni = px.histogram(df, y=demographic_cols[2], title="Respondents per University",
                           color_discrete_sequence=["#1f9e89"]).update_yaxes(categoryorder="total ascending")
    st.plotly_chart(fig_uni, use_container_width=True)

with tab2:
    st.subheader("Digital Payment Adoption Flow & Services")
    
    # Sankey flow representation
    flow_df = df[[demographic_cols[0], usage_cols[0], usage_cols[2]]].copy().fillna("Unknown").astype(str)
    age_nodes = ["Age: " + x for x in flow_df[demographic_cols[0]].unique()]
    adoption_nodes = ["Adoption: " + x for x in flow_df[usage_cols[0]].unique()]
    frequency_nodes = ["Frequency: " + x for x in flow_df[usage_cols[2]].unique()]
    
    labels = age_nodes + adoption_nodes + frequency_nodes
    node_index = {name: i for i, name in enumerate(labels)}
    
    src, tgt, val = [], [], []
    for _, r in flow_df.groupby([demographic_cols[0], usage_cols[0]]).size().reset_index(name="C").iterrows():
        src.append(node_index["Age: " + r[demographic_cols[0]]])
        tgt.append(node_index["Adoption: " + r[usage_cols[0]]])
        val.append(r["C"])
    for _, r in flow_df.groupby([usage_cols[0], usage_cols[2]]).size().reset_index(name="C").iterrows():
        src.append(node_index["Adoption: " + r[usage_cols[0]]])
        tgt.append(node_index["Frequency: " + r[usage_cols[2]]])
        val.append(r["C"])
        
    fig_sankey = go.Figure(go.Sankey(
        node=dict(pad=15, thickness=20, label=labels, color="teal"),
        link=dict(source=src, target=tgt, value=val)
    ))
    fig_sankey.update_layout(title="Adoption Flow: From Age to Frequency", height=450)
    st.plotly_chart(fig_sankey, use_container_width=True)
    
    # Treemap of payment services used
    services = df[usage_cols[1]].dropna().astype(str).str.split(r'[,;|]').explode().str.strip()
    services = services[(services != "") & (services.str.lower() != "unknown")]
    service_counts = services.value_counts().reset_index()
    service_counts.columns = ["Service", "Count"]
    
    fig_tree = px.treemap(service_counts, path=["Service"], values="Count", color="Count", color_continuous_scale="Teal", title="Preferred Digital Services Treemap")
    st.plotly_chart(fig_tree, use_container_width=True)

with tab3:
    st.subheader("Student Opinions & Perception Analysis")
    
    # Map Likert scales
    lik_map = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "neither agree nor disagree": 3, "agree": 4, "strongly agree": 5}
    def to_likert(v):
        if pd.isna(v): return np.nan
        s = str(v).strip().lower()
        for l, sc in lik_map.items():
            if l in s: return sc
        match = re.match(r'^\s*([1-5])', s)
        return int(match.group(1)) if match else np.nan

    likert_df = pd.DataFrame(index=df.index)
    for col in attitude_cols:
        likert_df[col] = df[col].apply(to_likert)
        
    # Diverging bar chart
    labels_map = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}
    color_palette = {1: "#B94B4B", 2: "#E59B83", 3: "#D5D5D5", 4: "#75B9A4", 5: "#237A65"}
    fig_likert = go.Figure()
    
    for score in range(1, 6):
        percentages = []
        for col in attitude_cols:
            counts = likert_df[col].value_counts()
            tot = likert_df[col].notna().sum()
            pct = (counts.get(score, 0) / tot * 100) if tot else 0
            if score in [1, 2]:
                pct *= -1
            percentages.append(pct)
            
        fig_likert.add_trace(go.Bar(
            name=labels_map[score], y=attitude_cols, x=percentages, orientation="h",
            marker_color=color_palette[score], hovertemplate="%{y}<br>%{x:.1f}%<extra></extra>"
        ))
        
    fig_likert.update_layout(barmode="relative", xaxis_title="Percentage Response direction (Disagree vs. Agree)", template="plotly_white", height=550)
    fig_likert.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_likert, use_container_width=True)

with tab4:
    st.subheader("Feedback Word Cloud & Core Painpoints")
    
    text_data = " ".join(df[feedback_cols].fillna("").astype(str).values.flatten())
    text_data = re.sub(r'\b(unknown|nan|none)\b', '', text_data, flags=re.IGNORECASE)
    
    custom_stopwords = set(STOPWORDS).union({
        "payment", "payments", "digital", "using", "use", "would", "could",
        "please", "also", "much", "more", "student", "services", "service"
    })
    
    col_cloud, col_freq = st.columns(2)
    
    with col_cloud:
        st.markdown("#### Painpoint Word Cloud")
        wc = WordCloud(width=800, height=450, background_color="white", stopwords=custom_stopwords, collocations=False).generate(text_data)
        fig_wc, ax = plt.subplots()
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig_wc)
        
    with col_freq:
        st.markdown("#### Top Friction Keywords")
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text_data.lower())
        word_counts = pd.Series([w for w in words if w not in {sw.lower() for sw in custom_stopwords}]).value_counts().head(10).reset_index()
        word_counts.columns = ["Keyword", "Frequency"]
        fig_bar = px.bar(word_counts, x="Frequency", y="Keyword", orientation="h", text="Frequency", color="Frequency", color_continuous_scale="Teal").update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_bar, use_container_width=True)

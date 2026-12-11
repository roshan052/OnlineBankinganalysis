import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud, STOPWORDS
import matplotlib.pyplot as plt
import re

st.set_page_config(page_title="Digital Payment Adoption Dashboard", layout="wide")
st.title("📊 Digital Payment Adoption Survey Dashboard")
st.markdown("This interactive app analyzes student perception, adoption behavior, and challenges faced with digital banking and payment systems.")

# Try to load cleaned dataset
try:
    df = pd.read_csv('/content/drive/MyDrive/Onlinebanking/cleaned_data.csv')
except Exception as e:
    # Fallback to a mock empty state or let user upload
    st.warning("Cleaned dataset not loaded automatically from Drive path. Please upload your cleaned dataset.")
    uploaded_file = st.file_uploader("Upload cleaned_data.csv", type="csv")
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
    else:
        st.stop()

# Sidebar stats
st.sidebar.header("Dataset Overview")
st.sidebar.metric("Total Survey Responses", len(df))
st.sidebar.metric("Unique Questions Analyzed", df.shape[1])

# Identify Column Groups
demographic_cols = df.columns[:5].tolist()
usage_cols = df.columns[5:10].tolist()
attitude_cols = df.columns[10:22].tolist()
feedback_cols = df.columns[22:25].tolist()

# Create Tabs for neat division
tab1, tab2, tab3, tab4 = st.tabs(["👥 Demographics", "💳 Usage & Adoption", "🧠 Perceptions & Attitudes", "💬 Challenges & Feedback"])

with tab1:
    st.header("Demographic Profile of Respondents")
    col1, col2 = st.columns(2)
    with col1:
        fig_age = px.pie(df, names=demographic_cols[0], title="Age Group Distribution", hole=0.4)
        st.plotly_chart(fig_age, use_container_width=True)
    with col2:
        fig_gender = px.pie(df, names=demographic_cols[1], title="Gender Distribution", hole=0.4)
        st.plotly_chart(fig_gender, use_container_width=True)

    fig_uni = px.histogram(df, y=demographic_cols[2], title="Respondent University Distribution",
                           color_discrete_sequence=["teal"]).update_yaxes(categoryorder="total ascending")
    st.plotly_chart(fig_uni, use_container_width=True)

with tab2:
    st.header("Digital Payment Usage Trends")
    
    # Sankey Flow Diagram
    st.subheader("Adoption & Frequency Flow")
    flow_df = df[[demographic_cols[0], usage_cols[0], usage_cols[2]]].copy().fillna("Unknown").astype(str)
    age_nodes = ["Age: " + x for x in flow_df[demographic_cols[0]].unique()]
    adoption_nodes = ["Adoption: " + x for x in flow_df[usage_cols[0]].unique()]
    frequency_nodes = ["Frequency: " + x for x in flow_df[usage_cols[2]].unique()]
    labels = age_nodes + adoption_nodes + frequency_nodes
    node_index = {name: i for i, name in enumerate(labels)}
    
    source, target, value = [], [], []
    for _, row in flow_df.groupby([demographic_cols[0], usage_cols[0]]).size().reset_index(name="Count").iterrows():
        source.append(node_index["Age: " + row[demographic_cols[0]]])
        target.append(node_index["Adoption: " + row[usage_cols[0]]])
        value.append(row["Count"])
    for _, row in flow_df.groupby([usage_cols[0], usage_cols[2]]).size().reset_index(name="Count").iterrows():
        source.append(node_index["Adoption: " + row[usage_cols[0]]])
        target.append(node_index["Frequency: " + row[usage_cols[2]]])
        value.append(row["Count"])

    fig_sankey = go.Figure(go.Sankey(
        node=dict(pad=20, thickness=20, label=labels, color="teal"),
        link=dict(source=source, target=target, value=value)
    ))
    fig_sankey.update_layout(title="From Demographics to Digital Payment Behavior", height=500)
    st.plotly_chart(fig_sankey, use_container_width=True)

    # Treemap of Used Services
    st.subheader("Service Usage Landscape")
    services = df[usage_cols[1]].dropna().astype(str).str.split(r'[,;|]').explode().str.strip()
    services = services[(services != "") & (services.str.lower() != "unknown")]
    service_counts = services.value_counts().reset_index()
    service_counts.columns = ["Service", "Responses"]
    
    fig_treemap = px.treemap(
        service_counts,
        path=["Service"],
        values="Responses",
        color="Responses",
        color_continuous_scale="Teal",
        title="Ecosystem Heatmap"
    )
    st.plotly_chart(fig_treemap, use_container_width=True)

with tab3:
    st.header("Attitudinal & Perception Analysis")
    
    # Prep Likert scale dataframe
    likert_map = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "neither agree nor disagree": 3, "agree": 4, "strongly agree": 5}
    def convert_likert(val):
        if pd.isna(val): return np.nan
        s = str(val).strip().lower()
        for l, sc in likert_map.items():
            if l in s:
                return sc
        match = re.match(r'^\s*([1-5])', s)
        return int(match.group(1)) if match else np.nan

    likert_df = pd.DataFrame(index=df.index)
    for col in attitude_cols:
        likert_df[col] = df[col].apply(convert_likert)

    # Diverging Likert Bar Chart
    st.subheader("Student Perceptions (Diverging Likert Chart)")
    fig_likert = go.Figure()
    response_labels = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}
    colors = {1: "#B94B4B", 2: "#E59B83", 3: "#D5D5D5", 4: "#75B9A4", 5: "#237A65"}
    
    for score in range(1, 6):
        values = []
        for col in attitude_cols:
            counts = likert_df[col].value_counts()
            tot = likert_df[col].notna().sum()
            pct = (counts.get(score, 0) / tot * 100) if tot else 0
            if score in [1, 2]:
                pct *= -1
            values.append(pct)
        fig_likert.add_trace(go.Bar(
            name=response_labels[score], y=attitude_cols, x=values, orientation="h",
            marker_color=colors[score], hovertemplate="%{y}<br>%{x:.1f}%<extra></extra>"
        ))
    fig_likert.update_layout(barmode="relative", xaxis_title="Percentage of Responses", template="plotly_white", height=600)
    fig_likert.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_likert, use_container_width=True)

    # Radar Chart & Correlation Matrix
    col_radar, col_corr = st.columns([1, 1])
    with col_radar:
        st.subheader("Perception Radar")
        avg_scores = likert_df.mean().dropna()
        fig_radar = go.Figure(go.Scatterpolar(
            r=avg_scores.values,
            theta=[f"Q{i+11}" for i in range(len(avg_scores))],
            fill="toself", name="Avg Agreement"
        ))
        fig_radar.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 5])), height=450)
        st.plotly_chart(fig_radar, use_container_width=True)
    with col_corr:
        st.subheader("Correlation Bubble Matrix")
        corr = likert_df.corr()
        corr_long = corr.stack().reset_index()
        corr_long.columns = ["Q1", "Q2", "Correlation"]
        fig_corr = px.scatter(
            corr_long, x="Q1", y="Q2", size=corr_long["Correlation"].abs(), color="Correlation",
            color_continuous_scale="RdBu", range_color=[-1, 1], size_max=25, height=450
        )
        st.plotly_chart(fig_corr, use_container_width=True)

with tab4:
    st.header("Challenges and Feedback Insights")
    
    feedback_text = " ".join(df[feedback_cols].fillna("").astype(str).values.flatten())
    feedback_text = re.sub(r'\b(unknown|nan|none)\b', '', feedback_text, flags=re.IGNORECASE)
    
    custom_stopwords = set(STOPWORDS).union({
        "payment", "payments", "digital", "using", "use", "would", "could", "should",
        "please", "also", "much", "more", "student", "services", "service"
    })
    
    col_cloud, col_list = st.columns(2)
    with col_cloud:
        st.subheader("Most Mentioned Challenges (Word Cloud)")
        wc = WordCloud(width=800, height=500, background_color="white", stopwords=custom_stopwords, collocations=False).generate(feedback_text)
        fig_wc, ax = plt.subplots()
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig_wc)

    with col_list:
        st.subheader("Top 10 Critical Sentiment Keywords")
        words = re.findall(r'\b[a-zA-Z]{3,}\b', feedback_text.lower())
        word_counts = pd.Series([w for w in words if w not in {sw.lower() for sw in custom_stopwords}]).value_counts().head(10).reset_index()
        word_counts.columns = ["Keyword", "Frequency"]
        fig_bar = px.bar(word_counts, x="Frequency", y="Keyword", orientation="h", text="Frequency", color="Frequency", color_continuous_scale="Teal").update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_bar, use_container_width=True)

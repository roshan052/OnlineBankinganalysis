%%writefile app.py
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud, STOPWORDS
import matplotlib.pyplot as plt
import re

# Configure page styling and title
st.set_page_config(
    page_title="Digital Payment Adoption Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title and Header
st.title("📊 Digital Payment Adoption Survey Dashboard")
st.markdown("""
This interactive executive dashboard visualizes student perceptions, adoption rates,
and key friction points regarding digital banking and electronic payment services.
""")
st.markdown("---")

# Securely Load Dataset
@st.cache_data
def load_data(uploaded_file=None):
    if uploaded_file is not None:
        return pd.read_csv(uploaded_file)
    try:
        # Local Google Colab path fallback
        return pd.read_csv('/content/drive/MyDrive/Onlinebanking/cleaned_data.csv')
    except Exception:
        return None

df = load_data()

# If no file exists, prompt user to drag-and-drop
if df is None:
    st.info("💡 **Welcome to the Dashboard!** To get started, please upload your cleaned survey data file below.")
    uploaded_file = st.file_uploader("Drag and drop or upload your 'cleaned_data.csv' here:", type=["csv"])
    if uploaded_file is not None:
        df = load_data(uploaded_file)
    else:
        st.stop()

# Dynamic Sidebar Metadata
st.sidebar.header("⚙️ Dataset Statistics")
st.sidebar.markdown("Use the filters below or explore the tabs on the right.")

# Render metrics
total_responses = len(df)
adoption_rate = (df.iloc[:, 5].str.strip().str.lower() == 'yes').sum() / total_responses * 100

st.sidebar.metric(label="Total Survey Responses", value=f"{total_responses:,}")
st.sidebar.metric(label="Digital Adoption Rate", value=f"{adoption_rate:.1f}%")

# Identify Column Groups
demographic_cols = df.columns[:5].tolist()
usage_cols = df.columns[5:10].tolist()
attitude_cols = df.columns[10:22].tolist()
feedback_cols = df.columns[22:25].tolist()

# Main navigation tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "👥 Demographic Profile",
    "💳 Adoption & Usage",
    "🧠 Student Attitudes",
    "💬 Feedback & Challenges"
])

# TAB 1: DEMOGRAPHICS
with tab1:
    st.subheader("Respondent Demographics")
    c1, c2 = st.columns(2)

    with c1:
        fig_age = px.pie(df, names=demographic_cols[0], title="Age Group Distribution", hole=0.4, color_discrete_sequence=px.colors.sequential.Teal)
        st.plotly_chart(fig_age, use_container_width=True)

    with c2:
        fig_gender = px.pie(df, names=demographic_cols[1], title="Gender Profile", hole=0.4, color_discrete_sequence=px.colors.sequential.Mint)
        st.plotly_chart(fig_gender, use_container_width=True)

    fig_uni = px.histogram(df, y=demographic_cols[2], title="Respondent University Representation",
                           color_discrete_sequence=["#1f9e89"]).update_yaxes(categoryorder="total ascending")
    st.plotly_chart(fig_uni, use_container_width=True)

# TAB 2: ADOPTION & USAGE FLOWS
with tab2:
    st.subheader("Usage Patterns & Ecosystem Heatmap")

    # Sankey Flow chart
    st.markdown("#### Adoption Path Flow")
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
        node=dict(pad=15, thickness=20, label=labels, color="#1f9e89"),
        link=dict(source=source, target=target, value=value)
    ))
    fig_sankey.update_layout(height=450, margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig_sankey, use_container_width=True)

    # Treemap of Services
    st.markdown("#### Ecosystem Service Usage Map")
    services = df[usage_cols[1]].dropna().astype(str).str.split(r'[,;|]').explode().str.strip()
    services = services[(services != "") & (services.str.lower() != "unknown")]
    service_counts = services.value_counts().reset_index()
    service_counts.columns = ["Service", "Responses"]

    fig_tree = px.treemap(service_counts, path=["Service"], values="Responses", color="Responses", color_continuous_scale="Teal")
    st.plotly_chart(fig_tree, use_container_width=True)

# TAB 3: ATTITUDES (LIKERT SCALE ANALYSIS)
with tab3:
    st.subheader("Student Perceptions & Attitudes")

    # Convert Likert Scales safely
    likert_map = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "neither agree nor disagree": 3, "agree": 4, "strongly agree": 5}
    def parse_likert(val):
        if pd.isna(val): return np.nan
        s = str(val).strip().lower()
        for l, sc in likert_map.items():
            if l in s: return sc
        match = re.match(r'^\s*([1-5])', s)
        return int(match.group(1)) if match else np.nan

    likert_df = pd.DataFrame(index=df.index)
    for col in attitude_cols:
        likert_df[col] = df[col].apply(parse_likert)

    # Diverging Likert Chart
    response_labels = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}
    colors = {1: "#B94B4B", 2: "#E59B83", 3: "#D5D5D5", 4: "#75B9A4", 5: "#237A65"}
    fig_likert = go.Figure()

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

    fig_likert.update_layout(barmode="relative", xaxis_title="Percentage Response Direction", template="plotly_white", height=550)
    fig_likert.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_likert, use_container_width=True)

# TAB 4: CHALLENGES & FEEDBACK
with tab4:
    st.subheader("Friction Points & User Feedback")

    feedback_text = " ".join(df[feedback_cols].fillna("").astype(str).values.flatten())
    feedback_text = re.sub(r'\b(unknown|nan|none)\b', '', feedback_text, flags=re.IGNORECASE)

    custom_stopwords = set(STOPWORDS).union({
        "payment", "payments", "digital", "using", "use", "would", "could",
        "please", "also", "much", "more", "student", "services", "service"
    })

    c_cloud, c_list = st.columns(2)

    with c_cloud:
        st.markdown("#### Word Association")
        wc = WordCloud(width=800, height=450, background_color="white", stopwords=custom_stopwords, collocations=False).generate(feedback_text)
        fig_wc, ax = plt.subplots()
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig_wc)

    with c_list:
        st.markdown("#### Top Friction Keywords")
        words = re.findall(r'\b[a-zA-Z]{3,}\b', feedback_text.lower())
        word_counts = pd.Series([w for w in words if w not in {sw.lower() for sw in custom_stopwords}]).value_counts().head(10).reset_index()
        word_counts.columns = ["Keyword", "Frequency"]
        fig_bar = px.bar(word_counts, x="Frequency", y="Keyword", orientation="h", text="Frequency", color="Frequency", color_continuous_scale="Teal").update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_bar, use_container_width=True)

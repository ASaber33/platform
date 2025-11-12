# ================================================
# 📊 Smart Interactive Data Visualization App
# with Adjustable Plot Size & Multi-Encoding CSV Support
# ================================================

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
import squarify
import plotly.express as px
import altair as alt

st.set_page_config(page_title="Smart Data Visualizer", layout="wide")
st.title("📊 Smart Interactive Data Visualization ")

# --------------------------
# STEP 1: Upload Data
# --------------------------
file = st.file_uploader("📂 Upload your dataset (CSV or Excel)", type=["csv", "xlsx"])

if file is None:
    st.warning("👆 Please upload a dataset to start.")
    st.stop()

# --------------------------
# Robust CSV/Excel loader with multi-encoding support
# --------------------------
df = None
if file.name.endswith(".csv"):
    encodings = ["utf-8", "latin1", "cp1252", "cp1256", "utf-16", "utf-16le", "utf-16be", "ascii"]
    for enc in encodings:
        try:
            df = pd.read_csv(file, encoding=enc)
            st.success(f"✅ CSV loaded successfully using encoding: {enc}")
            break
        except Exception:
            continue
    if df is None:
        st.error("❌ Failed to load CSV with all encodings.")
        st.stop()
else:  # Excel
    try:
        df = pd.read_excel(file)
        st.success("✅ Excel loaded successfully")
    except Exception as e:
        st.error(f"❌ Failed to load Excel: {e}")
        st.stop()

# --------------------------
# Sidebar: Plot Size
# --------------------------
st.sidebar.header("📐 Plot Size Settings")
plot_width = st.sidebar.slider("Plot Width (px)", 200, 1200, 700)
plot_height = st.sidebar.slider("Plot Height (px)", 150, 800, 400)

# --------------------------
# Preview Data
# --------------------------
st.write("### 🔍 Preview of Data")
st.dataframe(df)

# --------------------------
# Data Quality Check
# --------------------------
st.subheader("🧹 Data Quality Check")

# Initialize session state variables
if "show_quality" not in st.session_state:
    st.session_state.show_quality = False
if "df" not in st.session_state:
    st.session_state.df = df.copy()

# Button to check data quality
if st.button("Check Data Quality"):
    st.session_state.show_quality = True

if st.session_state.show_quality:
    st.write("#### Missing Values")
    st.write(st.session_state.df.isnull().sum())
    st.write("#### Data Types")
    st.write(st.session_state.df.dtypes)

    # --------------------------
    # Manual Missing Value Handling
    # --------------------------
    st.write("### 🛠 Handle Missing Values Manually")

    missing_cols = st.session_state.df.columns[st.session_state.df.isnull().any()].tolist()

    if missing_cols:
        col_to_handle = st.selectbox("Select column to handle missing values", missing_cols)
        action = st.radio(
            "Choose action for missing values",
            ("Fill with Average (numeric only)", "Delete Rows")
        )

        if st.button("Apply Action"):
            if action == "Fill with Average (numeric only)":
                if pd.api.types.is_numeric_dtype(st.session_state.df[col_to_handle]):
                    avg_value = st.session_state.df[col_to_handle].mean()
                    st.session_state.df[col_to_handle].fillna(avg_value, inplace=True)
                    st.success(f"Missing values in '{col_to_handle}' filled with average: {avg_value:.2f}")
                else:
                    st.warning(f"Column '{col_to_handle}' is not numeric, cannot fill with average.")
            elif action == "Delete Rows":
                original_count = len(st.session_state.df)
                st.session_state.df.dropna(subset=[col_to_handle], inplace=True)
                deleted_count = original_count - len(st.session_state.df)
                st.success(f"Deleted {deleted_count} rows with missing values in column '{col_to_handle}'")

            # Show updated missing values
            st.write("#### Updated Missing Values")
            st.write(st.session_state.df.isnull().sum())
    else:
        st.info("No missing values detected in the dataset.")

# Use the updated df for plotting and downloading
df = st.session_state.df


# --------------------------
# Library & Plot Selection
# --------------------------
st.sidebar.header("🎨 Choose Library")
lib = st.sidebar.selectbox("Library", ["Matplotlib", "Seaborn", "WordCloud", "Squarify", "Plotly", "Altair"])

library_plots = {
    "Matplotlib": ["Histogram", "Boxplot", "Scatter", "Bar", "Line"],
    "Seaborn": ["Histogram", "Boxplot", "Scatter", "Bar", "Line"],
    "WordCloud": ["WordCloud"],
    "Squarify": ["Treemap"],
    "Plotly": ["Histogram", "Boxplot", "Scatter", "Scatter 3D", "Bar", "Line"],
    "Altair": ["Histogram", "Boxplot", "Scatter", "Bar", "Line"]
}

available_plots = library_plots[lib]

# --------------------------
# Attribute Selection
# --------------------------
st.subheader("📌 Select Plot and Attributes")

num_cols = df.select_dtypes(include=np.number).columns.tolist()
cat_cols = df.select_dtypes(exclude=np.number).columns.tolist()
ignore_cols = [c for c in df.columns if "id" in c.lower()]
num_cols = [c for c in num_cols if c not in ignore_cols]
cat_cols = [c for c in cat_cols if c not in ignore_cols]
text_cols = cat_cols

selected_plot = st.selectbox("Select Plot", available_plots)
x, y, z = None, None, None

all_cols = num_cols + cat_cols

if selected_plot in ["Histogram", "Boxplot", "Line"]:
    x = st.selectbox("X-axis", all_cols)
    if selected_plot == "Line":
        y = st.selectbox("Y-axis", all_cols)
elif selected_plot in ["Bar", "Treemap"]:
    x = st.selectbox("X-axis (categorical)", cat_cols)
    if selected_plot == "Bar":
        y = st.selectbox("Y-axis", all_cols)
elif selected_plot in ["Scatter"]:
    x = st.selectbox("X-axis", all_cols)
    y = st.selectbox("Y-axis", all_cols)
elif selected_plot in ["Scatter 3D"]:
    x = st.selectbox("X-axis", all_cols)
    y = st.selectbox("Y-axis", all_cols)
    z = st.selectbox("Z-axis", all_cols)
elif selected_plot == "WordCloud":
    x = st.selectbox("Text column", text_cols)

st.info(f"Plot selected: **{selected_plot}**")

# --------------------------
# Utility: Map categorical to numeric but keep labels
# --------------------------
def numeric_with_labels(series):
    """Return numeric values and original labels for categorical series."""
    if pd.api.types.is_numeric_dtype(series):
        return series, None
    else:
        codes, uniques = pd.factorize(series)
        return codes, uniques

# --------------------------
# Generate Plot
# --------------------------
def generate_plot(lib, plot, x=None, y=None, z=None):
    fig = None

    if lib == "Matplotlib":
        fig, ax = plt.subplots(figsize=(plot_width/100, plot_height/100))
        if plot in ["Histogram", "Histogram / Boxplot"]:
            x_num, x_labels = numeric_with_labels(df[x])
            ax.hist(x_num, bins=20, color="green")
            if x_labels is not None:
                ax.set_xticks(range(len(x_labels)))
                ax.set_xticklabels(x_labels, rotation=45)
            ax.set_title(f"Histogram of {x}")
        elif plot == "Boxplot":
            x_num, x_labels = numeric_with_labels(df[x])
            ax.boxplot(x_num)
            if x_labels is not None:
                ax.set_xticks(range(len(x_labels)))
                ax.set_xticklabels(x_labels, rotation=45)
            ax.set_title(f"Boxplot of {x}")
        elif plot == "Scatter":
            x_num, x_labels = numeric_with_labels(df[x])
            y_num, y_labels = numeric_with_labels(df[y])
            ax.scatter(x_num, y_num, color="blue")
            if x_labels is not None:
                ax.set_xticks(range(len(x_labels)))
                ax.set_xticklabels(x_labels, rotation=45)
            if y_labels is not None:
                ax.set_yticks(range(len(y_labels)))
                ax.set_yticklabels(y_labels)
            ax.set_xlabel(x); ax.set_ylabel(y)
            ax.set_title(f"Scatter: {y} vs {x}")
        elif plot == "Bar":
            x_num, x_labels = numeric_with_labels(df[x])
            y_num, y_labels = numeric_with_labels(df[y])
            ax.bar(x_num, y_num, color="orange")
            if x_labels is not None:
                ax.set_xticks(range(len(x_labels)))
                ax.set_xticklabels(x_labels, rotation=45)
            ax.set_title(f"Bar: {y} by {x}")
        elif plot == "Line":
            x_num, x_labels = numeric_with_labels(df[x])
            y_num, y_labels = numeric_with_labels(df[y])
            ax.plot(x_num, y_num, marker="o", color="purple")
            if x_labels is not None:
                ax.set_xticks(range(len(x_labels)))
                ax.set_xticklabels(x_labels, rotation=45)
            ax.set_title(f"Line: {y} vs {x}")
        st.pyplot(fig)

    elif lib == "Seaborn":
        fig, ax = plt.subplots(figsize=(plot_width/100, plot_height/100))
        if plot in ["Histogram", "Histogram / Boxplot"]:
            x_num, _ = numeric_with_labels(df[x])
            sns.histplot(x_num, bins=20, kde=True, ax=ax)
        elif plot == "Boxplot":
            x_num, _ = numeric_with_labels(df[x])
            sns.boxplot(y=x_num, ax=ax)
        elif plot == "Scatter":
            x_num, _ = numeric_with_labels(df[x])
            y_num, _ = numeric_with_labels(df[y])
            sns.scatterplot(x=x_num, y=y_num, ax=ax)
        elif plot == "Bar":
            x_num, _ = numeric_with_labels(df[x])
            y_num, _ = numeric_with_labels(df[y])
            sns.barplot(x=x_num, y=y_num, ax=ax)
        elif plot == "Line":
            x_num, _ = numeric_with_labels(df[x])
            y_num, _ = numeric_with_labels(df[y])
            sns.lineplot(x=x_num, y=y_num, ax=ax)
        st.pyplot(fig)

    elif lib == "WordCloud":
        text = " ".join(df[x].dropna().astype(str))
        if len(text.strip()) == 0:
            st.warning(f"Column {x} has no text to generate WordCloud.")
        else:
            wc = WordCloud(width=plot_width, height=plot_height,
                           background_color="white",
                           colormap="coolwarm").generate(text)
            plt.figure(figsize=(plot_width/100, plot_height/100))
            plt.imshow(wc, interpolation="bilinear")
            plt.axis("off")
            plt.title(f"WordCloud of {x}")
            st.pyplot(plt)

    elif lib == "Squarify":
        data = df[x].value_counts()
        fig = plt.figure(figsize=(plot_width/100, plot_height/100))
        squarify.plot(sizes=data.values, label=data.index, alpha=0.8, color=sns.color_palette("coolwarm", len(data)))
        plt.title(f"Treemap of {x}")
        st.pyplot(fig)

    elif lib == "Plotly":
        x_num, x_labels = numeric_with_labels(df[x])
        y_num, y_labels = numeric_with_labels(df[y]) if y else (None,None)
        z_num, z_labels = numeric_with_labels(df[z]) if z else (None,None)
        if plot == "Scatter":
            fig = px.scatter(x=x_num, y=y_num, width=plot_width, height=plot_height)
            if x_labels: fig.update_xaxes(tickvals=range(len(x_labels)), ticktext=x_labels)
            if y_labels: fig.update_yaxes(tickvals=range(len(y_labels)), ticktext=y_labels)
        elif plot == "Scatter 3D":
            fig = px.scatter_3d(x=x_num, y=y_num, z=z_num, width=plot_width, height=plot_height)
        elif plot == "Histogram":
            fig = px.histogram(x=x_num, width=plot_width, height=plot_height)
            if x_labels: fig.update_xaxes(tickvals=range(len(x_labels)), ticktext=x_labels)
        elif plot == "Boxplot":
            fig = px.box(y=x_num, width=plot_width, height=plot_height)
        elif plot == "Bar":
            fig = px.bar(x=x_num, y=y_num, width=plot_width, height=plot_height)
            if x_labels: fig.update_xaxes(tickvals=range(len(x_labels)), ticktext=x_labels)
        elif plot == "Line":
            fig = px.line(x=x_num, y=y_num, width=plot_width, height=plot_height)
            if x_labels: fig.update_xaxes(tickvals=range(len(x_labels)), ticktext=x_labels)
        st.plotly_chart(fig)

    elif lib == "Altair":
        x_num, _ = numeric_with_labels(df[x])
        y_num, _ = numeric_with_labels(df[y]) if y else (None,None)
        chart = None
        if plot in ["Histogram", "Histogram / Boxplot"]:
            chart = alt.Chart(df).mark_bar().encode(x=x_num, y=alt.Y('count()')).properties(width=plot_width, height=plot_height)
        elif plot == "Boxplot":
            chart = alt.Chart(df).mark_boxplot().encode(y=x_num).properties(width=plot_width, height=plot_height)
        elif plot == "Scatter":
            chart = alt.Chart(df).mark_circle(size=60).encode(x=x_num, y=y_num).properties(width=plot_width, height=plot_height)
        elif plot == "Bar":
            chart = alt.Chart(df).mark_bar().encode(x=x_num, y=y_num).properties(width=plot_width, height=plot_height)
        elif plot == "Line":
            chart = alt.Chart(df).mark_line().encode(x=x_num, y=y_num).properties(width=plot_width, height=plot_height)
        if chart:
            st.altair_chart(chart.interactive())

# Generate plot
if selected_plot:
    generate_plot(lib, selected_plot, x, y, z)

# --------------------------
# Download cleaned data
# --------------------------
st.subheader("💾 Download Dataset")
csv = df.to_csv(index=False).encode()
st.download_button("Download CSV", csv, "dataset.csv", "text/csv")

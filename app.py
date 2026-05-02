import streamlit as st
import pandas as pd

st.set_page_config(page_title="California Water Quality Evaluator", layout = "wide")

zips = pd.read_csv("data/zip_to_system.csv", dtype={"zip_code": str})
samples = pd.read_csv("data/samples.csv", parse_dates=["sample_date"])

st.title("California Water Quality Evaluator")
st.caption("Enter your California ZIP code to evaluate your water quality!")
zip_code = st.text_input("California ZIP Code", "93701")

system_ids = zips[zips["zip_code"] == zip_code]["system_id"]
latest = (samples[samples["system_id"].isin(system_ids)]
          .sort_values("sample_date")
          .groupby("contaminant").tail(1))

worst = (latest["value"] / latest["mcl"]).max()
score = max(0, int(100 * (1 - worst / 2)))

if score >= 80:
    st.success("Your water quality is good!, Completely safe to drink.")
    st.metric("Water Safety Score", score)
elif score < 80 and score >= 50:
    st.warning("Your water quality is moderate, has a chance of being further contaminated. Consider checking with your local water provider for more information.")
    st.metric("Water Safety Score", score)
else:
    st.error("Your water quality is poor, and has a high chance of being contawminated. Please consider checking with a water quality expert and your local water provider for more information.")
    st.metric("Water Safety Score", score)
st.caption("A score of 0 to 50 is considered poor, 50 to 80 is considered moderate, and 80 to 100 is considered good.")

st.subheader("Contaminant Levels")
st.dataframe(latest[["contaminant", "value", "mcl"]].rename(columns={"value": "Latest Value", "mcl": "MCL"}).set_index("contaminant"))
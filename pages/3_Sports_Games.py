import pandas as pd
import os
import requests
import streamlit as st

train_data = pd.read_csv("mbta-data.csv")
def filter_df(df):
    df.copy()
    df = df[df["station_name"] == "North Station"]
    df = df.drop(columns=["stop_id", "ObjectId"])

    return df

data = filter_df(train_data)






st.title("MBTA Sports Game Data")

st.dataframe(data)

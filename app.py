import streamlit as st
import pandas as pd

df = pd.read_excel("data/Vocab.xlsx")

st.title("PSAT/SAT Vocabulary Trainer")

email = st.text_input("Enter your email")

if email:
    st.success(f"Welcome {email}")

st.subheader("Vocabulary Preview")
st.dataframe(df.head())

import streamlit as st
import pandas as pd

df = pd.read_excel("data/Vocab.xlsx")

question_row = df.sample(1).iloc[0]

word = question_row["Word"]
correct_definition = question_row["Definition"]

st.title("PSAT/SAT Vocabulary Trainer")

email = st.text_input("Enter your email")

if email:
    st.success(f"Welcome {email}")
    st.subheader("Word")
    st.header(word)

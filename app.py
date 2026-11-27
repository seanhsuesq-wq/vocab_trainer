import streamlit as st
import pandas as pd
import random

df = pd.read_excel("data/Vocab.xlsx")

question_row = df.sample(1).iloc[0]

word = question_row["Word"]
correct_definition = question_row["Definition"]

wrong_definitions = (
    df[df["Definition"] != correct_definition]
    .sample(3)["Definition"]
    .tolist()
)

choices = wrong_definitions + [correct_definition]
random.shuffle(choices)

st.title("PSAT/SAT Vocabulary Trainer")

email = st.text_input("Enter your email")

if email:
    st.success(f"Welcome {email}")
    st.subheader("Word")
    st.header(word)
    selected_answer = st.radio(
        "Choose the correct definition:",
        choices
    )
    st.write(
        "Selected:",
        selected_answer
    )

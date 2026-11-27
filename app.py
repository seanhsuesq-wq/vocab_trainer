import streamlit as st
import pandas as pd
import random

df = pd.read_excel("data/Vocab.xlsx")

def generate_question():

    question = df.sample(1).iloc[0]

    correct_definition = question["Definition"]

    wrong_definitions = (
        df[df["Definition"] != correct_definition]
        .sample(3)["Definition"]
        .tolist()
    )

    choices = wrong_definitions + [correct_definition]

    random.shuffle(choices)

    return question, choices

if "question_row" not in st.session_state:

    question, choices = generate_question()

    st.session_state.question_row = question
    st.session_state.choices = choices

question_row = st.session_state.question_row
choices = st.session_state.choices

word = question_row["Word"]
correct_definition = question_row["Definition"]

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
    submitted = st.button("Submit")

if submitted:

    if selected_answer == correct_definition:

        st.success("Correct!")

    else:

        st.error(
            f"Incorrect. Correct answer: {correct_definition}"
        )

if st.button("Next Question"):
    question, choices = generate_question()
    st.session_state.question_row = question
    st.session_state.choices = choices
    st.rerun()
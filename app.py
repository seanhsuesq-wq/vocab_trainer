import streamlit as st

st.title("My Vocabulary Trainer")

email = st.text_input("Enter your email")

if email:
    st.success(f"Welcome {email}")
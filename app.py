import streamlit as st
import pandas as pd
import random
import sqlite3
from datatime import datatime

df = pd.read_excel("data/Vocab.xlsx")
#word_stats = {}
if "answered" not in st.session_state:
    st.session_state.answered = False

if "total_questions" not in st.session_state:
    st.session_state.total_questions = 0

if "is_correct" not in st.session_state:
    st.session_state.is_correct = None
    
if "correct_answers" not in st.session_state:
    st.session_state.correct_answers = 0

if "last_result" not in st.session_state:
    st.session_state.last_result = None

if "correct_answer" not in st.session_state:
    st.session_state.correct_answer = None

if "word_stats" not in st.session_state:
    st.session_state.word_stats = {}

if "last_word_id" not in st.session_state:
    st.session_state.last_word_id = None

if "recent_words" not in st.session_state:
    st.session_state.recent_words = []

def generate_question():

    REVIEW_THRESHOLD = 70
    RECENT_WORD_LIMIT = 5

    # Build weak-word list

    weak_word_ids = []

    for word_id, stats in (
        st.session_state.word_stats.items()
    ):

        accuracy = (
            stats["correct"] /
            stats["attempts"] * 100
        )

        if accuracy < REVIEW_THRESHOLD:

            weak_word_ids.append(word_id)

    # Get recent-word history

    recent_words = (
        st.session_state.recent_words
    )

    # Remove recently used words from pool

    available_df = df[
        ~df["ID"].isin(recent_words)
    ]

    # Handle small dictionaries

    if available_df.empty:

        st.session_state.recent_words = []

        available_df = df.copy()

    # 80/20 adaptive review logic

    use_review_question = (
        len(weak_word_ids) > 0
        and random.random() < 0.80
    )

    if use_review_question:

        review_df = available_df[
            available_df["ID"].isin(
                weak_word_ids
            )
        ]

        if not review_df.empty:

            question = (
                review_df
                .sample(1)
                .iloc[0]
            )

        else:

            question = (
                available_df
                .sample(1)
                .iloc[0]
            )

    else:

        question = (
            available_df
            .sample(1)
            .iloc[0]
        )

    # Build answer choices

    correct_definition = (
        question["Definition"]
    )

    wrong_definitions = (
        df[df["Definition"] != correct_definition]
        .sample(3)["Definition"]
        .tolist()
    )

    choices = (
        wrong_definitions
        + [correct_definition]
    )

    random.shuffle(choices)

    # Update recent-word queue

    word_id = question["ID"]

    st.session_state.recent_words.append(
        word_id
    )

    if len(
        st.session_state.recent_words
    ) > RECENT_WORD_LIMIT:

        st.session_state.recent_words.pop(0)

    # Store last question

    st.session_state.last_word_id = (
        word_id
    )

    return question, choices

def update_word_history(
    email,
    word_id,
    word,
    was_correct
):
    conn = sqlite3.connect(
        "database/progress.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT attempts, correct
        FROM word_history
        WHERE email = ?
        AND word_id = ?
        """,
        (
            email,
            word_id
        )
    )

    result = cursor.fetchone()

    if result:
        attempts, correct = result
        attempts += 1

        if was_correct:
            correct += 1

        cursor.execute(
            """
            UPDATE word_history
            SET
                attempts = ?,
                correct = ?,
                last_seen = ?
            WHERE email = ?
            AND word_id = ?
            """,
            (
                attempts,
                correct,
                datetime.now(),
                email,
                word_id
            )
        )
    else:
        cursor.execute(
            """
            INSERT INTO word_history
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                email,
                word_id,
                word,
                1,
                1 if was_correct else 0,
                datetime.now()
            )
        )
    conn.commit()
    conn.close()

def load_word_history(email):
    conn = sqlite3.connect(
        "database/progress.db"
    )
    query = """
    SELECT
        word_id,
        word,
        attempts,
        correct
    FROM word_history
    WHERE email = ?
    """
    history = pd.read_sql_query(
        query,
        conn,
        params=(email,)
    )

    conn.close()

    return history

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
history = load_word_history(
    email
)
for _, row in history.iterrows():

    st.session_state.word_stats[
        row["word_id"]
    ] = {

        "word":
            row["word"],

        "attempts":
            row["attempts"],

        "correct":
            row["correct"]
    }
    
#Metrics Section
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Correct",
        st.session_state.correct_answers
    )

with col2:
    st.metric(
        "Total",
        st.session_state.total_questions
    )

with col3:

    accuracy = 0

    if st.session_state.total_questions > 0:

        accuracy = (
            st.session_state.correct_answers /
            st.session_state.total_questions * 100
        )

    st.metric(
        "Accuracy",
        f"{accuracy:.1f}%"
    )

if st.session_state.total_questions > 0:

    accuracy = (
        st.session_state.correct_answers /
        st.session_state.total_questions
    )

    st.progress(accuracy)
if st.session_state.word_stats:
    report_rows = []
    for word_id, stats in (
        st.session_state.word_stats.items()
    ):
        accuracy = (
            stats["correct"] /
            stats["attempts"] * 100
        )
        report_rows.append(
            {
                "Word": stats["word"],
                "Attempts": stats["attempts"],
                "Correct": stats["correct"],
                "Accuracy": round(
                    accuracy,
                    1
                )
            }
        )
    report_df = pd.DataFrame(
        report_rows
    )
    report_df = report_df.sort_values(
        by="Accuracy",
        ascending=True
    )

#Report word performance
    st.subheader(
        "Word Performance"
    )
    st.dataframe(report_df)

#Weak Words Section
    weak_word_ids = report_df[
        report_df["Accuracy"] < 70
    ]
    if not weak_word_ids.empty:
        st.warning(
            "Words needing review"
        )
        st.dataframe(
            weak_word_ids[
                ["Word", "Accuracy"]
            ]
        )
    review_count = len(
        weak_word_ids
    )
    st.metric(
        "Words Needing Review",
        review_count
    )
#    chart_df = report_df.set_index(
#        "Word"
#    )
#    st.subheader(
#        "Accuracy by Word"
#    )
#    st.bar_chart(
#        chart_df["Accuracy"]
#    )

if email:

    st.success(f"Welcome {email}")

    st.subheader("Word")

    st.header(word)

    selected_answer = st.radio(
        "Choose the correct definition:",
        choices,
        key=f"radio_{question_row['ID']}"
    )

    # SHOW SUBMIT ONLY BEFORE ANSWERING

    if not st.session_state.answered:

        if st.button(
            "Submit",
            key="submit_button"
        ):

            st.session_state.answered = True

            st.session_state.total_questions += 1

            word_id = question_row["ID"]

            word_text = question_row["Word"]

            if word_id not in st.session_state.word_stats:

                st.session_state.word_stats[word_id] = {
                    "word": word_text,
                    "attempts": 0,
                    "correct": 0
                }
            st.session_state.word_stats[word_id]["attempts"] += 1
            
            if selected_answer == correct_definition:

                st.session_state.word_stats[word_id]["correct"] += 1
                st.session_state.correct_answers += 1

                update_word_history(
                    email,
                    word_id,
                    word_text,
                    True
                )
                st.session_state.is_correct = True

            else:

                update_word_history(
                    email,
                    word_id,
                    word_text,
                    False
                )
                st.session_state.is_correct = False

                st.session_state.correct_answer = (
                    correct_definition
                )

            st.rerun()

    # SHOW RESULT ONLY AFTER ANSWERING

    if st.session_state.answered:

        if st.session_state.is_correct:

            st.success("✅ Correct!")

        else:

            st.error(
                f"❌ Incorrect. Correct answer: "
                f"{st.session_state.correct_answer}"
            )

        # SHOW NEXT QUESTION ONLY AFTER ANSWERING

        if st.button(
            "Next Question",
            key="next_question_button"
        ):

            question, choices = generate_question()

            st.session_state.question_row = question

            st.session_state.choices = choices

            st.session_state.answered = False

            st.session_state.is_correct = None

            st.session_state.correct_answer = None

            st.rerun()
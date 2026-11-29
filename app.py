import streamlit as st
import pandas as pd
import random
import sqlite3

from supabase import (
    create_client,
    Client
)
from datetime import datetime
DB_PATH = "progress.db"

SUPABASE_URL = (
    st.secrets["SUPABASE_URL"]
)

SUPABASE_KEY = (
    st.secrets["SUPABASE_KEY"]
)

supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)

def initialize_database():
    conn = sqlite3.connect(
        DB_PATH
    )

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT,
        vocab_id INTEGER,
        correct INTEGER,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS word_history (
        email TEXT,
        word_id INTEGER,
        word TEXT,
        attempts INTEGER,
        correct INTEGER,
        last_seen DATETIME,
        PRIMARY KEY (
            email,
            word_id
        )
    )
    """)

    conn.commit()
    conn.close()
initialize_database()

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

review_count = 0

def generate_question():

    REVIEW_THRESHOLD = 70
    RECENT_WORD_LIMIT = 5

    # Build weak-word list

    weak_word_ids = []
    study_queue_ids = []

    for word_id, stats in (
        st.session_state.word_stats.items()
    ):

        accuracy = (
            stats["correct"] /
            stats["attempts"] * 100
        )

        status = mastery_level(
            stats["attempts"],
            accuracy
        )

        if status == "Needs Review":

            weak_word_ids.append(
                word_id
            )
        if status in [
            "Needs Exposure",
            "Needs Review"
        ]:

            study_queue_ids.append(
                word_id
            )

    #Add Untested words
    for vocab_id in df["ID"]:
        if (
            vocab_id
            not in
            st.session_state.word_stats
        ):

            study_queue_ids.append(
                vocab_id
            )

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

    # Select Question logic

    study_queue_df = available_df[
        available_df["ID"].isin(
            study_queue_ids
        )
    ]

    if (
        st.session_state.get(
            "quiz_mode",
            "Adaptive"
        )
        == "Review Only"
    ):

        if not study_queue_df.empty:

            question = (
                study_queue_df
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

        use_study_queue = (
            len(study_queue_ids) > 0
            and random.random() < 0.80
        )

        if (
            use_study_queue
            and
            not study_queue_df.empty
        ):

            question = (
                study_queue_df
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
        DB_PATH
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
            (
                email,
                word_id,
                word,
                attempts,
                correct,
                last_seen
            )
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

def update_word_history_supabase(
    email,
    word_id,
    word,
    was_correct
):
    existing = (
        supabase
        .table("word_history")
        .select("*")
        .eq("email", email)
        .eq("word_id", word_id)
        .execute()
    )
    if len(existing.data) > 0:
        record = existing.data[0]

        attempts = (
            record["attempts"] + 1
        )

        correct = (
            record["correct"]
        )
        if was_correct:
            correct += 1
        supabase.table(
            "word_history"
        ).update(
            {
                "attempts": attempts,
                "correct": correct,
                "last_seen":
                    datetime.utcnow()
                    .isoformat()
            }
        ).eq(
            "email",
            email
        ).eq(
            "word_id",
            word_id
        ).execute()
    else:
        supabase.table(
            "word_history"
        ).insert(
            {
                "email": email,
                "word_id": word_id,
                "word": word,
                "attempts": 1,
                "correct": (
                    1 if was_correct else 0
                ),
                "last_seen": (
                    datetime.utcnow()
                    .isoformat()
                )
            }
        ).execute()

def load_word_history(email):

    response = (
        supabase
        .table("word_history")
        .select(
            "word_id, word, attempts, correct, last_seen"
        )
        .eq(
            "email",
            email
        )
        .execute()
    )

    return pd.DataFrame(
        response.data
    )

def load_stats_into_session(email):

    history = load_word_history(email)

    st.session_state.word_stats = {}

    for _, row in history.iterrows():

        st.session_state.word_stats[
            row["word_id"]
        ] = {

            "word": row["word"],

            "attempts":
                row["attempts"],

            "correct":
                row["correct"],

            "last_seen": row.get(
                "last_seen",
                None
            )
        }

MIN_ATTEMPTS_FOR_MASTERY = 3
def mastery_level(
    attempts,
    accuracy
):

    if attempts < MIN_ATTEMPTS_FOR_MASTERY:
        return "Needs Exposure"
    
    elif accuracy >= 90:
        return "Mastered"

    elif accuracy >= 75:
        return "Strong"

    elif accuracy >= 50:
        return "Learning"

    else:
        return "Needs Review"

def get_review_word_ids():

    weak_ids = []

    for word_id, stats in (
        st.session_state.word_stats.items()
    ):

        attempts = stats["attempts"]

        accuracy = (
            stats["correct"] /
            attempts * 100
        )

        level = mastery_level(
            attempts,
            accuracy
        )

        if level == "Needs Review":

            weak_ids.append(
                word_id
            )

    return weak_ids

def get_word_status(
    word_id
):

    if (
        word_id
        not in st.session_state.word_stats
    ):

        return {
            "attempts": 0,
            "accuracy": 0,
            "status": "Needs Exposure",
            "last_seen": None
        }

    stats = (
        st.session_state.word_stats[
            word_id
        ]
    )

    attempts = stats["attempts"]

    accuracy = (
        stats["correct"] /
        attempts * 100
    )

    status = mastery_level(
        attempts,
        accuracy
    )

    return {
        "attempts": attempts,
        "accuracy": round(
            accuracy,
            1
        ),
        "status": status,
        "last_seen": stats.get(
            "last_seen",
            None
        )
    }

#Test Supabase buttons
if st.button("Test Load History"):

    history = load_word_history(
        "test@example.com"
    )

    st.write(history.columns)

    st.dataframe(history)

if st.button(
    "Insert Test Record"
):

    response = (
        supabase
        .table("word_history")
        .insert(
            {
                "email":
                    "test@example.com",

                "word_id":
                    999,

                "word":
                    "Test Word",

                "attempts":
                    1,

                "correct":
                    1
            }
        )
        .execute()
    )

    st.success(
        "Insert Successful"
    )

    st.write(
        response.data
    )

if st.button(
    "Test Update Function"
):

    update_word_history_supabase(
        "test@example.com",
        888,
        "Practice",
        True
    )

    st.success(
        "Update ran"
    )
    
# Main
if "loaded_email" not in st.session_state:
    st.session_state.loaded_email = None

if "question_row" not in st.session_state:

    question, choices = generate_question()

    st.session_state.question_row = question
    st.session_state.choices = choices

question_row = st.session_state.question_row
choices = st.session_state.choices

word = question_row["Word"]
correct_definition = question_row["Definition"]
word_id = question_row["ID"]
word_type = (
    question_row["Type"]
    if pd.notna(
        question_row["Type"]
    )
    else "Unknown"
)
word_example = (
    question_row["Example"]
    if pd.notna(
        question_row["Example"]
    )
    else "No example available"
)
word_stats = get_word_status(
    word_id
)

st.title("PSAT/SAT Vocabulary Trainer")

email = st.text_input("Enter your email")
history = load_word_history(
    email
)
for _, row in history.iterrows():

    st.session_state.word_stats[
        row["word_id"]
    ] = {

        "word": row["word"],
        "attempts": row["attempts"],
        "correct": row["correct"],
        "last_seen": row.get(
            "last_seen",
            None
        )
    }

#Mastered Count Section
mastered_count = 0
for stats in (
    st.session_state.word_stats.values()
):

    accuracy = (
        stats["correct"] /
        stats["attempts"] * 100
    )

    if stats["attempts"] >= MIN_ATTEMPTS_FOR_MASTERY and accuracy >= 90:

        mastered_count += 1

if email:

    st.success(f"Welcome {email}")
    quiz_mode = st.radio(
        "Study Mode",
        [
            "Adaptive",
            "Review Only"
        ]
    )
    st.session_state.quiz_mode = (
        quiz_mode
    )
    if quiz_mode == "Review Only":

        st.warning(
            "Review Mode active. "
            "Words needing review "
            "will be prioritized."
        )

    if email != st.session_state.loaded_email:

        load_stats_into_session(
            email
        )

    st.session_state.loaded_email = email

    st.header(word)
    status = (
        word_stats["status"]
    )
    if status == "Mastered":
        st.success(
            "Mastered"
        )
    elif status == "Strong":
        st.info(
            "Strong"
        )
    elif status == "Learning":
        st.warning(
            "Learning"
        )
    else:
        st.error(
            "Needs Review"
        )
        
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

                update_word_history_supabase(
                    email,
                    word_id,
                    word_text,
                    True
                )
                st.session_state.is_correct = True

            else:

                update_word_history_supabase(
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

    meta1, meta2, meta3, meta4 = (
        st.columns(4)
    )
    with meta1:
        st.metric(
            "Word ID",
            word_id
        )
    with meta2:
        st.metric(
            "Attempts",
            word_stats["attempts"]
        )
    with meta3:
        st.metric(
            "Accuracy",
            f"{word_stats['accuracy']}%"
        )
    with meta4:
        last_seen = word_stats.get(
            "last_seen",
            None
        )
        st.metric(
            "Last Reviewed",
            (
                str(last_seen)[:10]
                if last_seen
                else "Never"
            )
       )
    st.subheader(word_type)
    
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

                "Attempts":
                    stats["attempts"],

                "Correct":
                    stats["correct"],

                "Accuracy":
                    round(
                        accuracy,
                        1
                    ),

                "Status":
                    mastery_level(
                        stats["attempts"],
                        accuracy
                    ),
                "Last Reviewed":
                    stats.get(
                        "last_seen",
                        None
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

    if not report_df.empty:
        review_queue = report_df[
            report_df["Status"].isin(
                [
                    "Needs Exposure",
                    "Needs Review"
                ]
            )
        ]
        review_queue = review_queue.sort_values(
            by=[
                "Accuracy",
                "Attempts"
            ],
            ascending=[
                True,
                True
            ]
        )
        review_count = len(
            review_queue
        )

#Report word performance
    st.subheader(
        "User's Word Performance"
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

    if not review_queue.empty:
        st.subheader(
            "Review Queue"
        )

        st.dataframe(
            review_queue[
                [
                    "Word",
                    "Attempts",
                    "Accuracy",
                    "Status"
                ]
            ]
        )

        
#Metrics Section
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "Session Correct",
        st.session_state.correct_answers
    )

with col2:
    st.metric(
        "Session Total",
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

with col4:

    st.metric(
        "Mastered",
        mastered_count
    )

with col5:

    st.metric(
        "Review Queue",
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

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import sqlite3
import hashlib
from datetime import date, datetime, timedelta

# ---------------------------------------------------------
# PAGE SETTINGS
# ---------------------------------------------------------
st.set_page_config(
    page_title="Personal Fitness Tracker",
    page_icon="💪",
    layout="wide"
)

DB_NAME = "fitness_tracker.db"


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------
def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)


def create_tables():
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                workout TEXT NOT NULL,
                duration INTEGER NOT NULL,
                calories INTEGER NOT NULL,
                workout_date TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS food (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                food_name TEXT NOT NULL,
                calories INTEGER NOT NULL,
                meal_type TEXT NOT NULL,
                food_date TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS water (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                glasses INTEGER NOT NULL,
                water_date TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS bmi_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                height REAL NOT NULL,
                weight REAL NOT NULL,
                bmi REAL NOT NULL,
                category TEXT NOT NULL,
                bmi_date TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS daily_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                goal_date TEXT NOT NULL,
                workout_minutes INTEGER NOT NULL,
                water_glasses INTEGER NOT NULL,
                UNIQUE(username, goal_date)
            )
        """)


create_tables()


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def run_query(query, params=(), fetch=False):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall() if fetch else None
        conn.commit()
        return rows


def get_dataframe(query, params=(), columns=None):
    rows = run_query(query, params, fetch=True)
    return pd.DataFrame(rows, columns=columns) if rows else pd.DataFrame(columns=columns)


def get_today_workout_minutes(username):
    row = run_query(
        "SELECT COALESCE(SUM(duration), 0) FROM workouts WHERE username=? AND workout_date=?",
        (username, str(date.today())),
        fetch=True
    )
    return row[0][0]


def get_today_water(username):
    row = run_query(
        "SELECT COALESCE(SUM(glasses), 0) FROM water WHERE username=? AND water_date=?",
        (username, str(date.today())),
        fetch=True
    )
    return row[0][0]


def get_bmi_category(bmi):
    if bmi < 18.5:
        return "UNDERWEIGHT", "Focus on balanced meals and healthy habits."
    elif bmi < 25:
        return "NORMAL WEIGHT", "Keep maintaining your healthy habits!"
    elif bmi < 30:
        return "OVERWEIGHT", "Regular activity and balanced nutrition may help."
    return "OBESITY", "Consider discussing your health with a qualified professional."


# ---------------------------------------------------------
# LOGIN / REGISTER
# ---------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if not st.session_state.logged_in:
    st.title("💪 Personal Fitness, Workout & Health Trend Tracker")
    st.write("Create an account or log in to track your fitness progress.")

    login_tab, register_tab = st.tabs(["🔐 Login", "📝 Create Account"])

    with login_tab:
        login_username = st.text_input("Username", key="login_username")
        login_password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login", use_container_width=True):
            user = run_query(
                "SELECT username FROM users WHERE username=? AND password=?",
                (login_username.strip(), hash_password(login_password)),
                fetch=True
            )
            if user:
                st.session_state.logged_in = True
                st.session_state.username = user[0][0]
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    with register_tab:
        new_username = st.text_input("Choose a username", key="new_username")
        new_password = st.text_input("Choose a password", type="password", key="new_password")
        confirm_password = st.text_input("Confirm password", type="password")

        if st.button("Create Account", use_container_width=True):
            username_clean = new_username.strip()
            if not username_clean or not new_password:
                st.warning("Please enter both username and password.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            elif len(new_password) < 4:
                st.warning("Please use a password with at least 4 characters.")
            else:
                try:
                    run_query(
                        "INSERT INTO users (username, password) VALUES (?, ?)",
                        (username_clean, hash_password(new_password))
                    )
                    st.success("Account created! Please log in.")
                except sqlite3.IntegrityError:
                    st.error("That username already exists.")

    st.stop()


# ---------------------------------------------------------
# MAIN APP / SIDEBAR
# ---------------------------------------------------------
username = st.session_state.username

st.sidebar.title("💪 Fitness Tracker")
st.sidebar.write(f"Welcome, **{username}**")

pages = [
    "🏠 Home",
    "👤 Personal Details",
    "📜 BMI History",
    "🏋️ Workout Tracker",
    "📋 Workout History",
    "📊 Health Analysis",
    "🎯 Daily Goals",
    "🍎 Diet Tracker",
    "💧 Water Tracker",
    "📅 Reports",
    "📈 Charts & Graphs",
    "🍽️ Food & Water Analytics"
]

page = st.sidebar.radio("Choose a page", pages)

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.rerun()


# ---------------------------------------------------------
# HOME
# ---------------------------------------------------------
if page == "🏠 Home":
    st.title("🏠 Fitness Dashboard")
    st.write("Track your workouts, food, water intake and BMI in one place.")

    total_workouts = run_query(
        "SELECT COUNT(*) FROM workouts WHERE username=?", (username,), True
    )[0][0]
    total_minutes = run_query(
        "SELECT COALESCE(SUM(duration), 0) FROM workouts WHERE username=?", (username,), True
    )[0][0]
    total_calories = run_query(
        "SELECT COALESCE(SUM(calories), 0) FROM workouts WHERE username=?", (username,), True
    )[0][0]
    today_water = get_today_water(username)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Workout Sessions", total_workouts)
    c2.metric("Workout Minutes", total_minutes)
    c3.metric("Calories Burned", total_calories)
    c4.metric("Water Today", f"{today_water} glasses")

    st.subheader("Quick actions")
    st.write("Use the sidebar to add a workout, record food, track water or calculate your BMI.")


# ---------------------------------------------------------
# PERSONAL DETAILS / BMI CALCULATOR
# ---------------------------------------------------------
elif page == "👤 Personal Details":
    st.title("👤 Personal Details & BMI Calculator")

    name = st.text_input("Enter your name")
    age = st.number_input("Enter your age", min_value=1, max_value=100, value=18)
    height = st.number_input("Height (cm)", min_value=50.0, max_value=250.0, value=170.0, step=0.5)
    weight = st.number_input("Weight (kg)", min_value=10.0, max_value=300.0, value=65.0, step=0.5)

    if st.button("Calculate BMI"):
        if not name.strip():
            st.warning("Please enter your name.")
        else:
            height_m = height / 100
            bmi = weight / (height_m ** 2)
            category, message = get_bmi_category(bmi)

            run_query("""
                INSERT INTO bmi_history
                (username, name, age, height, weight, bmi, category, bmi_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                username, name.strip(), int(age), float(height), float(weight),
                round(bmi, 2), category, datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            st.success(f"Hello, {name.strip()}!")
            st.metric("Your BMI", f"{bmi:.2f}")
            st.subheader(f"💪 {category}")
            st.write(message)

            # Python / Streamlit native progress indicator (not a circular animation)
            st.caption("BMI indicator (screening guide)")
            st.progress(min(max(bmi / 40, 0.0), 1.0))
            st.success("BMI details saved to your BMI History.")

            st.info("BMI is a screening measure, not a diagnosis. Adult BMI categories may not apply to everyone.")


# ---------------------------------------------------------
# BMI HISTORY
# ---------------------------------------------------------
elif page == "📜 BMI History":
    st.title("📜 BMI History")

    bmi_df = get_dataframe("""
        SELECT name, age, height, weight, bmi, category, bmi_date
        FROM bmi_history
        WHERE username=?
        ORDER BY id DESC
    """, (username,), ["Name", "Age", "Height (cm)", "Weight (kg)", "BMI", "Category", "Date"])

    if not bmi_df.empty:
        st.dataframe(bmi_df, use_container_width=True)
        st.metric("Total BMI Records", len(bmi_df))
    else:
        st.info("No BMI history found. Calculate your BMI first.")


# ---------------------------------------------------------
# WORKOUT TRACKER
# ---------------------------------------------------------
elif page == "🏋️ Workout Tracker":
    st.title("🏋️ Workout Tracker")

    with st.form("workout_form"):
        workout = st.selectbox(
            "Choose workout",
            ["Walking", "Running", "Cycling", "Yoga", "Gym", "Swimming", "Other"]
        )
        if workout == "Other":
            workout = st.text_input("Enter workout name")
        duration = st.number_input("Duration (minutes)", min_value=1, max_value=1000, value=30)
        calories = st.number_input("Calories burned", min_value=0, max_value=5000, value=150)
        workout_date = st.date_input("Workout date", value=date.today())
        submitted = st.form_submit_button("Save Workout")

    if submitted:
        if not str(workout).strip():
            st.warning("Please enter a workout name.")
        else:
            run_query("""
                INSERT INTO workouts (username, workout, duration, calories, workout_date)
                VALUES (?, ?, ?, ?, ?)
            """, (username, str(workout), int(duration), int(calories), str(workout_date)))
            st.success("Workout saved successfully!")


# ---------------------------------------------------------
# WORKOUT HISTORY
# ---------------------------------------------------------
elif page == "📋 Workout History":
    st.title("📋 Workout History")

    workout_df = get_dataframe("""
        SELECT workout, duration, calories, workout_date
        FROM workouts
        WHERE username=?
        ORDER BY workout_date DESC, id DESC
    """, (username,), ["Workout", "Duration (min)", "Calories", "Date"])

    if not workout_df.empty:
        st.dataframe(workout_df, use_container_width=True)
        st.metric("Total workout sessions", len(workout_df))
    else:
        st.info("No workout records found.")


# ---------------------------------------------------------
# HEALTH ANALYSIS
# ---------------------------------------------------------
elif page == "📊 Health Analysis":
    st.title("📊 Health Analysis")

    total_minutes = run_query(
        "SELECT COALESCE(SUM(duration), 0) FROM workouts WHERE username=?",
        (username,), True
    )[0][0]
    total_calories = run_query(
        "SELECT COALESCE(SUM(calories), 0) FROM workouts WHERE username=?",
        (username,), True
    )[0][0]
    average_minutes = run_query(
        "SELECT AVG(duration) FROM workouts WHERE username=?",
        (username,), True
    )[0][0]

    a, b, c = st.columns(3)
    a.metric("Total workout minutes", total_minutes)
    b.metric("Total calories burned", total_calories)
    c.metric("Average workout minutes", f"{average_minutes:.1f}" if average_minutes else "0")

    recent = get_dataframe("""
        SELECT workout_date, SUM(duration) AS minutes, SUM(calories) AS calories
        FROM workouts
        WHERE username=?
        GROUP BY workout_date
        ORDER BY workout_date DESC
        LIMIT 7
    """, (username,), ["Date", "Minutes", "Calories"])

    if not recent.empty:
        st.subheader("Recent activity")
        st.dataframe(recent, use_container_width=True)
    else:
        st.info("Add workouts to see your health analysis.")


# ---------------------------------------------------------
# DAILY GOALS
# ---------------------------------------------------------
elif page == "🎯 Daily Goals":
    st.title("🎯 Daily Goals")

    workout_goal = st.number_input("Daily workout goal (minutes)", min_value=1, max_value=600, value=30)
    water_goal = st.number_input("Daily water goal (glasses)", min_value=1, max_value=30, value=8)

    actual_workout = get_today_workout_minutes(username)
    actual_water = get_today_water(username)

    st.subheader("Today's progress")
    st.write(f"Workout: {actual_workout} / {workout_goal} minutes")
    st.progress(min(actual_workout / workout_goal, 1.0))
    st.write(f"Water: {actual_water} / {water_goal} glasses")
    st.progress(min(actual_water / water_goal, 1.0))

    if actual_workout >= workout_goal:
        st.success("Workout goal completed!")
    if actual_water >= water_goal:
        st.success("Water goal completed!")

    run_query("""
        INSERT INTO daily_goals (username, goal_date, workout_minutes, water_glasses)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(username, goal_date)
        DO UPDATE SET workout_minutes=excluded.workout_minutes,
                      water_glasses=excluded.water_glasses
    """, (username, str(date.today()), int(workout_goal), int(water_goal)))


# ---------------------------------------------------------
# DIET TRACKER
# ---------------------------------------------------------
elif page == "🍎 Diet Tracker":
    st.title("🍎 Diet Tracker")

    with st.form("food_form"):
        food_name = st.text_input("Food name")
        food_calories = st.number_input("Calories", min_value=0, max_value=5000, value=100)
        meal_type = st.selectbox("Meal", ["Breakfast", "Lunch", "Dinner", "Snack"])
        food_date = st.date_input("Date", value=date.today())
        food_submit = st.form_submit_button("Save Food")

    if food_submit:
        if not food_name.strip():
            st.warning("Please enter a food name.")
        else:
            run_query("""
                INSERT INTO food (username, food_name, calories, meal_type, food_date)
                VALUES (?, ?, ?, ?, ?)
            """, (username, food_name.strip(), int(food_calories), meal_type, str(food_date)))
            st.success("Food details saved!")

    food_df = get_dataframe("""
        SELECT food_name, calories, meal_type, food_date
        FROM food
        WHERE username=?
        ORDER BY food_date DESC, id DESC
    """, (username,), ["Food", "Calories", "Meal", "Date"])

    st.subheader("Food History")
    if not food_df.empty:
        st.dataframe(food_df, use_container_width=True)
    else:
        st.info("No food records found.")


# ---------------------------------------------------------
# WATER TRACKER
# ---------------------------------------------------------
elif page == "💧 Water Tracker":
    st.title("💧 Water Tracker")

    with st.form("water_form"):
        glasses = st.number_input("Number of glasses", min_value=1, max_value=30, value=1)
        water_date = st.date_input("Date", value=date.today())
        water_submit = st.form_submit_button("Add Water")

    if water_submit:
        run_query("""
            INSERT INTO water (username, glasses, water_date)
            VALUES (?, ?, ?)
        """, (username, int(glasses), str(water_date)))
        st.success("Water intake saved!")

    today_total = get_today_water(username)
    st.metric("Today's water intake", f"{today_total} glasses")

    water_df = get_dataframe("""
        SELECT glasses, water_date
        FROM water
        WHERE username=?
        ORDER BY water_date DESC, id DESC
    """, (username,), ["Glasses", "Date"])

    st.subheader("Water History")
    if not water_df.empty:
        st.dataframe(water_df, use_container_width=True)
    else:
        st.info("No water records found.")


# ---------------------------------------------------------
# REPORTS
# ---------------------------------------------------------
elif page == "📅 Reports":
    st.title("📅 Fitness Reports")

    period = st.selectbox("Choose report period", ["Last 7 days", "Last 30 days", "All time"])
    if period == "Last 7 days":
        start_date = date.today() - timedelta(days=6)
        date_filter = "AND workout_date >= ?"
        params = (username, str(start_date))
    elif period == "Last 30 days":
        start_date = date.today() - timedelta(days=29)
        date_filter = "AND workout_date >= ?"
        params = (username, str(start_date))
    else:
        date_filter = ""
        params = (username,)

    report_df = get_dataframe(f"""
        SELECT workout_date, COUNT(*) AS sessions,
               SUM(duration) AS total_minutes,
               SUM(calories) AS calories_burned
        FROM workouts
        WHERE username=? {date_filter}
        GROUP BY workout_date
        ORDER BY workout_date DESC
    """, params, ["Date", "Sessions", "Minutes", "Calories"])

    if not report_df.empty:
        st.dataframe(report_df, use_container_width=True)
        st.metric("Total sessions in report", int(report_df["Sessions"].sum()))
        st.metric("Total minutes in report", int(report_df["Minutes"].sum()))
        st.metric("Calories burned in report", int(report_df["Calories"].sum()))
    else:
        st.info("No workout data for this period.")


# ---------------------------------------------------------
# CHARTS & GRAPHS
# ---------------------------------------------------------
elif page == "📈 Charts & Graphs":
    st.title("📈 Charts & Graphs")

    chart_df = get_dataframe("""
        SELECT workout_date, SUM(duration) AS minutes, SUM(calories) AS calories
        FROM workouts
        WHERE username=?
        GROUP BY workout_date
        ORDER BY workout_date
    """, (username,), ["Date", "Minutes", "Calories"])

    if not chart_df.empty:
        st.subheader("Workout duration by date")
        fig, ax = plt.subplots()
        ax.bar(chart_df["Date"], chart_df["Minutes"])
        ax.set_xlabel("Date")
        ax.set_ylabel("Minutes")
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

        st.subheader("Calories burned by date")
        fig, ax = plt.subplots()
        ax.plot(chart_df["Date"], chart_df["Calories"], marker="o")
        ax.set_xlabel("Date")
        ax.set_ylabel("Calories")
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.info("Add workout records to see charts.")


# ---------------------------------------------------------
# FOOD & WATER ANALYTICS
# ---------------------------------------------------------
elif page == "🍽️ Food & Water Analytics":
    st.title("🍽️ Food & Water Analytics")

    food_total = run_query(
        "SELECT COALESCE(SUM(calories), 0) FROM food WHERE username=? AND food_date=?",
        (username, str(date.today())), True
    )[0][0]
    water_total = get_today_water(username)

    x, y = st.columns(2)
    x.metric("Food calories recorded today", food_total)
    y.metric("Water glasses today", water_total)

    meal_df = get_dataframe("""
        SELECT meal_type, SUM(calories) AS calories
        FROM food
        WHERE username=?
        GROUP BY meal_type
    """, (username,), ["Meal", "Calories"])

    if not meal_df.empty:
        st.subheader("Calories by meal")
        fig, ax = plt.subplots()
        ax.pie(meal_df["Calories"], labels=meal_df["Meal"], autopct="%1.1f%%")
        ax.axis("equal")
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.info("Add food records to see meal analytics.")

    water_daily = get_dataframe("""
        SELECT water_date, SUM(glasses) AS glasses
        FROM water
        WHERE username=?
        GROUP BY water_date
        ORDER BY water_date
    """, (username,), ["Date", "Glasses"])

    if not water_daily.empty:
        st.subheader("Water intake trend")
        fig, ax = plt.subplots()
        ax.bar(water_daily["Date"], water_daily["Glasses"])
        ax.set_xlabel("Date")
        ax.set_ylabel("Glasses")
        ax.tick_params(axis="x", rotation=45)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    else:
        st.info("Add water records to see water analytics.")
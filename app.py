import json
from datetime import datetime
from pathlib import Path

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from agents.health_crew import run_health_crew
from config import COLLECTION_NAME
from memory.profile import load_profile, save_profile
from rag.qdrant_db import insert_data, setup_collection


HISTORY_FILE = Path(__file__).resolve().parent / "memory" / "advice_history.json"


if get_script_run_ctx() is None:
    raise SystemExit("Run this app with: streamlit run app.py")


st.set_page_config(page_title="PulsePath", page_icon="H", layout="wide")


st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

        /* Global Typography & Background */
        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'SF Pro Display', sans-serif;
            color: #1e293b;
        }

        .stApp {
            background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
        }



        /* Next-Level Hero Section */
        .hero {
            background: #ffffff;
            color: #0f172a;
            border-radius: 24px;
            padding: 3.5rem 3rem;
            margin-bottom: 2.5rem;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04), inset 0 1px 0 rgba(255, 255, 255, 0.6);
            border: 1px solid rgba(0,0,0,0.03);
            position: relative;
            overflow: hidden;
            transition: transform 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
            z-index: 1;
        }

        .hero:hover {
            transform: translateY(-4px);
            box-shadow: 0 16px 50px rgba(0, 0, 0, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.6);
            border-color: rgba(16, 185, 129, 0.1);
        }



        .hero h1 {
            margin: 0;
            font-size: 3.25rem;
            font-weight: 800;
            letter-spacing: -0.04em;
            line-height: 1.1;
            position: relative;
            z-index: 1;
            color: #0f172a;
        }

        .hero p {
            margin: 1rem 0 0 0;
            font-size: 1.25rem;
            font-weight: 400;
            max-width: 600px;
            line-height: 1.5;
            position: relative;
            z-index: 1;
            color: #475569;
        }

        .eyebrow {
            display: inline-block;
            background: rgba(16, 185, 129, 0.1);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(16, 185, 129, 0.15);
            color: #047857;
            border-radius: 999px;
            padding: 0.4rem 1rem;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 1.5rem;
            position: relative;
            z-index: 1;
        }

        /* Clean White Cards */
        .score-card {
            background: #ffffff;
            border-radius: 20px;
            padding: 1.75rem;
            text-align: left;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.03);
            border: 1px solid rgba(0,0,0,0.03);
            position: relative;
            overflow: hidden;
            margin-bottom: 1rem;
        }

        .score-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.08);
            border-color: rgba(16, 185, 129, 0.2);
        }

        .score-card strong {
            color: #64748b;
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 600;
        }

        .score-card span:nth-of-type(1) {
            display: block;
            font-size: 2.25rem !important;
            font-weight: 700;
            margin: 0.5rem 0;
            background: linear-gradient(135deg, #047857 0%, #0d9488 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .score-card span:nth-of-type(2) {
            color: #94a3b8 !important;
            font-size: 0.9rem !important;
            font-weight: 400;
        }

        /* Inputs and Interactive Elements */
        .stTextInput > div > div > input,
        .stNumberInput > div > div > input,
        .stSelectbox > div > div,
        .stTextArea > div > div > textarea {
            border-radius: 12px;
            border: 1px solid #e2e8f0;
            background-color: #f8fafc;
            color: #1e293b !important;
            padding: 0.6rem 0.8rem;
            transition: all 0.2s ease;
            box-shadow: inset 0 1px 2px rgba(0,0,0,0.02);
            font-size: 1rem;
        }

        .stTextInput > div > div > input:focus,
        .stNumberInput > div > div > input:focus,
        .stSelectbox > div > div:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: #10b981;
            box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2);
            background-color: #ffffff;
        }

        /* Call-To-Action Primary Button */
        .stButton > button {
            border-radius: 12px;
            font-family: 'Inter', sans-serif;
            font-weight: 500;
            font-size: 1rem;
            border: 1px solid rgba(0,0,0,0.08) !important;
            background: #ffffff !important;
            box-shadow: 0 2px 5px rgba(0,0,0,0.02) !important;
            color: #334155 !important;
            transition: all 0.2s ease !important;
            padding: 0.6rem 1.2rem !important;
        }

        .stButton > button:hover {
            border-color: rgba(16, 185, 129, 0.4) !important;
            color: #047857 !important;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.1) !important;
        }

        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #047857 0%, #10b981 100%) !important;
            color: #ffffff !important;
            border: none !important;
            box-shadow: 0 4px 15px rgba(16, 185, 129, 0.25) !important;
            font-weight: 600 !important;
        }

        .stButton > button[kind="primary"]:hover {
            box-shadow: 0 6px 20px rgba(16, 185, 129, 0.35) !important;
            transform: translateY(-2px) !important;
        }

        /* Premium Sidebar Styling */
        [data-testid="stSidebar"] {
            background-color: #ffffff !important;
            border-right: 1px solid rgba(0,0,0,0.04) !important;
            box-shadow: 4px 0 24px rgba(0,0,0,0.03) !important;
        }
        
        [data-testid="stSidebarHeader"], [data-testid="stSidebarUserContent"] {
            padding: 2.5rem 1.75rem !important;
        }
        
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
            color: #064e3b !important;
            font-weight: 700 !important;
        }

        /* Metric Styling Overrides */
        [data-testid="stMetricValue"] {
            font-size: 2rem !important;
            font-weight: 700 !important;
            color: #0f172a !important;
        }
        
        [data-testid="stMetricLabel"] {
            font-weight: 500 !important;
            color: #64748b !important;
            font-size: 0.9rem !important;
        }
        
        [data-testid="stHeader"] {
            background-color: transparent !important;
        }

        /* Base Typography Overrides for Streamlit default tags which might be left over */
        p, span, div, label {
            color: #334155;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


GOAL_OPTIONS = ["General wellness", "Fat loss", "Muscle gain", "Improve stamina", "Better sleep"]


def _set_draft_query(text):
    st.session_state.draft_query = text


def _goal_index(goal):
    try:
        return GOAL_OPTIONS.index(goal)
    except ValueError:
        return 0


@st.cache_resource(show_spinner="Preparing cloud knowledge base...")
def bootstrap_knowledge_base():
    setup_collection()
    return insert_data()


def load_history():
    if not HISTORY_FILE.exists():
        return []

    try:
        content = HISTORY_FILE.read_text(encoding="utf-8").strip()
        if not content:
            return []
        return json.loads(content)
    except (OSError, json.JSONDecodeError):
        return []


def save_history(entries):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(entries, indent=2), encoding="utf-8")


def compute_health_scores(profile):
    sleep = float(profile.get("sleep", 7.0))
    steps = int(profile.get("steps", 6000))
    age = int(profile.get("age", 25))
    weight = float(profile.get("weight", 70.0))
    height_cm = float(profile.get("height_cm", 170.0))

    sleep_score = max(0, min(100, int((sleep / 8.0) * 100)))
    activity_score = max(0, min(100, int((steps / 10000) * 100)))

    bmi = None
    weight_score = 70
    if height_cm > 0:
        bmi = round(weight / ((height_cm / 100) ** 2), 1)
        if 18.5 <= bmi <= 24.9:
            weight_score = 90
        elif 25 <= bmi <= 29.9:
            weight_score = 70
        elif bmi >= 30:
            weight_score = 55
        else:
            weight_score = 65

    age_score = 90 if age < 40 else 80 if age < 55 else 70

    overall = int((sleep_score * 0.3) + (activity_score * 0.3) + (weight_score * 0.25) + (age_score * 0.15))

    return {
        "overall": max(0, min(100, overall)),
        "sleep": sleep_score,
        "activity": activity_score,
        "weight": weight_score,
        "age": age_score,
        "bmi": bmi,
    }


def build_action_plan(nutrition_text, fitness_text, risks):
    lines = []
    lines.append("1. Nutrition focus: " + nutrition_text)
    lines.append("2. Fitness focus: " + fitness_text)

    if risks:
        lines.append("3. Risk watch: " + "; ".join(risks))
    else:
        lines.append("3. Risk watch: No major risk flags from the current profile and query.")

    lines.append("4. Cadence: Follow this plan for 7 days, then reassess sleep, steps, and symptoms.")
    return "\n".join(lines)


def agent_answer(agent_payload):
    if isinstance(agent_payload, dict):
        return agent_payload.get("answer", "")
    return str(agent_payload)


def agent_confidence(agent_payload):
    if isinstance(agent_payload, dict):
        return float(agent_payload.get("confidence", 0.0) or 0.0)
    return 0.0


def agent_rationale(agent_payload):
    if isinstance(agent_payload, dict):
        return agent_payload.get("rationale", "")
    return ""


def agent_follow_up(agent_payload):
    if isinstance(agent_payload, dict):
        return agent_payload.get("follow_up", []) or []
    return []


def agent_risks(agent_payload):
    if isinstance(agent_payload, dict):
        return agent_payload.get("risks", []) or []
    if isinstance(agent_payload, list):
        return agent_payload
    return []


def confidence_label(value):
    if value >= 0.8:
        return "High"
    if value >= 0.6:
        return "Moderate"
    return "Low"


try:
    seeded_docs = bootstrap_knowledge_base()
except Exception as exc:
    st.error(f"Unable to connect to Qdrant Cloud: {exc}")
    st.stop()


if "advice_history" not in st.session_state:
    st.session_state.advice_history = load_history()

if "draft_query" not in st.session_state:
    st.session_state.draft_query = ""

profile = load_profile()
scores = compute_health_scores(profile)

st.markdown(
    """
    <div class="hero">
        <div class="eyebrow">Cloud RAG + specialist agents</div>
        <h1>PulsePath</h1>
        <p>Cloud-backed RAG, profile intelligence, and practical action plans for better daily health outcomes.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Profile Studio")
    with st.form("profile_form"):
        age = st.number_input("Age", min_value=1, max_value=100, value=int(profile.get("age", 25)))
        weight = st.number_input("Weight (kg)", min_value=20.0, max_value=250.0, value=float(profile.get("weight", 70.0)))
        height_cm = st.number_input("Height (cm)", min_value=80.0, max_value=230.0, value=float(profile.get("height_cm", 170.0)))
        sleep = st.number_input("Sleep hours", min_value=0.0, max_value=14.0, value=float(profile.get("sleep", 7.0)), step=0.5)
        steps = st.number_input("Daily steps", min_value=0, max_value=40000, value=int(profile.get("steps", 6000)), step=500)
        goal = st.selectbox(
            "Primary goal",
            GOAL_OPTIONS,
            index=_goal_index(profile.get("goal", "General wellness")),
        )

        save_profile_button = st.form_submit_button("Save Profile", use_container_width=True)

    if save_profile_button:
        profile = {
            "age": age,
            "weight": weight,
            "height_cm": height_cm,
            "sleep": sleep,
            "steps": steps,
            "goal": goal,
        }
        save_profile(profile)
        scores = compute_health_scores(profile)
        st.success("Profile updated")

    st.divider()
    st.metric("Knowledge docs", seeded_docs)
    st.metric("Overall Health Score", f"{scores['overall']}/100")
    st.caption(f"Collection: {COLLECTION_NAME}")


advisor_tab, history_tab = st.tabs(["Advisor", "History"])

with advisor_tab:
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f"<div class='score-card'><strong>Overall Readiness</strong><br><span style='font-size:1.35rem'>{scores['overall']}/100</span><br><span style='color:#4f6472;font-size:0.82rem;'>Composite health readiness</span></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='score-card'><strong>Sleep</strong><br><span style='font-size:1.35rem'>{scores['sleep']}/100</span><br><span style='color:#4f6472;font-size:0.82rem;'>Recovery quality</span></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='score-card'><strong>Activity</strong><br><span style='font-size:1.35rem'>{scores['activity']}/100</span><br><span style='color:#4f6472;font-size:0.82rem;'>Movement momentum</span></div>", unsafe_allow_html=True)
    bmi_label = f"BMI {scores['bmi']}" if scores["bmi"] is not None else "BMI n/a"
    c4.markdown(f"<div class='score-card'><strong>Body Metric</strong><br><span style='font-size:1.35rem'>{bmi_label}</span><br><span style='color:#4f6472;font-size:0.82rem;'>Useful context, not a diagnosis</span></div>", unsafe_allow_html=True)

    left, right = st.columns([1.05, 0.95])
    with left:
        st.subheader("Snapshot")
        c_sleep, c_activity, c_weight = st.columns(3)
        c_sleep.metric("Sleep", f"{scores['sleep']}/100")
        c_activity.metric("Activity", f"{scores['activity']}/100")
        c_weight.metric("Body metric", f"{scores['weight']}/100")
        st.progress(scores["sleep"])
        st.progress(scores["activity"])
        st.progress(scores["weight"])
    with right:
        st.subheader("Today at a glance")
        st.info(f"Goal: {profile.get('goal', 'General wellness')}")
        st.info(f"Readiness band: {confidence_label(scores['overall'] / 100)}")
        st.write("Suggested focus:")
        focus_text = "Sleep and recovery" if scores["sleep"] < 70 else "Maintain momentum"
        if scores["activity"] < 60:
            focus_text = "Increase daily movement"
        st.success(focus_text)
        if scores["bmi"] is not None:
            st.write(f"Estimated BMI: {scores['bmi']}")

    st.subheader("Ask for a focused plan")
    q1, q2, q3 = st.columns(3)
    q1.button(
        "Fat loss strategy",
        key="prompt_fat_loss",
        use_container_width=True,
        on_click=_set_draft_query,
        args=("I want to lose body fat while keeping muscle.",),
    )
    q2.button(
        "Sleep and recovery",
        key="prompt_sleep",
        use_container_width=True,
        on_click=_set_draft_query,
        args=("How can I improve recovery and sleep quality this week?",),
    )
    q3.button(
        "Strength progression",
        key="prompt_strength",
        use_container_width=True,
        on_click=_set_draft_query,
        args=("Build me a safe strength progression plan for this month.",),
    )

    query = st.text_area(
        "Describe your goal or concern",
        placeholder="Example: I sit for long hours and feel low energy. What should I fix first?",
        key="draft_query",
    )

    if st.button("Generate Pro Advice", type="primary", key="generate_advice", use_container_width=True):
        if not query.strip():
            st.warning("Enter a query to generate advice.")
        else:
            current_profile = load_profile()
            current_scores = compute_health_scores(current_profile)
            try:
                with st.spinner("Running multi-agent analysis..."):
                    crew_result = run_health_crew(query, current_profile)
                    medical = crew_result["medical"]
                    nutrition = crew_result["nutrition"]
                    fitness = crew_result["fitness"]
                    risks = crew_result["risks"]
                    crew_summary = crew_result["summary"]
            except Exception as exc:
                st.error(f"Could not generate advice: {exc}")
            else:
                med_answer = agent_answer(medical)
                med_confidence = agent_confidence(medical)
                med_rationale = agent_rationale(medical)
                med_follow_up = agent_follow_up(medical)
                nutrition_answer = agent_answer(nutrition)
                nutrition_confidence = agent_confidence(nutrition)
                nutrition_rationale = agent_rationale(nutrition)
                nutrition_follow_up = agent_follow_up(nutrition)
                fitness_answer = agent_answer(fitness)
                fitness_confidence = agent_confidence(fitness)
                fitness_rationale = agent_rationale(fitness)
                fitness_follow_up = agent_follow_up(fitness)
                risk_items = agent_risks(risks)
                risk_confidence = agent_confidence(risks)
                risk_rationale = agent_rationale(risks)

                left, right = st.columns([1.2, 1])

                with left:
                    st.subheader("Crew summary")
                    st.write(crew_summary or "No synthesis returned.")

                    st.subheader("Medical guidance")
                    st.write(med_answer or "No response returned.")
                    st.caption(f"Confidence: {confidence_label(med_confidence)} ({med_confidence:.0%})")
                    if med_rationale:
                        st.caption(f"Why: {med_rationale}")
                    if med_follow_up:
                        st.write("Follow-up:")
                        for item in med_follow_up:
                            st.write(f"- {item}")

                    st.subheader("7-day action plan")
                    st.markdown(build_action_plan(nutrition_answer, fitness_answer, risk_items))

                    st.subheader("Nutrition")
                    st.write(nutrition_answer)
                    st.caption(f"Confidence: {confidence_label(nutrition_confidence)} ({nutrition_confidence:.0%})")
                    if nutrition_rationale:
                        st.caption(f"Why: {nutrition_rationale}")
                    if nutrition_follow_up:
                        st.write("Follow-up:")
                        for item in nutrition_follow_up:
                            st.write(f"- {item}")

                    st.subheader("Fitness")
                    st.write(fitness_answer)
                    st.caption(f"Confidence: {confidence_label(fitness_confidence)} ({fitness_confidence:.0%})")
                    if fitness_rationale:
                        st.caption(f"Why: {fitness_rationale}")
                    if fitness_follow_up:
                        st.write("Follow-up:")
                        for item in fitness_follow_up:
                            st.write(f"- {item}")

                with right:
                    st.subheader("Signals")
                    signal_cols = st.columns(3)
                    signal_cols[0].metric("Medical", f"{med_confidence:.0%}")
                    signal_cols[1].metric("Nutrition", f"{nutrition_confidence:.0%}")
                    signal_cols[2].metric("Fitness", f"{fitness_confidence:.0%}")

                    st.subheader("Risks")
                    if risk_items:
                        for item in risk_items:
                            st.warning(item)
                    else:
                        st.success("No major risks")

                    if risk_rationale:
                        st.caption(f"Risk rationale: {risk_rationale}")

                    st.subheader("Retrieved context")
                    context_items = medical.get("context", []) if isinstance(medical, dict) else []
                    if context_items:
                        for item in context_items:
                            st.write(f"- {item}")
                    else:
                        st.info("No matching context retrieved.")

                entry = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "query": query.strip(),
                    "overall_score": current_scores["overall"],
                    "medical": med_answer,
                    "nutrition": nutrition_answer,
                    "fitness": fitness_answer,
                    "risks": risk_items,
                    "confidence": {
                        "medical": med_confidence,
                        "nutrition": nutrition_confidence,
                        "fitness": fitness_confidence,
                        "risk": risk_confidence,
                    },
                }
                st.session_state.advice_history.append(entry)
                save_history(st.session_state.advice_history)

with history_tab:
    st.subheader("Advice history")
    if not st.session_state.advice_history:
        st.info("No history yet. Generate advice to start building your timeline.")
    else:
        action_col1, action_col2 = st.columns(2)
        if action_col1.button("Clear history", key="clear_history", use_container_width=True):
            st.session_state.advice_history = []
            save_history([])
            st.success("History cleared")

        action_col2.download_button(
            "Export history",
            data=json.dumps(st.session_state.advice_history, indent=2),
            file_name="advice_history.json",
            mime="application/json",
            use_container_width=True,
            key="download_history",
        )

        for idx, item in enumerate(reversed(st.session_state.advice_history[-12:]), start=1):
            with st.expander(f"{idx}. {item.get('timestamp', 'Unknown time')} - {item.get('query', 'No query')}"):
                st.write("Overall score:", item.get("overall_score", "n/a"))
                st.write("Medical:", item.get("medical", ""))
                st.write("Nutrition:", item.get("nutrition", ""))
                st.write("Fitness:", item.get("fitness", ""))
                risks = item.get("risks", [])
                st.write("Risks:", "; ".join(risks) if risks else "No major risks")

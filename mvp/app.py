"""Streamlit UI with two modes: AI chat and a classic form.

Both modes use the same eligibility engine.
Usage: streamlit run mvp/app.py
"""
import streamlit as st

from agent import run_turn
from eligibility import find_schemes

STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
    "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
    "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh",
    "Uttarakhand", "West Bengal", "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir", "Ladakh",
    "Lakshadweep", "Puducherry",
]
OCCUPATIONS = ["student", "farmer", "salaried", "self_employed", "street_vendor",
               "artisan", "unorganised_worker", "unemployed", "homemaker", "other"]
CATEGORIES = ["general", "obc", "sc", "st", "ews"]
YES_NO = {"Skip / not sure": None, "Yes": True, "No": False}


def init_state():
    """Create session keys once. Streamlit reruns this script on every interaction."""
    defaults = {"messages": [], "chat_profile": {}, "last_trace": [],
                "form_result": None, "form_profile": {}}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def label(value):
    return "Skip" if value is None else str(value).replace("_", " ").title()


def render_results(result):
    """Show the eligibility engine output."""
    eligible = result["eligible"]
    st.subheader(f"Eligible schemes ({len(eligible)})")
    if not eligible:
        st.write("No confirmed matches yet. Try adding more details.")
    for scheme in eligible:
        with st.expander(scheme["name"]):
            st.markdown(f"**Benefit:** {scheme['benefit']}")
            st.markdown("**Documents:** " + ", ".join(scheme["documents"]))
            if scheme["extra_conditions"]:
                st.markdown("**Also check:**")
                for condition in scheme["extra_conditions"]:
                    st.markdown(f"- {condition}")
            st.markdown(f"[Official source]({scheme['source_url']})")

    if result["need_info"]:
        with st.expander(f"Need more information ({len(result['need_info'])})"):
            for scheme in result["need_info"]:
                st.markdown(f"- **{scheme['name']}**: needs {', '.join(scheme['missing'])}")

    if result["not_eligible"]:
        with st.expander(f"Not eligible ({len(result['not_eligible'])})"):
            for scheme in result["not_eligible"]:
                st.markdown(f"- **{scheme['name']}**: " + "; ".join(scheme["reasons"]))


def chat_tab():
    left, right = st.columns([2, 1])

    with right:
        st.subheader("Profile understood by AI")
        st.json(st.session_state.chat_profile)
        if st.session_state.last_trace:
            with st.expander("Tool calls in the last reply"):
                for call in st.session_state.last_trace:
                    st.code(f"{call['tool']}({call['args']})")
        if st.button("Start over"):
            for key in ("messages", "chat_profile", "last_trace"):
                st.session_state.pop(key, None)
            st.rerun()

    with left:
        for message in st.session_state.messages:
            # History also holds tool-call and tool-result messages; show only the visible ones
            if message["role"] in ("user", "assistant") and message.get("content"):
                st.chat_message(message["role"]).write(message["content"])

        prompt = st.chat_input("e.g. I am 24, a farmer from Bihar, I don't pay income tax")
        if prompt:
            st.session_state.messages.append({"role": "user", "content": prompt})
            trace = []
            with st.spinner("Thinking..."):
                run_turn(st.session_state.messages, st.session_state.chat_profile, trace)
            st.session_state.last_trace = trace
            st.rerun()


def form_tab():
    with st.form("profile_form"):
        col1, col2 = st.columns(2)
        with col1:
            age = st.number_input("Age", min_value=0, max_value=120, value=None, step=1)
            gender = st.selectbox("Gender", [None, "male", "female", "other"], format_func=label)
            state = st.selectbox("State / UT", [None] + STATES, format_func=label)
            occupation = st.selectbox("Occupation", [None] + OCCUPATIONS, format_func=label)
            category = st.selectbox("Social category", [None] + CATEGORIES,
                                    format_func=lambda c: "Skip" if c is None else c.upper())
            annual_income = st.number_input("Annual family income (Rs)", min_value=0,
                                            value=None, step=10000)
            monthly_income = st.number_input("Your own monthly income (Rs)", min_value=0,
                                             value=None, step=1000)
        with col2:
            tax = st.selectbox("Pays income tax?", list(YES_NO))
            epfo = st.selectbox("PF/ESIC deducted from salary?", list(YES_NO))
            girl = st.selectbox("Has a daughter under 10?", list(YES_NO))
            pregnant = st.selectbox("Currently pregnant?", list(YES_NO))
            house = st.selectbox("Family owns a pucca house?", list(YES_NO))
            lpg = st.selectbox("Household has an LPG connection?", list(YES_NO))

        submitted = st.form_submit_button("Find schemes")

    if submitted:
        raw = {
            "age": age, "gender": gender, "state": state, "occupation": occupation,
            "category": category, "annual_family_income": annual_income,
            "monthly_income": monthly_income,
            "income_tax_payer": YES_NO[tax], "epfo_member": YES_NO[epfo],
            "has_girl_child_under_10": YES_NO[girl], "is_pregnant": YES_NO[pregnant],
            "owns_pucca_house": YES_NO[house], "has_lpg_connection": YES_NO[lpg],
        }
        # Keep only the fields the user actually filled in
        profile = {k: (int(v) if isinstance(v, float) else v) for k, v in raw.items() if v is not None}
        st.session_state.form_profile = profile
        st.session_state.form_result = find_schemes(profile)

    if st.session_state.form_result:
        render_results(st.session_state.form_result)


st.set_page_config(page_title="Yojana Saathi", layout="wide")
init_state()

st.title("Yojana Saathi")
st.caption("Find government schemes you may be eligible for. Use the AI chat or the classic form.")
st.info("This demo uses a free AI tier. Please do not enter real personal data "
        "such as Aadhaar numbers or phone numbers.")

tab_chat, tab_form = st.tabs(["AI Chat", "Form"])
with tab_chat:
    chat_tab()
with tab_form:
    form_tab()
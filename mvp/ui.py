"""Streamlit UI: theme, step-by-step wizard, result cards and the AI chat tab."""
import html

import streamlit as st

from agent import run_turn
from eligibility import find_schemes
from wizard_logic import (FIELDS, STEP_BY_KEY, next_step_key, prev_step_key,
                          step_fields, visible_steps)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap');

:root {
  --ink: #0b1220; --muted: #5b6475; --line: #e6e4dd; --paper: #fbfaf7;
  --card: #ffffff; --accent: #1f4fd8; --accent-soft: #eaf0ff; --chip: #f1efe8;
}
html, body, .stApp { font-family: 'Inter', system-ui, sans-serif; color: var(--ink); }
.stApp { background: var(--paper); }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 760px; padding-top: 2rem; padding-bottom: 4rem; }

/* Hero */
.eyebrow { font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase;
           color: var(--muted); font-weight: 600; }
.hero h1 { font-size: 2.5rem; line-height: 1.1; font-weight: 600;
           letter-spacing: -0.02em; margin: 0.5rem 0; }
.hero h1 em, .result-head em { font-family: 'Instrument Serif', serif; font-style: italic;
           font-weight: 400; color: var(--accent); }
.hero p { color: var(--muted); font-size: 1.05rem; margin: 0 0 0.4rem; max-width: 34rem; }
.fine { color: var(--muted); font-size: 0.8rem; margin: 0.3rem 0; }

/* Stepper */
.stepper { display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem; margin: 1.2rem 0 0.4rem; }
.step { display: flex; align-items: center; gap: 0.45rem; font-size: 0.85rem; color: var(--muted);
        padding: 0.25rem 0.75rem 0.25rem 0.3rem; border-radius: 999px; }
.step .n { display: inline-flex; align-items: center; justify-content: center; width: 1.45rem;
           height: 1.45rem; border-radius: 50%; border: 1px solid var(--line);
           font-size: 0.72rem; background: var(--card); }
.step.active { color: var(--ink); background: var(--accent-soft); font-weight: 500; }
.step.active .n { background: var(--accent); border-color: var(--accent); color: #fff; }
.step.done .n { background: var(--ink); border-color: var(--ink); color: #fff; }
.sep { color: #c9c6bc; }
.progress-note { color: var(--muted); font-size: 0.8rem; margin-bottom: 0.5rem; }

/* Form card */
[data-testid="stForm"] { background: var(--card); border: 1px solid var(--line); border-radius: 18px;
                         padding: 1.5rem; box-shadow: 0 1px 2px rgba(11, 18, 32, 0.04); }
.q-title { font-size: 1.35rem; font-weight: 600; letter-spacing: -0.01em; margin: 0; }
.q-sub { color: var(--muted); font-size: 0.92rem; margin: 0.2rem 0 1rem; }

/* Inputs and buttons */
[data-baseweb="input"] { border-radius: 12px; }
[data-baseweb="select"] div { border-radius: 12px; }
.stButton button, [data-testid="stFormSubmitButton"] button {
  border-radius: 999px; padding: 0.5rem 1.4rem; font-weight: 500;
  border: 1px solid var(--line); background: var(--card); color: var(--ink); }
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"],
.stButton button[kind="primary"] { background: var(--ink); color: #fff; border-color: var(--ink); }
[data-testid="stBaseButton-pills"], [data-testid="stBaseButton-pillsActive"] {
  border-radius: 999px; padding: 0.35rem 0.95rem; }
[data-testid="stBaseButton-pillsActive"] { background: var(--accent-soft);
  border-color: var(--accent); color: var(--accent); }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 1.4rem; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { padding: 0.5rem 0; font-weight: 500; color: var(--muted); }
.stTabs [aria-selected="true"] { color: var(--ink); }
.stTabs [data-baseweb="tab-highlight"] { background: var(--ink); }

/* Results */
.result-head { font-size: 1.9rem; font-weight: 600; letter-spacing: -0.02em; margin: 0.8rem 0 0.2rem; }
.scheme { background: var(--card); border: 1px solid var(--line); border-radius: 16px;
          padding: 1.1rem 1.3rem; margin: 0.7rem 0; }
.scheme h4 { margin: 0 0 0.3rem; font-size: 1.05rem; font-weight: 600; }
.scheme .label { font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase;
                 color: var(--muted); font-weight: 600; margin: 0.8rem 0 0.2rem; }
.chip { display: inline-block; font-size: 0.78rem; padding: 0.15rem 0.65rem; border-radius: 999px;
        background: var(--chip); color: var(--muted); margin: 0.15rem 0.3rem 0.15rem 0; }
.note { border-left: 2px solid var(--line); padding-left: 0.8rem; color: var(--muted);
        font-size: 0.88rem; margin-top: 0.7rem; }
.note ul { margin: 0.2rem 0 0; padding-left: 1.1rem; }
a.src { font-size: 0.85rem; color: var(--accent); text-decoration: none; font-weight: 500; }

/* Chat */
[data-testid="stChatMessage"] { background: var(--card); border: 1px solid var(--line);
                                border-radius: 16px; padding: 0.8rem 1rem; }
</style>
"""

BOOL_TEXT = {
    "income_tax_payer": ("Pays income tax", "Does not pay income tax"),
    "epfo_member": ("Has PF / ESIC", "No PF / ESIC"),
    "has_girl_child_under_10": ("Daughter under 10", "No daughter under 10"),
    "is_pregnant": ("Pregnant", "Not pregnant"),
    "owns_pucca_house": ("Owns a pucca house", "No pucca house"),
    "has_lpg_connection": ("Has LPG connection", "No LPG connection"),
}


def init_state():
    """Create session keys once. Streamlit reruns the whole script on every click."""
    defaults = {"messages": [], "chat_profile": {}, "wiz_profile": {}, "wiz_step": "basics"}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    st.markdown(
        '<div class="hero">'
        '<div class="eyebrow">Yojana Saathi</div>'
        '<h1>Find the schemes <em>made for you</em></h1>'
        '<p>Answer a few quick questions. We only ask what matters for you.</p>'
        '<div class="fine">This demo uses a free AI tier. Please do not enter Aadhaar numbers, '
        'phone numbers or other personal data.</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def stepper(steps, current_key):
    """Breadcrumb-style progress: done steps, the current step, and what is coming."""
    keys = [s["key"] for s in steps]
    current = keys.index(current_key) if current_key in keys else len(keys)
    parts = []
    for i, step in enumerate(steps):
        state = "done" if i < current else ("active" if i == current else "")
        mark = "\u2713" if state == "done" else f"{i + 1:02d}"
        parts.append(f'<div class="step {state}"><span class="n">{mark}</span>'
                     f'{html.escape(step["title"])}</div>')
        parts.append('<span class="sep">\u203a</span>')
    final = "active" if current_key == "results" else ""
    parts.append(f'<div class="step {final}"><span class="n">\u2605</span>Results</div>')
    st.markdown(f'<div class="stepper">{"".join(parts)}</div>', unsafe_allow_html=True)


def chip_text(field, value):
    if field == "age":
        return f"Age {value}"
    if field in ("annual_family_income", "monthly_income"):
        name = "Family income" if field == "annual_family_income" else "Monthly income"
        return f"{name} Rs {value:,}"
    if field in BOOL_TEXT:
        return BOOL_TEXT[field][0 if value else 1]
    labels = FIELDS.get(field, {}).get("labels", {})
    return labels.get(value, str(value))


def chips(profile, title):
    """Small tags that summarise what we know about the user."""
    if not profile:
        return
    items = "".join(f'<span class="chip">{html.escape(chip_text(f, v))}</span>'
                    for f, v in profile.items())
    st.markdown(f'<div class="fine">{html.escape(title)}</div><div>{items}</div>',
                unsafe_allow_html=True)


def scheme_cards(result):
    """Show the eligibility engine output as clean cards."""
    eligible = result["eligible"]
    noun = "scheme" if len(eligible) == 1 else "schemes"
    st.markdown(f'<div class="result-head">{len(eligible)} {noun} <em>match you</em></div>',
                unsafe_allow_html=True)
    if not eligible:
        st.caption("No confirmed matches yet. Answer a few more questions to unlock more.")

    for scheme in eligible:
        docs = "".join(f'<span class="chip">{html.escape(d)}</span>' for d in scheme["documents"])
        notes = "".join(f"<li>{html.escape(c)}</li>" for c in scheme["extra_conditions"])
        notes_html = f'<div class="note">Also check:<ul>{notes}</ul></div>' if notes else ""
        st.markdown(
            '<div class="scheme">'
            f'<h4>{html.escape(scheme["name"])}</h4>'
            f'<div>{html.escape(scheme["benefit"])}</div>'
            f'<div class="label">Documents</div>{docs}'
            f'{notes_html}'
            f'<div style="margin-top:0.8rem"><a class="src" href="{html.escape(scheme["source_url"])}" '
            'target="_blank">Official source \u2192</a></div>'
            '</div>',
            unsafe_allow_html=True,
        )

    if result["need_info"]:
        with st.expander(f"{len(result['need_info'])} more schemes need extra details"):
            for scheme in result["need_info"]:
                needs = ", ".join(f.replace("_", " ") for f in scheme["missing"])
                st.markdown(f"- **{scheme['name']}**: needs {needs}")

    if result["not_eligible"]:
        with st.expander(f"{len(result['not_eligible'])} schemes you do not qualify for"):
            for scheme in result["not_eligible"]:
                st.markdown(f"- **{scheme['name']}**: " + "; ".join(scheme["reasons"]))


def ask(field, current):
    """Render one question and return the answer (None means not answered)."""
    spec = FIELDS[field]
    key = f"wiz_{field}"
    help_text = spec.get("help")

    if spec["kind"] == "number":
        return st.number_input(spec["label"], min_value=spec["min"], max_value=spec.get("max"),
                               value=current, step=spec["step"], key=key, help=help_text)

    if spec["kind"] == "yesno":
        default = {True: "Yes", False: "No"}.get(current)
        picked = st.pills(spec["label"], ["Yes", "No"], selection_mode="single",
                          default=default, key=key, help=help_text)
        return {"Yes": True, "No": False}.get(picked)

    options = spec["options"]
    if len(options) > 12:  # long lists such as states use a dropdown
        index = options.index(current) if current in options else None
        return st.selectbox(spec["label"], options, index=index,
                            placeholder="Select...", key=key, help=help_text)

    labels = spec.get("labels", {})
    return st.pills(spec["label"], options, selection_mode="single", default=current,
                    format_func=lambda option: labels.get(option, str(option)),
                    key=key, help=help_text)


def render_wizard_results():
    s = st.session_state
    stepper(visible_steps(s.wiz_profile), "results")
    chips(s.wiz_profile, "Based on your answers")
    scheme_cards(find_schemes(s.wiz_profile))

    left, right = st.columns(2)
    if left.button("Edit my answers"):
        s.wiz_step = "basics"
        st.rerun()
    if right.button("Start over"):
        s.wiz_profile = {}
        s.wiz_step = "basics"
        st.rerun()


def render_wizard():
    s = st.session_state
    profile = s.wiz_profile

    if s.wiz_step == "results":
        render_wizard_results()
        return

    step = STEP_BY_KEY[s.wiz_step]
    steps = visible_steps(profile)
    keys = [x["key"] for x in steps]
    position = keys.index(step["key"]) + 1 if step["key"] in keys else 1

    stepper(steps, step["key"])
    st.markdown(f'<div class="progress-note">Step {position} of {len(steps)}</div>',
                unsafe_allow_html=True)

    fields = step_fields(step, profile)
    with st.form(f"wizard_{step['key']}"):
        st.markdown(f'<div class="q-title">{html.escape(step["title"])}</div>'
                    f'<div class="q-sub">{html.escape(step["subtitle"])}</div>',
                    unsafe_allow_html=True)
        answers = {field: ask(field, profile.get(field)) for field in fields}

        back_col, skip_col, next_col = st.columns([1, 1, 2])
        back = back_col.form_submit_button(
            "Back", disabled=prev_step_key(profile, step["key"]) is None)
        skip = skip_col.form_submit_button("Skip")
        go = next_col.form_submit_button("Continue", type="primary")

    if back or skip or go:
        if not skip:
            for field, value in answers.items():
                if value is None:
                    profile.pop(field, None)
                else:
                    profile[field] = value
        if back:
            s.wiz_step = prev_step_key(profile, step["key"])
        else:
            s.wiz_step = next_step_key(profile, step["key"]) or "results"
        st.rerun()


def render_chat():
    s = st.session_state
    if not s.messages:
        st.markdown('<p class="fine">Try: "I am 24, a farmer from Bihar, I do not pay income tax"</p>',
                    unsafe_allow_html=True)
    chips(s.chat_profile, "What I understood so far")

    for message in s.messages:
        # History also holds tool-call and tool-result messages; show only the visible ones
        if message["role"] in ("user", "assistant") and message.get("content"):
            st.chat_message(message["role"]).write(message["content"])

    prompt = st.chat_input("Tell me about yourself in Hindi, Hinglish or English")
    if prompt:
        s.messages.append({"role": "user", "content": prompt})
        try:
            with st.spinner("Thinking..."):
                run_turn(s.messages, s.chat_profile)
        except Exception:
            st.error("The AI is busy right now (free-tier limit). Please wait a minute and try again.")
            s.messages.pop()  # remove the unanswered message so the history stays consistent
        else:
            st.rerun()

    if s.messages and st.button("Start over", key="chat_reset"):
        s.messages = []
        s.chat_profile = {}
        st.rerun()
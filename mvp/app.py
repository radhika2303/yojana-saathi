"""Yojana Saathi: entry point.

Usage: streamlit run mvp/app.py
"""
import streamlit as st

from ui import apply_theme, hero, init_state, render_chat, render_wizard

st.set_page_config(page_title="Yojana Saathi", layout="centered")
apply_theme()
init_state()
hero()

tab_form, tab_chat = st.tabs(["Guided form", "AI chat"])
with tab_form:
    render_wizard()
with tab_chat:
    render_chat()
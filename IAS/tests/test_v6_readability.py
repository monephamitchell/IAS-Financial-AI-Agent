"""Protect the specific V6 visual fixes requested during review."""
from pathlib import Path
APP = Path(__file__).resolve().parents[1] / 'app.py'
def test_readable_category_chart_replaces_donut():
    text = APP.read_text(encoding='utf-8')
    section = text.split("elif page=='Dashboard':", 1)[1].split("elif page=='Review & Corrections':", 1)[0]
    assert "px.bar(" in section and "orientation='h'" in section
    assert 'ias_dash_donut' not in section
    assert 'View all spending categories' in section
def test_ask_ias_is_collapsible_and_floating():
    text = APP.read_text(encoding='utf-8')
    assert "st.expander('☁️ Ask IAS · optional',expanded=False)" in text
    assert "with st.popover('☁️ Ask IAS'" in text
def test_sidebar_and_greeting_readable():
    text = APP.read_text(encoding='utf-8')
    assert 'IAS V6 capstone visual accessibility' in text
    assert 'color:#111827!important' in text
    assert '.ias-dash-top{min-height:75px' in text

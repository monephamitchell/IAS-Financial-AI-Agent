"""Regression checks for the V1.5.1 dashboard visual scaffold."""
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / 'app.py'

def test_dashboard_always_renders_charts_and_ai_area():
    source = APP.read_text(encoding='utf-8')
    dashboard = source.split("elif page=='Dashboard':",1)[1].split("elif page=='Review & Corrections':",1)[0]
    for expected in ('Cash movement trend', 'Top spending categories', 'Smart financial insights', 'Budget Planner', 'Ask IAS', 'ias-empty-viz'):
        assert expected in dashboard
    assert 'Explore full dashboard with fictional demo' in dashboard
    assert "money(s['inflows']) if s else '—'" in dashboard
    assert "money(s['outflows']) if s else '—'" in dashboard

def test_no_old_embedded_lower_right_art():
    source = APP.read_text(encoding='utf-8')
    assert 'background-image:url(data:image/png;base64,{_flower_lower})' not in source

def test_demo_files_available_for_both_workspaces():
    root = APP.parent
    assert (root/'sample_data'/'IAS_Personal_Demo_115.xlsx').exists()
    assert (root/'sample_data'/'IAS_Business_Demo_39.xlsx').exists()

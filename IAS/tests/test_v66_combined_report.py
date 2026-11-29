"""Regression for V6.6 combined comparison -> single-period report approval."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from core import read_upload
from agent_workflow import execute_analysis
from agent_combined_report import recognizes_combined_report, run_combined_report
from agent_custom_report import build_custom_report, export_custom_report_pdf
ROOT=Path(__file__).resolve().parents[1]
class Upload:
    def __init__(self,p):self.name=p.name;self.p=p
    def getvalue(self):return self.p.read_bytes()

def data():
    return execute_analysis(read_upload(Upload(ROOT/'sample_data'/'IAS_Business_Demo_64_Compatible.csv')),'Business')

PROMPT=('Compare total business spending in September 2026 and October 2026. '
        'Explain the difference between the two months. Identify transactions flagged for review, '
        'and prepare a custom financial report for October 2026. Request my approval before generating the PDF.')

def test_combined_prompt_drafts_report_and_waits_for_approval():
    assert recognizes_combined_report(PROMPT)
    reply,actions,audit,draft=run_combined_report(data(),'Business',PROMPT,'IAS_Business_Demo_64_Compatible.csv')
    assert audit['status']=='awaiting_user' and audit['verified']
    assert draft['scope']=='2026-10'
    assert actions==[{'type':'approve_custom_report','workspace':'Business'}]
    assert 'Approve & generate PDF' in reply
    assert '2026-09' in reply and '2026-10' in reply
    assert audit['plan'][-1]['status']=='pending_user_action'
    assert export_custom_report_pdf(draft).startswith(b'%PDF-')
    assert build_custom_report(data(),'Business',draft['request'],'IAS_Business_Demo_64_Compatible.csv')['draft']==draft

def test_ambiguous_report_target_blocks_pdf():
    q='Compare September 2026 and October 2026 business spending and prepare a report.'
    _,actions,audit,draft=run_combined_report(data(),'Business',q)
    assert audit['status']=='blocked' and not actions and draft is None

def test_missing_period_blocks_pdf():
    q='Compare September 2025 and October 2026 business spending and prepare a report for October 2026.'
    _,actions,audit,draft=run_combined_report(data(),'Business',q)
    assert audit['status']=='blocked' and not actions and draft is None

def test_not_all_report_or_comparison_goals_intercepted():
    assert not recognizes_combined_report('Create a custom report for October 2026')
    assert not recognizes_combined_report('Compare September 2026 and October 2026 spending')

"""Regression tests for explicit reporting scope and approval boundary."""
import sys
from pathlib import Path
from io import BytesIO
import pytest
from pypdf import PdfReader
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from agent_custom_report import select_reporting_period,build_custom_report,recognizes_custom_report,export_custom_report_pdf
from core import read_upload
from agent_workflow import execute_analysis
from branded_reports import branded_pdf
ROOT=Path(__file__).resolve().parents[1]
class Upload:
    def __init__(self,p):self.name=p.name;self.p=p
    def getvalue(self):return self.p.read_bytes()
@pytest.fixture(scope='module')
def business():
    return execute_analysis(read_upload(Upload(ROOT/'sample_data'/'IAS_Business_Demo_64_Compatible.xlsx')),'Business')

@pytest.mark.parametrize('prompt',["Generate a financial report for January 2025. Do not use transactions from other months.","Review business finances and generate a PDF for 2025-01", "Create a report for Jan 2025"])
def test_january_2025_blocks_no_approval(business,prompt):
    assert recognizes_custom_report(prompt)
    r=build_custom_report(business,'Business',prompt)
    assert r['status']=='blocked' and not r['verified'] and r['draft'] is None
    assert r['proposed_actions']==[]
    assert r['plan'][1]['tool']=='select_reporting_period' and r['plan'][1]['status']=='blocked'
    assert all(x['status']=='not_run' for x in r['plan'][2:])
    assert '2025-01' in r['error'] and 'not be replaced' in r['error']

def test_month_name_supported_when_available(business):
    r=build_custom_report(business,'Business','Generate a financial report for October 2026')
    assert r['status']=='awaiting_user' and r['draft']['scope']=='2026-10'
    assert r['draft']['flow']['count']==22

def test_iso_month_supported(business):
    r=build_custom_report(business,'Business','Generate a financial report for 2026-09')
    assert r['status']=='awaiting_user' and r['draft']['scope']=='2026-09'

def test_ambiguous_month_or_year_blocks(business):
    for text in ('Generate a financial report for January', 'Generate a report for 2025', 'Generate a report for a month with no data'):
        r=build_custom_report(business,'Business',text)
        assert r['status']=='blocked',text
        assert not r['proposed_actions']

def test_competing_periods_rejected(business):
    for text in ('Generate a report for January 2025 and February 2025','Compare October 2026 with 2025 business expenses and prepare a report'):
        r=build_custom_report(business,'Business',text)
        assert r['status']=='blocked',text
        assert not r['proposed_actions']

def test_month_before_gap_is_not_used_as_previous_comparator():
    period=select_reporting_period('Report for March 2026',['2026-01','2026-03'])
    assert period['scope']=='2026-03'

def test_valid_draft_requires_review_then_export(business):
    r=build_custom_report(business,'Business','Generate financial report for October 2026')
    assert r['plan'][-1]['status']=='pending_user_action'
    pdf=export_custom_report_pdf(r['draft'])
    assert len(PdfReader(BytesIO(pdf)).pages)>0

def test_standard_business_report_avoids_empty_page(business):
    pdf=branded_pdf(business,'fictional_business.xlsx')
    pages=PdfReader(BytesIO(pdf)).pages
    assert len(pages)==1
    assert 'IAS does not make payments' in (pages[0].extract_text() or '')

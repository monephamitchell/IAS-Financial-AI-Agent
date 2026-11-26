"""V6.3: actual bespoke report generation and permission boundary tests."""
import copy
import sys
from pathlib import Path
from decimal import Decimal
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from core import read_upload
from agent_workflow import execute_analysis
from agent_custom_report import recognizes_custom_report,build_custom_report,format_custom_report_summary,export_custom_report_pdf
ROOT=Path(__file__).resolve().parents[1]
class Upload:
    def __init__(self,p): self.name=p.name;self.p=p
    def getvalue(self):return self.p.read_bytes()
@pytest.fixture(scope='module')
def business():
    return execute_analysis(read_upload(Upload(ROOT/'sample_data'/'IAS_Business_Demo_64_Compatible.xlsx')),'Business')
@pytest.fixture(scope='module')
def personal():
    return execute_analysis(read_upload(Upload(ROOT/'sample_data'/'IAS_Personal_Demo_115.xlsx')),'Personal')
@pytest.mark.parametrize('q',["Analyze business spending, find unusual expenses and prepare a monthly financial report", "Prepare a financial report", "Investigate unusual expenses and write a report for 2026-09"])
def test_recognize_custom_report(q):
    assert recognizes_custom_report(q)
@pytest.mark.parametrize('q',["Hi", "How are my finances looking?", "Compare my budget against spending"])
def test_not_every_message_is_report(q):
    assert not recognizes_custom_report(q)
def test_monthly_workflow_produces_distinct_artifact(business):
    original=copy.deepcopy(business)
    result=build_custom_report(business,'Business','Review unusual business expenses and prepare a monthly financial report','business.xlsx')
    assert result['verified'] and result['status']=='awaiting_user'
    assert [x['status'] for x in result['plan']]==['completed']*7+['pending_user_action']
    assert result['draft']['scope']=='2026-10' and result['draft']['flow']['count']==22
    assert result['draft']['flow']['net']==Decimal('5172.77')
    assert result['draft']['previous_month']=='2026-09'
    assert result['draft']['increases']
    assert result['proposed_actions']==[{'type':'approve_custom_report','workspace':'Business'}]
    assert business==original
    message=format_custom_report_summary(result)
    assert 'Approve & generate PDF' in message and '2026-10' in message
    assert result['draft']['flow']['count']!=business['summary']['valid']
def test_complete_business_report_has_totals_and_does_not_flag_recurring_rent(business):
    draft=build_custom_report(business,'Business','Analyze my business finances, identify transactions requiring review, and prepare a financial report.','business.xlsx')['draft']
    assert draft['flow']['count']==64
    assert draft['flow']['net']==Decimal('15071.04')
    assert len(draft['reviews'])==2
    assert not any(x['description']=='Office rent' for x in draft['unusual'])
    pdf=export_custom_report_pdf(draft)
    assert pdf.startswith(b'%PDF-') and len(pdf)>5000
    from pypdf import PdfReader
    txt='\n'.join(p.extract_text() or '' for p in PdfReader(__import__('io').BytesIO(pdf)).pages)
    assert 'Custom Business Financial Review' in txt and '15,071.04' in txt
    assert 'Outlier rule' in txt

def test_does_not_see_other_workspace(business):
    result=build_custom_report(business,'Personal','Analyze spending and write a report')
    assert result['status']=='blocked' and not result['verified']
    assert result['proposed_actions']==[]
def test_missing_data_blocks():
    a=build_custom_report(None,'Business','Prepare a monthly financial report')
    assert a['status']=='blocked' and all(p['status']!='completed' for p in a['plan'])
    assert not a['proposed_actions']
def test_bad_source_totals_blocks(business):
    bad=copy.deepcopy(business);bad['summary']['inflows']=Decimal('999.99')
    out=build_custom_report(bad,'Business','Prepare a financial report')
    assert not out['verified'] and out['plan'][0]['status']=='blocked'
def test_explicit_missing_period_blocks(business):
    out=build_custom_report(business,'Business','Review spending and prepare a report for 2025-01')
    assert out['status']=='blocked'
    assert '2025-01' in out['error']
def test_custom_outlier_positive_control(business):
    modified=copy.deepcopy(business)
    # Add an isolated large supplies expense with enough existing same-category peers.
    row=dict(modified['transactions'][0]);row.update({'Date':'2026-10-29','Description':'One-off expensive office equipment stationery',
                    'Amount':-1300.00,'Category':'Office Supplies','Review required':False,'Review reason':''})
    modified['transactions'].append(row)
    modified['summary']['valid']+=1
    modified['summary']['outflows']+=Decimal('1300.00')
    modified['summary']['net']-=Decimal('1300.00')
    draft=build_custom_report(modified,'Business','Review unusual business expenses and prepare a report')
    assert draft['verified']
    assert any('One-off expensive' in x['description'] for x in draft['draft']['unusual'])

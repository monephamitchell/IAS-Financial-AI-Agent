"""Agent planning, execution, verification, failure and privacy tests."""
from pathlib import Path
import sys
from decimal import Decimal
import copy
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from core import read_upload
from agent_workflow import execute_analysis
from agent_orchestrator import (recognize_goal,make_plan,run_goal,
    try_local_agent, get_verified_summary, compare_budget,format_result)
from conversational_agent import execute_tool

ROOT=Path(__file__).resolve().parents[1]
class Upload:
    def __init__(self,path):self.path=path;self.name=path.name
    def getvalue(self):return self.path.read_bytes()

@pytest.fixture(scope='module')
def personal():
    path=ROOT/'sample_data'/'IAS_Personal_Demo_115.xlsx'
    return execute_analysis(read_upload(Upload(path)),'Personal')

@pytest.fixture(scope='module')
def business():
    path=ROOT/'sample_data'/'IAS_Business_Demo_64_Compatible.xlsx'
    return execute_analysis(read_upload(Upload(path)),'Business')

@pytest.mark.parametrize('query,expected',[
    ('How are my business finances looking?', 'financial_health'),
    ('Summarize my cash movement','financial_health'),
    ('Analyze my spending','financial_health'),
    ('Identify unusual expenses and flagged items','review_exceptions'),
    ('Prepare a financial report','prepare_report'),
    ('Check my budget against spending','budget_assessment'),
    ('Set a reminder for tomorrow',None),
    ('Hello IAS',None),
])
def test_goal_detection(query,expected):
    assert recognize_goal(query)==expected

def test_explicit_plan_lists_real_tool_order():
    tools=[x['tool'] for x in make_plan('prepare_report','Business')]
    assert tools==['verify_summary','category_breakdown','review_details','report_navigation']

def test_personal_real_tool_execution(personal):
    r=run_goal('financial_health',personal,'Personal')
    assert r['status']=='complete' and r['verified']
    assert [x['status'] for x in r['plan']]==['completed','completed']
    assert r['outputs']['verify_summary']['net_cash_movement']==Decimal('2168.24')
    assert r['outputs']['category_breakdown']

def test_business_real_tool_execution(business):
    r=run_goal('financial_health',business,'Business')
    assert r['verified'] and r['outputs']['verify_summary']['accepted']==64
    assert r['outputs']['verify_summary']['net_cash_movement']==Decimal('15071.04')
    answer=format_result(r)
    assert '$38,100.00' in answer and '$15,071.04' in answer
    assert '$16,127.75' not in answer

def test_report_is_prepared_not_exported(business):
    r=run_goal('prepare_report',business,'Business')
    assert r['status']=='awaiting_user'
    assert r['proposed_actions']==[{'type':'navigate','page':'Reports'}]
    assert r['plan'][-1]['status']=='pending_user_action'
    assert 'nothing has been downloaded' in format_result(r)

def test_review_details_are_real(business):
    r=run_goal('review_exceptions',business,'Business')
    assert len(r['outputs']['review_details'])==len(business['review'])
    assert r['verified']

def test_budget_requires_approved_saved_budget(business):
    no_budget=run_goal('budget_assessment',business,'Business',None)
    assert no_budget['status']=='blocked' and not no_budget['verified']
    approved={'targets':{'Payroll':1000,'Rent & Facilities':10000}}
    many_months=run_goal('budget_assessment',business,'Business',approved)
    assert not many_months['verified'] and 'one month' in many_months['error']
    single=copy.deepcopy(business)
    first=single['transactions'][0]['Date'][:7]
    single['transactions']=[x for x in single['transactions'] if x['Date'][:7]==first]
    from decimal import Decimal
    received=sum(Decimal(str(x['Amount'])) for x in single['transactions'] if x['Amount']>0)
    paid=sum(-Decimal(str(x['Amount'])) for x in single['transactions'] if x['Amount']<0)
    single['summary'].update({'valid':len(single['transactions']),'inflows':received,'outflows':paid,'net':received-paid})
    single['review']=[x for x in single['transactions'] if x['Review required']]
    yes=run_goal('budget_assessment',single,'Business',approved)
    assert yes['verified']
    assert any(x['variance']<0 for x in yes['outputs']['budget_compare']['comparisons'])

def test_no_file_stops_plan_without_fake_success():
    r=run_goal('financial_health',None,'Personal')
    assert r['status']=='blocked'
    assert r['plan'][0]['status']=='blocked'
    assert r['plan'][1]['status']=='not_run'

def test_falsified_summary_fails_verification(personal):
    tampered=copy.deepcopy(personal)
    tampered['summary']['net']=Decimal('999999.00')
    r=run_goal('financial_health',tampered,'Personal')
    assert not r['verified'] and r['status']=='blocked'
    assert r['outputs']=={}

def test_cross_workspace_results_not_usable(personal):
    r=run_goal('financial_health',personal,'Business')
    assert not r['verified'] and 'Workspace mismatch' in r['error']

def test_read_only_does_not_modify_input(business):
    original=copy.deepcopy(business)
    run_goal('prepare_report',business,'Business')
    assert business==original

def test_llm_tool_runs_real_verified_workflow(business):
    obj,action=execute_tool('run_financial_workflow',{'goal':'prepare_report'},business,'Business',[],budget=None)
    assert obj['verified'] and action=={'type':'navigate','page':'Reports'}
    assert len(obj['audit'])==4

def test_local_workflow_is_offline(business):
    result=try_local_agent('How are my business finances looking?',business,'Business')
    assert result is not None and result[2]['verified']
    assert 'locally' in result[0]

def test_non_financial_question_does_not_hijack():
    assert try_local_agent('Hi how are you today?',None,'Personal') is None


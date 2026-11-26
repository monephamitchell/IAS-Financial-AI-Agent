"""V6.5 regression coverage: financial intent routing and strict period comparison."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from agent_period_comparison import (recognizes_period_comparison, parse_comparison_periods,
                                     compare_periods, format_comparison)
from core import read_upload
from agent_workflow import execute_analysis
ROOT=Path(__file__).resolve().parents[1]
class Upload:
    def __init__(self,p):self.name=p.name;self.p=p
    def getvalue(self):return self.p.read_bytes()
@pytest.fixture(scope='module')
def business():
    return execute_analysis(read_upload(Upload(ROOT/'sample_data'/'IAS_Business_Demo_64_Compatible.xlsx')),'Business')

@pytest.mark.parametrize('prompt_text',[
    'Compare my October 2026 business expenses with my entire 2025 business expenses. If the periods or data are not comparable, explain why.',
    'What is the difference between October 2026 and 2025 business spending?',
    'Business expenses in Oct 2026 versus 2025',
    'Compare business expenses in September 2026 and October 2026',
    'Compare business spending last month with this month',
])
def test_comparison_intent_first(prompt_text):
    assert recognizes_period_comparison(prompt_text)

def test_budget_comparison_kept_separate():
    assert not recognizes_period_comparison('Compare my spending with my approved budget')

def test_mixed_year_missing_blocks(business):
    prompt='Compare my October 2026 business expenses with my entire 2025 business expenses. If the periods or data are not comparable, explain why.'
    out=compare_periods(business,'Business',prompt)
    assert out['status']=='blocked'
    assert '2025' in out['error'] and 'No accepted transactions' in out['error']
    assert out['plan'][2]['tool']=='check_period_data' and out['plan'][2]['status']=='blocked'
    assert all(step['status']=='not_run' for step in out['plan'][3:])
    assert out['comparison'] is None and not out['proposed_actions']
    assert 'no financial records were changed' in format_comparison(out).lower()

def test_valid_month_comparison(business):
    out=compare_periods(business,'Business','Compare September 2026 business spending versus October 2026 business spending')
    assert out['status']=='complete' and out['verified']
    assert len(out['comparison']['periods'])==2
    assert [x['period'] for x in out['comparison']['periods']]==['2026-09','2026-10']
    assert all(x['status']=='completed' for x in out['plan'])
    assert '2026-09' in format_comparison(out) and '2026-10' in format_comparison(out)

def test_unparseable_and_incomplete_periods_block(business):
    for q in ('Compare business spending this month versus last month',
              'Compare spending for September and October 2026',
              'Compare 2026 business expenses with the previous year',
              'Compare business expenses over time'):
        out=compare_periods(business,'Business',q)
        assert out['status']=='blocked',q
        assert not out['proposed_actions'],q

def test_mixed_durations_never_compared(business):
    # Synthetic full 2025 data so source presence does not mask duration mismatch.
    import copy
    data=copy.deepcopy(business)
    for i in range(1,13):
        row=copy.deepcopy(data['transactions'][0]);row['Date']=f'2025-{i:02d}-15'
        data['transactions'].append(row)
    from decimal import Decimal
    received=sum((Decimal(str(t['Amount'])) for t in data['transactions'] if Decimal(str(t['Amount']))>0),Decimal('0'))
    paid=-sum((Decimal(str(t['Amount'])) for t in data['transactions'] if Decimal(str(t['Amount']))<0),Decimal('0'))
    data['summary'].update(valid=len(data['transactions']),inflows=float(received),outflows=float(paid),net=float(received-paid))
    out=compare_periods(data,'Business','Compare October 2026 spending versus entire 2025 spending')
    assert out['status']=='blocked' and 'different durations' in out['error']

def test_unknown_workspace_blocked(business):
    out=compare_periods(business,'Personal','Compare September 2026 with October 2026 spending')
    assert out['status']=='blocked' and 'Workspace mismatch' in out['error']
    assert out['plan'][0]['status']=='blocked'

def test_bad_totals_blocked(business):
    import copy
    data=copy.deepcopy(business)
    data['summary']['net']+=10
    out=compare_periods(data,'Business','Compare September 2026 with October 2026 spending')
    assert out['status']=='blocked' and 'Verification failed' in out['error']

def test_parsing_preserves_two_years():
    p=parse_comparison_periods('Compare October 2026 business expenses with entire 2025 business expenses')
    assert p==[{'key':'2026-10','kind':'month','label':'2026-10'},
               {'key':'2025','kind':'year','label':'2025'}]

import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from local_financial_assistant import local_financial_reply

DEMO={'summary':{'valid':64,'invalid':0,'inflows':38100,'outflows':23028.96,'net':15071.04},'review':[{},{}]}

def test_business_summary_from_local_analysis():
    text=local_financial_reply('How are finances looking?',DEMO,'Business')
    assert '$38,100.00' in text and '$23,028.96' in text
    assert '$15,071.04' in text and '2 transactions' in text
    assert 'no financial data was sent' in text.lower()

def test_uploaded_follow_up_uses_active_workspace():
    text=local_financial_reply('i uploaded it',DEMO,'Business')
    assert 'has been analyzed' in text and '64 accepted' in text

def test_no_data_does_not_claim_to_have_analysis():
    text=local_financial_reply('How are my finances?',None,'Personal')
    assert 'cannot see a completed analysis' in text

def test_unrelated_questions_keep_original_workflow():
    assert local_financial_reply('Can you help me set a reminder?',DEMO,'Business') is None

def test_personal_business_results_not_mixed():
    personal={'summary':{'valid':1,'inflows':125,'outflows':25,'net':100},'review':[]}
    answer=local_financial_reply('show my totals',personal,'Personal')
    assert '$125.00' in answer and '$38,100.00' not in answer

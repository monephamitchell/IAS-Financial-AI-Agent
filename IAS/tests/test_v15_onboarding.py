"""V1.5 onboarding profile separation and logo/report regressions."""
import sys
from pathlib import Path
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from storage import LocalStore
from branded_reports import branded_pdf
from core import process_dataframe
import pandas as pd


def test_separate_onboarding_details_preserved():
    with tempfile.TemporaryDirectory() as d:
        store=LocalStore(Path(d)/'pilot.db')
        assert store.get_workspace_setup('Personal') is None
        assert store.get_workspace_setup('Business') is None
        store.save_workspace_setup('Personal',{'preferred_name':'Sample Person','timezone':'America/Chicago','currency':'USD'})
        store.save_workspace_setup('Business',{'preferred_name':'Sample Owner','business_name':'Sample Business','industry':'Retail','currency':'CAD'})
        assert store.get_workspace_setup('Personal')['preferred_name']=='Sample Person'
        assert store.get_workspace_setup('Business')['business_name']=='Sample Business'
        store.save_workspace_setup('Business',{'preferred_name':'Sample Owner','business_name':'Updated Business'})
        assert store.get_workspace_setup('Personal')['currency']=='USD'
        assert store.get_workspace_setup('Business')['business_name']=='Updated Business'


def test_business_name_required_and_workspace_validated():
    with tempfile.TemporaryDirectory() as d:
        store=LocalStore(Path(d)/'pilot.db')
        for space,info in [('Business',{'preferred_name':'Sam'}),('Other',{'preferred_name':'Sam'})]:
            try:store.save_workspace_setup(space,info)
            except ValueError:pass
            else:raise AssertionError('Expected validation error')


def test_approved_logo_present_and_pdf_generates():
    logo=ROOT/'assets'/'IAS_Approved_Floral_Wordmark.png'
    assert logo.is_file()
    source=pd.DataFrame([{'date':'2026-11-12','description':'Groceries','amount':'-10'}])
    results=process_dataframe(source,'Personal')
    pdf=branded_pdf(results,'fictional.csv')
    assert pdf.startswith(b'%PDF')
    assert len(pdf)>10000

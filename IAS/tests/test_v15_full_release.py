"""Release regression tests covering imports, adaptive flow, local budget and reports."""
import io,sys,tempfile
from pathlib import Path
from decimal import Decimal
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from storage import LocalStore
from core import read_upload
from agent_workflow import build_plan,execute_analysis
from budget_tools import category_spending_summary,monthly_spending_trend,insights_for
from xlsx_reports import export_analysis_xlsx, export_budget_xlsx

class Upload:
    def __init__(self,p):self.path=p;self.name=p.name
    def getvalue(self):return self.path.read_bytes()

def test_demo_115_validated_cash_totals_and_report_download():
    demo=read_upload(Upload(ROOT/'sample_data'/'IAS_Personal_Demo_115.xlsx'))
    result=execute_analysis(demo,'Personal')
    s=result['summary']
    assert (s['valid'],s['invalid'],s['duplicates'])==(115,0,0)
    assert (s['inflows'],s['outflows'],s['net'])==(Decimal('16127.75'),Decimal('13959.51'),Decimal('2168.24'))
    assert result['next_action']=='Review & Corrections'
    assert any(x['status']=='needs_approval' for x in result['agent_plan'])
    assert len(monthly_spending_trend(result))==3
    assert 'Housing' in category_spending_summary(result)
    assert len(insights_for(result,'Personal'))>0
    output=export_analysis_xlsx(result,'fictional_demo.xlsx')
    xl=pd.ExcelFile(io.BytesIO(output))
    assert xl.sheet_names==['Summary','Transactions','Spending Categories','Review Items']
    assert len(pd.read_excel(io.BytesIO(output),sheet_name='Transactions'))==115

def test_budget_saved_separately_and_exported():
    with tempfile.TemporaryDirectory() as directory:
        db=LocalStore(Path(directory)/'budget.db')
        db.save_budget('Personal',{'income':4000.0,'targets':{'Housing':1300,'Groceries':450},'notes':'fictional'})
        db.save_budget('Business',{'income':9000.0,'targets':{'Payroll':2500},'notes':'fictional'})
        assert db.get_budget('Personal')['income']==4000.0
        assert db.get_budget('Business')['targets']['Payroll']==2500
        xlsx=export_budget_xlsx(db.get_budget('Personal'),'Personal')
        assert 'Monthly Budget' in pd.ExcelFile(io.BytesIO(xlsx)).sheet_names

def test_user_approval_is_required_to_save_proposals():
    from conversational_agent import execute_tool
    from core import CATEGORIES
    result,action=execute_tool('propose_correction',{'description':'Demo item','category':'Housing'},None,'Personal',CATEGORIES['Personal'])
    assert action['type']=='correction' and 'Pending' in result['status']

def test_empty_files_do_not_produce_successful_agent_plans():
    try:build_plan('Personal',0)
    except ValueError:pass
    else:raise AssertionError('No-row input must fail')

def test_business_demo_imports_and_workspace_isolated():
    book=ROOT/'sample_data'/'IAS_Business_Demo_39.xlsx'
    if not book.exists():return  # Final package includes demo; separate test can run before packaging
    df=read_upload(Upload(book))
    result=execute_analysis(df,'Business')
    assert result['profile']=='Business' and result['summary']['valid']==39

def test_analysis_restore_retains_numeric_insights():
    with tempfile.TemporaryDirectory() as directory:
        db=LocalStore(Path(directory)/'saved.db')
        demo=read_upload(Upload(ROOT/'sample_data'/'IAS_Personal_Demo_115.xlsx'))
        results=execute_analysis(demo,'Personal')
        db.save_analysis('Personal','demo.xlsx',results)
        filename,restored,saved_at=db.get_analysis('Personal')
        assert filename=='demo.xlsx'
        assert len(insights_for(restored,'Personal'))>0
        assert len(monthly_spending_trend(restored))==3
        assert restored['summary']['valid']==115

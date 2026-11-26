import io
import sys
from pathlib import Path
from decimal import Decimal
import tempfile
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from core import process_dataframe,read_upload,CATEGORIES,export_files
from storage import LocalStore

class Upload:
    def __init__(self,path):
        self.name=path.name
        self.data=path.read_bytes()
    def getvalue(self):return self.data

def test_excel_starter_opens_and_has_headers():
    for p in ['Personal','Business']:
        file=ROOT/'templates'/f'IAS_{p}_Starter.xlsx'
        df=read_upload(Upload(file))
        assert all(x in df.columns for x in ['date','description','amount'])
        assert len(df)==0

def test_csv_upload_and_demo_work():
    df=read_upload(Upload(ROOT/'sample_data'/'demo_personal.csv'))
    data=process_dataframe(df,'Personal')
    assert data['summary']['valid']==8
    assert len(data['review'])>=2
    assert data['summary']['net'] == Decimal('1284.41')

def test_memory_correction_and_profile_separation():
    with tempfile.TemporaryDirectory() as d:
        store=LocalStore(Path(d)/'test.db')
        df=pd.DataFrame([{'date':'2026-11-01','description':'Pet Food','amount':'-42.50'}])
        assert process_dataframe(df,'Personal')['transactions'][0]['Category']=='Uncategorized'
        store.save_correction('Personal','Pet Food','Household Supplies')
        result=process_dataframe(df,'Personal',store.get_category)
        assert result['transactions'][0]['Category']=='Household Supplies'
        assert store.get_category('Business','Pet Food') is None
        store.undo_correction('Personal','Pet Food')
        assert store.get_category('Personal','Pet Food') is None

def test_transfers_loans_are_reviewed_despite_memory():
    with tempfile.TemporaryDirectory() as d:
        store=LocalStore(Path(d)/'test.db')
        store.save_correction('Personal','Internal Transfer','Shopping')
        df=pd.DataFrame([{'date':'2026-11-01','description':'Internal Transfer','amount':'-200'},
                         {'date':'2026-11-02','description':'Car Loan','amount':'-350'}])
        out=process_dataframe(df,'Personal',store.get_category)
        assert len(out['review'])==2

def test_report_csv_formula_escape():
    df=pd.DataFrame([{'date':'2026-11-01','description':'=SUM(1,2)','amount':'-12'}])
    result=process_dataframe(df,'Business')
    output=export_files(result)['Transactions'].decode('utf-8-sig')
    assert "'=SUM(1,2)" in output

def test_reminders_recur():
    with tempfile.TemporaryDirectory() as d:
        store=LocalStore(Path(d)/'test.db')
        store.add_reminder('Test','2026-11-08 09:00','America/Chicago','Weekly')
        rid=store.reminders()[0][0]
        store.complete_reminder(rid)
        assert store.reminders()[0][2]=='2026-11-15 09:00'
        assert store.reminders()[0][5]==0
        store.delete_reminder(rid)
        assert not store.reminders()

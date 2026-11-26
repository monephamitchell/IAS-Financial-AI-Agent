"""Regression checks for IAS Pilot 1.1 additions."""
import sys
import tempfile
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from storage import LocalStore
from guided_assistant import respond
from conversational_agent import execute_tool
from core import CATEGORIES

def test_profile_persistence():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'memory.db'
        s=LocalStore(path)
        s.save_profile('Example Person','Sample','Personal','America/Chicago','')
        assert LocalStore(path).get_profile()['preferred_name']=='Sample'

def test_custom_category():
    with tempfile.TemporaryDirectory() as d:
        s=LocalStore(Path(d)/'data.db')
        s.add_category('Personal','Gardening')
        assert 'Gardening' in s.categories('Personal')
        s.delete_category('Personal','Gardening')
        assert 'Gardening' not in s.categories('Personal')

def test_guided_navigation():
    message,action=respond('How can I upload a CSV?')
    assert action['page']=='Start Analysis'
    assert 'template' in message.lower()

def test_api_tool_proposals_do_not_modify_db():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'db.sqlite3';s=LocalStore(p)
        result,action=execute_tool('propose_reminder',{'title':'Pay bill','due_local':'2026-12-01 09:00','repeat':'Once'},None,'Personal',CATEGORIES['Personal'])
        assert action['type']=='reminder'
        assert s.reminders()==[]
        result,action=execute_tool('propose_correction',{'description':'Pet food','category':'Pet Supplies'},None,'Personal',CATEGORIES['Personal'])
        assert action['type']=='correction'
        assert s.get_category('Personal','Pet food') is None

def test_excel_dropdowns_and_no_how_to_tab():
    for kind in ('Personal','Business'):
        file=ROOT/'templates'/f'IAS_{kind}_Starter.xlsx'
        with zipfile.ZipFile(file) as z:
            book=z.read('xl/workbook.xml')
            assert b'How to Use' not in book
            assert b'Transactions' in book and b'Categories' in book
            data=b''.join(z.read(n) for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'))
            assert b'dataValidation' in data

"""Recordkeeping-only Texas Tax Center regression tests."""
from pathlib import Path
import tempfile, sys, io, csv
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from storage import LocalStore
from tax_center import record_id,tax_rows,export_tax_csv,export_sales_csv,tax_pdf,TAGS

def demo():
    return {'transactions':[{'Date':'2026-10-04','Description':'Demo invoice','Amount':125.5,'Category':'Revenue','Account':'Checking','Source row':2}]}

def test_profile_isolation_and_local_persistence():
    with tempfile.TemporaryDirectory() as d:
        db=LocalStore(Path(d)/'test.db')
        key=record_id('Business',demo()['transactions'][0],0)
        db.save_tax_tags('Business',{key:{'tag':'Income documentation','note':'Invoice record'}})
        assert db.tax_tags('Personal')=={}
        assert db.tax_tags('Business')[key]['tag']=='Income documentation'
        assert tax_rows('Business',demo(),db.tax_tags('Business'))[0]['note']=='Invoice record'
        assert tax_rows('Personal',demo(),db.tax_tags('Personal'))[0]['tax_tag']=='Not reviewed'
        assert LocalStore(Path(d)/'test.db').tax_tags('Business')[key]['tag']=='Income documentation'

def test_tax_determinations_not_automatic_and_export():
    with tempfile.TemporaryDirectory() as d:
        db=LocalStore(Path(d)/'test.db')
        rows=tax_rows('Business',demo(),db.tax_tags('Business'))
        assert rows[0]['tax_tag']=='Not reviewed'
        data=export_tax_csv(rows).decode('utf-8-sig')
        assert 'Not reviewed' in data and 'Demo invoice' in data
        assert tax_pdf('Business',rows)[:4]==b'%PDF'

def test_tax_sales_is_manual_workspace_specific():
    with tempfile.TemporaryDirectory() as d:
        db=LocalStore(Path(d)/'test.db')
        db.add_tax_sales_entry('Business','2026-10',1400,1250,90,75,'fictional')
        entries=db.tax_sales_entries('Business')
        assert len(entries)==1 and entries[0]['tax_collected']==90
        assert db.tax_sales_entries('Personal')==[]
        assert '2026-10' in export_sales_csv(entries).decode('utf-8-sig')
        assert tax_pdf('Business',[],entries)[:4]==b'%PDF'
        db.delete_tax_sales_entry('Business',entries[0]['id'])
        assert db.tax_sales_entries('Business')==[]

def test_input_validation():
    with tempfile.TemporaryDirectory() as d:
        db=LocalStore(Path(d)/'test.db')
        import pytest
        with pytest.raises(ValueError):db.add_tax_sales_entry('Personal','2026-10',12,10,1,1)
        with pytest.raises(ValueError):db.add_tax_sales_entry('Business','2026-10',10,11,1,1)
        with pytest.raises(ValueError):db.add_tax_sales_entry('Business','2026-13',10,5,1,1)
        with pytest.raises(ValueError):db.save_tax_tags('Personal',{'a':{'tag':'Deductible (approved)','note':''}})

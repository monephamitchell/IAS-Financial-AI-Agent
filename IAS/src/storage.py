"""Local SQLite storage for corrections and reminders. Do not commit live sqlite files."""
import sqlite3
import json
from datetime import datetime, timezone, timedelta
from calendar import monthrange
from pathlib import Path

class LocalStore:
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS saved_analysis(profile TEXT PRIMARY KEY, filename TEXT NOT NULL, snapshot TEXT NOT NULL, saved_at TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS feedback(profile TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(profile,description))')
            c.execute('CREATE TABLE IF NOT EXISTS client_profile(id INTEGER PRIMARY KEY CHECK(id=1),full_name TEXT,preferred_name TEXT,workspace TEXT,timezone TEXT,business_name TEXT)')
            c.execute('CREATE TABLE IF NOT EXISTS custom_categories(profile TEXT NOT NULL, name TEXT NOT NULL, PRIMARY KEY(profile,name))')
            c.execute('CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, due_local TEXT NOT NULL, timezone TEXT NOT NULL, recurrence TEXT NOT NULL DEFAULT "Once", completed INTEGER NOT NULL DEFAULT 0)')
            c.execute('CREATE TABLE IF NOT EXISTS workspace_setup(workspace TEXT PRIMARY KEY, details TEXT NOT NULL, updated_at TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS saved_budget(profile TEXT PRIMARY KEY, details TEXT NOT NULL, saved_at TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS tax_tags(profile TEXT NOT NULL, record_id TEXT NOT NULL, tag TEXT NOT NULL, note TEXT NOT NULL DEFAULT "", updated_at TEXT NOT NULL, PRIMARY KEY(profile,record_id))')
            c.execute('CREATE TABLE IF NOT EXISTS tax_sales_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, profile TEXT NOT NULL, period TEXT NOT NULL, gross_sales REAL NOT NULL, taxable_sales REAL NOT NULL, tax_collected REAL NOT NULL, tax_remitted REAL NOT NULL, notes TEXT NOT NULL DEFAULT "", updated_at TEXT NOT NULL)')
    def connect(self):
        return sqlite3.connect(self.path)
    @staticmethod
    def norm(text):return ' '.join(text.casefold().split())
    def get_category(self,profile,description):
        with self.connect() as c:
            row=c.execute('SELECT category FROM feedback WHERE profile=? AND description=?',(profile,self.norm(description))).fetchone()
        return row[0] if row else None
    def save_correction(self,profile,description,category):
        with self.connect() as c:
            c.execute('INSERT INTO feedback VALUES(?,?,?,?) ON CONFLICT(profile,description) DO UPDATE SET category=excluded.category,updated=excluded.updated',
            (profile,self.norm(description),category,datetime.now(timezone.utc).isoformat()))
    def undo_correction(self,profile,description):
        with self.connect() as c:
            c.execute('DELETE FROM feedback WHERE profile=? AND description=?',(profile,self.norm(description)))
    def corrections(self,profile):
        with self.connect() as c:
            return c.execute('SELECT description,category,updated FROM feedback WHERE profile=? ORDER BY updated DESC',(profile,)).fetchall()
    def add_reminder(self,title,due_local,tz,recurrence='Once'):
        with self.connect() as c:
            c.execute('INSERT INTO reminders(title,due_local,timezone,recurrence) VALUES(?,?,?,?)',(title,due_local,tz,recurrence))
    def reminders(self):
        with self.connect() as c:
            return c.execute('SELECT id,title,due_local,timezone,recurrence,completed FROM reminders ORDER BY due_local ASC').fetchall()
    def complete_reminder(self,rid):
        with self.connect() as c:
            record=c.execute('SELECT due_local,recurrence FROM reminders WHERE id=?',(rid,)).fetchone()
            if not record:
                return
            due,recurrence=record
            if recurrence=='Once':
                c.execute('UPDATE reminders SET completed=1 WHERE id=?',(rid,))
            else:
                dt=datetime.strptime(due,'%Y-%m-%d %H:%M')
                if recurrence=='Weekly':
                    dt += timedelta(days=7)
                elif recurrence=='Monthly':
                    year=dt.year + (dt.month//12)
                    month=(dt.month%12)+1
                    dt=dt.replace(year=year,month=month,day=min(dt.day,monthrange(year,month)[1]))
                c.execute('UPDATE reminders SET due_local=?,completed=0 WHERE id=?',(dt.strftime('%Y-%m-%d %H:%M'),rid))
    def delete_reminder(self,rid):
        with self.connect() as c:
            c.execute('DELETE FROM reminders WHERE id=?',(rid,))

    def get_profile(self):
        with self.connect() as c:
            row=c.execute('SELECT full_name,preferred_name,workspace,timezone,business_name FROM client_profile WHERE id=1').fetchone()
        return dict(zip(['full_name','preferred_name','workspace','timezone','business_name'],row)) if row else None
    def save_profile(self,full_name,preferred_name,workspace,tz,business_name):
        with self.connect() as c:
            c.execute('INSERT INTO client_profile VALUES(1,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET full_name=excluded.full_name,preferred_name=excluded.preferred_name,workspace=excluded.workspace,timezone=excluded.timezone,business_name=excluded.business_name',(full_name,preferred_name,workspace,tz,business_name))
    def categories(self,profile):
        with self.connect() as c:
            return [r[0] for r in c.execute('SELECT name FROM custom_categories WHERE profile=? ORDER BY name',(profile,)).fetchall()]
    def add_category(self,profile,name):
        name=name.strip()
        if not name or len(name)>70: raise ValueError('Category name must be 1-70 characters.')
        with self.connect() as c:
            c.execute('INSERT OR IGNORE INTO custom_categories(profile,name) VALUES(?,?)',(profile,name))
    def delete_category(self,profile,name):
        with self.connect() as c:
            c.execute('DELETE FROM custom_categories WHERE profile=? AND name=?',(profile,name))

    def save_analysis(self,profile,filename,results):
        """Store processed results locally, not the original uploaded Excel/CSV."""
        snapshot=json.dumps(results,default=str,ensure_ascii=False)
        with self.connect() as c:
            c.execute('INSERT INTO saved_analysis(profile,filename,snapshot,saved_at) VALUES(?,?,?,?) ON CONFLICT(profile) DO UPDATE SET filename=excluded.filename,snapshot=excluded.snapshot,saved_at=excluded.saved_at', (profile,filename,snapshot,datetime.now(timezone.utc).isoformat()))

    def get_analysis(self,profile):
        with self.connect() as c:
            row=c.execute('SELECT filename,snapshot,saved_at FROM saved_analysis WHERE profile=?',(profile,)).fetchone()
        return (row[0],json.loads(row[1]),row[2]) if row else None

    def clear_analysis(self,profile):
        with self.connect() as c:
            c.execute('DELETE FROM saved_analysis WHERE profile=?',(profile,))

    def get_workspace_setup(self, workspace):
        """Local workspace preferences, independent of the other workspace's setup."""
        if workspace not in ('Personal','Business'):
            raise ValueError('Unsupported financial workspace')
        with self.connect() as c:
            record=c.execute('SELECT details FROM workspace_setup WHERE workspace=?',(workspace,)).fetchone()
        return json.loads(record[0]) if record else None

    def save_workspace_setup(self, workspace, details):
        if workspace not in ('Personal','Business'):
            raise ValueError('Unsupported financial workspace')
        if not isinstance(details,dict) or not str(details.get('preferred_name','')).strip():
            raise ValueError('Preferred name is required')
        if workspace=='Business' and not str(details.get('business_name','')).strip():
            raise ValueError('Business name is required')
        with self.connect() as c:
            c.execute('INSERT INTO workspace_setup(workspace,details,updated_at) VALUES(?,?,?) ON CONFLICT(workspace) DO UPDATE SET details=excluded.details,updated_at=excluded.updated_at',(workspace,json.dumps(details,ensure_ascii=False),datetime.now(timezone.utc).isoformat()))

    def get_budget(self,profile):
        if profile not in ('Personal','Business'):raise ValueError('Invalid workspace')
        with self.connect() as c:
            row=c.execute('SELECT details FROM saved_budget WHERE profile=?',(profile,)).fetchone()
        return json.loads(row[0]) if row else None

    def save_budget(self,profile,details):
        if profile not in ('Personal','Business'):raise ValueError('Invalid workspace')
        if float(details.get('income',0))<0 or any(float(x)<0 for x in details.get('targets',{}).values()):
            raise ValueError('Budget values must be nonnegative')
        with self.connect() as c:
            c.execute('INSERT INTO saved_budget(profile,details,saved_at) VALUES(?,?,?) ON CONFLICT(profile) DO UPDATE SET details=excluded.details,saved_at=excluded.saved_at', (profile,json.dumps(details,ensure_ascii=False),datetime.now(timezone.utc).isoformat()))

    def tax_tags(self,profile):
        if profile not in ('Personal','Business'): raise ValueError('Invalid workspace')
        with self.connect() as c:
            return {rid:{'tag':tag,'note':note} for rid,tag,note in c.execute('SELECT record_id,tag,note FROM tax_tags WHERE profile=?',(profile,))}

    def save_tax_tags(self,profile,changes):
        if profile not in ('Personal','Business'): raise ValueError('Invalid workspace')
        from tax_center import TAGS
        with self.connect() as c:
            for record_id,entry in changes.items():
                tag=str(entry.get('tag','Not reviewed'))
                if tag not in TAGS: raise ValueError('Invalid tax classification')
                if len(record_id)>100: raise ValueError('Invalid record identifier')
                note=str(entry.get('note',''))[:300]
                c.execute('INSERT INTO tax_tags(profile,record_id,tag,note,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(profile,record_id) DO UPDATE SET tag=excluded.tag,note=excluded.note,updated_at=excluded.updated_at', (profile,record_id,tag,note,datetime.now(timezone.utc).isoformat()))

    def tax_sales_entries(self,profile):
        if profile not in ('Personal','Business'):raise ValueError('Invalid workspace')
        with self.connect() as c:
            rows=c.execute('SELECT id,period,gross_sales,taxable_sales,tax_collected,tax_remitted,notes FROM tax_sales_ledger WHERE profile=? ORDER BY period,id',(profile,)).fetchall()
        return [dict(zip(['id','period','gross_sales','taxable_sales','tax_collected','tax_remitted','notes'],row)) for row in rows]

    def add_tax_sales_entry(self,profile,period,gross_sales,taxable_sales,tax_collected,tax_remitted,notes=''):
        if profile!='Business':raise ValueError('Business workspace required')
        if not isinstance(period,str) or len(period)!=7 or period[4]!='-' or not(period[:4].isdigit() and period[5:].isdigit()) or not 1<=int(period[5:])<=12:raise ValueError('Month must be YYYY-MM')
        values=[float(x) for x in (gross_sales,taxable_sales,tax_collected,tax_remitted)]
        from math import isfinite
        if not all(isfinite(x) and x>=0 for x in values):raise ValueError('Amounts must be finite and nonnegative')
        if values[1]>values[0]:raise ValueError('Taxable sales cannot exceed gross sales')
        with self.connect() as c:
            c.execute('INSERT INTO tax_sales_ledger(profile,period,gross_sales,taxable_sales,tax_collected,tax_remitted,notes,updated_at) VALUES(?,?,?,?,?,?,?,?)',(profile,period,*values,str(notes)[:300],datetime.now(timezone.utc).isoformat()))

    def delete_tax_sales_entry(self,profile,entry_id):
        if profile!='Business':raise ValueError('Business workspace required')
        with self.connect() as c:
            c.execute('DELETE FROM tax_sales_ledger WHERE profile=? AND id=?',(profile,int(entry_id)))

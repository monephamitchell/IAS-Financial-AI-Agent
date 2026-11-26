"""IAS pilot: local-only financial analysis, transparent rules, validation, and review."""
from __future__ import annotations
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
import io
import re
import csv
import pandas as pd

CATEGORIES = {
 'Personal': ['Housing','Mortgage','Rent','Home Maintenance','Property Tax','HOA Fees','Utilities','Electricity','Water & Sewer','Gas Utility','Internet','Mobile Phone','Groceries','Dining','Transportation','Fuel','Vehicle Maintenance','Auto Loans','Auto Insurance','Insurance','Health Insurance','Home Insurance','Healthcare','Dental','Prescriptions','Childcare','Education','Tuition','Student Loans','Subscriptions','Streaming','Software','Memberships','Debt Payments','Credit Card Payments','Personal Loans','Savings','Emergency Fund','Investments','Retirement','Household Supplies','Shopping','Clothing','Personal Care','Beauty & Wellness','Entertainment','Travel','Gifts & Donations','Pet Supplies','Pet Care','Taxes','Bank Fees','Income','Salary','Self Employment Income','Other Income','Transfers','Refunds','Uncategorized'],
 'Business': ['Business Revenue','Sales Revenue','Service Revenue','Other Business Income','Payroll','Contractors','Employee Benefits','Office Supplies','Utilities','Internet & Phone','Software & Subscriptions','Hosting & Cloud Services','Business Insurance','Rent & Facilities','Repairs & Maintenance','Professional Services','Accounting & Legal','Advertising & Marketing','Sales & Commissions','Equipment','Computer Hardware','Inventory','Cost of Goods Sold','Shipping & Delivery','Travel & Transportation','Vehicle Expenses','Meals & Entertainment','Training & Education','Loan Payments','Interest Expense','Taxes & Fees','Licenses & Permits','Bank & Processing Fees','Merchant Fees','Refunds','Owner Draw','Owner Contribution','Transfers','Uncategorized']
}

RULES = {
 'Personal': {
  'Housing':['rent','mortgage','apartment lease'], 'Utilities':['electricity','internet service','water bill','utility bill'],
  'Subscriptions':['netflix','spotify','hulu','software subscription','subscription','membership'],
  'Auto Loans':['car loan','auto loan','vehicle finance'], 'Insurance':['insurance','geico','progressive'],
  'Transportation':['gas station','fuel','parking','toll','uber'], 'Groceries':['groceries','grocery','supermarket','kroger','h-e-b','aldi'],
  'Dining':['restaurant','dining','takeout','doordash'], 'Healthcare':['pharmacy','medical','doctor','dental'],
  'Debt Payments':['credit card payment','personal loan'], 'Household Supplies':['household supplies'],
  'Shopping':['clothing','shopping','retail purchase'], 'Entertainment':['movie theater','concert','recreation'],
  'Income':['salary','paycheck','customer payment','consulting revenue','payroll deposit']
 },
 'Business': {
  'Business Revenue':['customer payment','client payment','consulting revenue','sales revenue','service income'],
  'Payroll':['employee wages','payroll expense','staff salary'], 'Office Supplies':['office supplies','printer paper','stationery'],
  'Utilities':['internet service','electricity','water bill','utility bill'],
  'Software & Subscriptions':['software subscription','cloud hosting','accounting software','saas'],
  'Business Insurance':['business insurance','liability insurance','commercial auto insurance'],
  'Rent & Facilities':['office rent','facility maintenance','commercial lease'],
  'Professional Services':['accounting services','legal services','consulting fees'],
  'Advertising & Marketing':['advertising','marketing campaign','google ads'],
  'Equipment':['equipment purchase','computer equipment','machinery'],
  'Travel & Transportation':['business travel','airfare','business parking'],
  'Loan Payments':['business loan','loan repayment'],
  'Taxes & Fees':['business tax','license fee','permit fee'],
  'Bank & Processing Fees':['bank fee','processing fee','merchant fee']
 }
}
REQUIRED = ['date','description','amount']
OPTIONAL = ['category','subcategory','account','notes','reference','recurring','payment_status']
SENSITIVE = {'Transfers','Auto Loans','Debt Payments','Loan Payments'}
TRANSFER_TERMS = ['internal transfer','account transfer','savings transfer','transfer between accounts','credit card payment']


def norm(text):
    return ' '.join(str(text).casefold().split())


def contains(text, phrase):
    return bool(re.search(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text,re.I))


def read_upload(uploaded):
    """Read CSV or XLSX (first Transactions sheet if available) with size limit."""
    data = uploaded.getvalue()
    if len(data) > 6_000_000:
        raise ValueError('This pilot accepts files up to 6 MB. Please split larger files.')
    ext = uploaded.name.lower().rsplit('.',1)[-1]
    try:
        if ext == 'csv':
            df = pd.read_csv(io.BytesIO(data),dtype=str,keep_default_na=False,encoding='utf-8-sig',skip_blank_lines=True)
        elif ext == 'xlsx':
            xls = pd.ExcelFile(io.BytesIO(data))
            chosen = 'Transactions' if 'Transactions' in xls.sheet_names else xls.sheet_names[0]
            df = pd.read_excel(xls,sheet_name=chosen,dtype=str,keep_default_na=False)
        else:
            raise ValueError('Please upload a .csv or .xlsx file.')
    except (UnicodeDecodeError, csv.Error, pd.errors.ParserError, ValueError) as exc:
        raise ValueError(f'IAS could not read your file: {exc}') from exc
    if len(df) > 20_000:
        raise ValueError('This pilot accepts up to 20,000 rows per file.')
    df.columns = [str(c).strip().lower() for c in df.columns]
    if len(set(df.columns)) != len(df.columns):
        raise ValueError('Duplicate column names detected. Keep each heading once.')
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError('Missing columns: '+', '.join(missing)+'. Download a starter template to see the required layout.')
    return df


def process_dataframe(df,profile,lookup=None):
    """Return data for UI/reports. Signed amounts are cash movements, not accounting income."""
    if profile not in CATEGORIES:
        raise ValueError('Choose Personal or Business.')
    if lookup is None: lookup=lambda p,d: None
    valid, issues, duplicates, seen = [], [], [], set()
    for idx, row in df.reset_index(drop=True).iterrows():
        number=idx+2
        date_s=str(row.get('date','')).strip()
        desc=str(row.get('description','')).strip()
        amount_s=str(row.get('amount','')).strip().replace(',','')
        reasons=[]
        try:
            # Excel often yields '2026-08-01 00:00:00' for a date cell.
            # Accept ISO date/datetime and common Excel display dates, then normalize.
            dt = pd.to_datetime(date_s, errors='raise', dayfirst=False).date()
            if not (1900 <= dt.year <= 2100): raise ValueError()
            date_s = dt.isoformat()
        except ValueError:
            reasons.append('Use a valid date in YYYY-MM-DD format.')
        if not desc: reasons.append('Add a transaction description.')
        try:
            amount=Decimal(amount_s)
            if not amount.is_finite(): raise InvalidOperation()
        except (InvalidOperation, ValueError):
            reasons.append('Enter a valid amount (e.g. -45.50 or 200.00).')
            amount=Decimal('0')
        if reasons:
            issues.append({'Source row':number,'Description':desc,'Issue':'; '.join(reasons)})
            continue
        key=(date_s,norm(desc),amount)
        if key in seen:
            duplicates.append({'Source row':number,'Description':desc,'Amount':float(amount),'Issue':'Potential identical duplicate. Verify before including.'})
            continue
        seen.add(key)
        category,source,reason,review=categorize(desc,amount,profile,lookup(profile,desc))
        supplied=str(row.get('category','')).strip()
        if supplied and supplied in CATEGORIES[profile]:
            # Respect a category the person explicitly entered. Do not create
            # a massive review queue just because a rule suggested another label.
            # Preserve genuine transfer/loan/refund and ambiguity safeguards.
            if supplied!=category:
                category=supplied;source='category supplied in file'
            if reason=='No clear matching category.':
                reason='';review=False
            elif 'No clear matching category.' in reason:
                reason=reason.replace('No clear matching category.; ','').replace('; No clear matching category.','')
                review=bool(reason)
        valid.append({'Date':date_s,'Description':desc,'Amount':float(amount),'Category':category,'Source':source,
            'Review required':review,'Review reason':reason,'Account':str(row.get('account','')).strip(),
            'Notes':str(row.get('notes','')).strip(), 'Reference':str(row.get('reference','')).strip(),
            'Subcategory':str(row.get('subcategory','')).strip(), 'Recurring':str(row.get('recurring','')).strip(),
            'Payment status':str(row.get('payment_status','')).strip(),
            'Source row':number})
    inflows=sum(Decimal(str(x['Amount'])) for x in valid if x['Amount']>0)
    outflows=sum(-Decimal(str(x['Amount'])) for x in valid if x['Amount']<0)
    return {'profile':profile,'transactions':valid,'issues':issues,'duplicates':duplicates,
            'review':[x for x in valid if x['Review required']],
            'summary':{'inflows':inflows,'outflows':outflows,'net':inflows-outflows,'valid':len(valid),'invalid':len(issues),'duplicates':len(duplicates)},
            'plan':['Import and validate','Calculate cash movements','Check approved feedback','Categorize transactions','Flag items for review','Prepare reports']}


def categorize(desc,amount,profile,remembered=None):
    matches=[]
    if any(contains(desc,t) for t in TRANSFER_TERMS):
        baseline='Transfers'
    else:
        for category, terms in RULES[profile].items():
            if any(contains(desc,t) for t in terms): matches.append(category)
        baseline=matches[0] if len(matches)==1 else 'Uncategorized'
    category = remembered if remembered in CATEGORIES[profile] else baseline
    source = 'approved correction' if remembered in CATEGORIES[profile] else 'category rules'
    reasons=[]
    if category=='Uncategorized': reasons.append('No clear matching category.')
    if len(matches)>1: reasons.append('More than one category rule matched.')
    if category in SENSITIVE or baseline in SENSITIVE or any(contains(desc,t) for t in TRANSFER_TERMS):
        reasons.append('Transfer/loan/debt payments need accounting review.')
    revenue={'Income','Business Revenue'}
    if category in revenue and amount<0: reasons.append('Negative amount assigned to income.')
    if category not in revenue|{'Transfers','Uncategorized'} and amount>0:
        reasons.append('Positive amount assigned to a spending category; may be a refund.')
    if baseline == 'Uncategorized' and remembered and remembered in CATEGORIES[profile]:
        # Approved correction resolves unknown but not special-risk checks
        reasons=[r for r in reasons if r!='No clear matching category.']
    return category, source, '; '.join(dict.fromkeys(reasons)), bool(reasons)


def csv_bytes(headers,rows):
    buf=io.StringIO(); writer=csv.DictWriter(buf,fieldnames=headers,extrasaction='ignore');writer.writeheader()
    for r in rows:
        record={}
        for h in headers:
            v=r.get(h,'')
            if v is None: v=''
            if isinstance(v,Decimal): v=f'{v:.2f}'
            if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')): v="'"+v
            record[h]=v
        writer.writerow(record)
    return ('\ufeff'+buf.getvalue()).encode('utf-8')


def export_files(results):
    s=results['summary']
    summary=[{'Metric':k,'Value':f'{v:.2f}' if isinstance(v,Decimal) else v} for k,v in [
        ('Financial profile',results['profile']),('Valid transactions',s['valid']),('Invalid records',s['invalid']),
        ('Potential duplicates',s['duplicates']),('Total cash inflows',s['inflows']),('Total cash outflows',s['outflows']),
        ('Net cash movement',s['net']),('Transactions requiring review',len(results['review']))]]
    q=[{'Type':'Invalid record',**x} for x in results['issues']]+[{'Type':'Potential duplicate',**x} for x in results['duplicates']]
    return {
      'Summary':csv_bytes(['Metric','Value'],summary),
      'Transactions':csv_bytes(['Date','Description','Amount','Category','Source','Review required','Review reason','Account','Notes','Reference','Source row'],results['transactions']),
      'Review queue':csv_bytes(['Date','Description','Amount','Category','Review reason','Source row'],results['review']),
      'Data quality':csv_bytes(['Type','Source row','Description','Amount','Issue'],q)
    }

# Streamlined beginner-facing category choices. Legacy detailed categories remain
# accepted for backwards compatibility with older templates and uploaded files.
SIMPLE_CATEGORIES = {
    'Personal': ['Income','Housing','Utilities','Groceries','Dining','Transportation',
        'Insurance','Healthcare','Education','Childcare','Subscriptions','Shopping',
        'Personal Care','Entertainment','Travel','Debt Payments','Savings',
        'Transfers','Refunds','Fees','Other','Uncategorized'],
    'Business': ['Business Revenue','Payroll','Contractors','Rent & Facilities',
        'Utilities','Software & Subscriptions','Office & Equipment','Marketing',
        'Professional Services','Insurance','Travel & Meals','Taxes & Fees',
        'Loan Payments','Owner Transactions','Transfers','Refunds','Other','Uncategorized']
}
for _profile,_cats in SIMPLE_CATEGORIES.items():
    for _category in _cats:
        if _category not in CATEGORIES[_profile]: CATEGORIES[_profile].append(_category)

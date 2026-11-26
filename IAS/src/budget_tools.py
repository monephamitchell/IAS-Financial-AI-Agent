"""Deterministic budget helpers. No API calls or unsupported accounting claims."""
from collections import defaultdict
from datetime import date

BUDGET_CATEGORIES={
 'Personal':['Housing','Groceries','Transportation','Utilities','Childcare','Insurance','Healthcare','Education','Subscriptions','Dining','Shopping','Debt Payments','Savings','Other'],
 'Business':['Payroll','Rent & Facilities','Office Supplies','Software & Subscriptions','Utilities','Marketing','Professional Services','Equipment','Insurance','Loan Payments','Taxes & Fees','Inventory','Savings','Other']
}
EXCLUDE_FROM_SPENDING={'Transfers','Auto Loans','Debt Payments','Loan Payments','Credit Card Payments','Owner Contribution','Owner Draw','Savings','Investments'}

def category_spending_summary(results):
    totals=defaultdict(float)
    for row in (results or {}).get('transactions',[]):
        amount=float(row.get('Amount',0))
        category=str(row.get('Category','Uncategorized'))
        if amount<0 and category not in EXCLUDE_FROM_SPENDING:
            totals[category]+=abs(amount)
    return dict(sorted(totals.items(),key=lambda v:-v[1]))

def monthly_spending_trend(results):
    totals=defaultdict(lambda:{'Money in':0.0,'Money out':0.0})
    for row in (results or {}).get('transactions',[]):
        try:
            month=date.fromisoformat(str(row['Date'])[:10]).strftime('%Y-%m')
            amount=float(row['Amount'])
        except (KeyError,ValueError,TypeError):continue
        totals[month]['Money in' if amount>=0 else 'Money out']+=abs(amount)
    return [{'Month':k,'Money in':round(v['Money in'],2),'Money out':round(v['Money out'],2)} for k,v in sorted(totals.items())]

def suggested_targets(results,profile):
    trend=monthly_spending_trend(results)
    if not trend:return {}
    # Observed monthly average, not an AI prediction or guarantee.
    months=len(trend)
    categories=category_spending_summary(results)
    return {k:round(v/months,2) for k,v in categories.items() if k in BUDGET_CATEGORIES[profile]}

def insights_for(results,profile):
    if not results:return []
    s=results['summary']
    hints=[]
    review=len(results.get('review',[]))
    if review:
        hints.append({'message':f'🛡️ {review} transaction(s) need your review before the categories can be considered finalized.', 'question':'Why were some of my transactions flagged, and what should I check?'})
    costs=category_spending_summary(results)
    if costs:
        category,amount=next(iter(costs.items()))
        hints.append({'message':f'📊 {category} is the largest categorized cash outflow in this upload (${amount:,.2f}).', 'question':f'Help me understand how to evaluate my {category} spending without assuming every cash outflow is an expense.'})
    if float(s['outflows'])>float(s['inflows']):
        hints.append({'message':'💡 Cash outflows exceed cash inflows in this upload. Review the period, transfers, and timing before drawing conclusions.', 'question':'Explain why my cash outflows could exceed inflows and how I can review this.'})
    else:
        hints.append({'message':f'✨ Net cash movement is ${float(s["net"]):,.2f} for the uploaded transactions. Transfers and debt payments can affect this figure.', 'question':'Explain the difference between positive cash movement and actual savings or profit.'})
    return hints

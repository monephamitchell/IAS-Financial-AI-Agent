"""Scoped, auditable cash-outflow comparisons for the local IAS pilot.

The comparison intent is handled before generic financial summaries. This module
never performs remote calls, writes financial records, or substitutes periods.
"""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal
import re
from agent_orchestrator import _loaded, _money, get_verified_summary

_MONTHS = {name: i for i,name in enumerate(('january','february','march','april','may','june',
                                            'july','august','september','october','november','december'), 1)}
_ALIASES = {**_MONTHS, **{k[:3]:v for k,v in _MONTHS.items()}}
_MONTH_RX = '|'.join(sorted(_ALIASES, key=len, reverse=True))
_COMPARISON_RX = re.compile(r'\b(compare|comparison|comparative|versus|vs\.?|against|difference between|relative to)\b', re.I)
_FINANCE_RX = re.compile(r'\b(financ\w*|business|personal|spend\w*|expense\w*|outflow\w*|cash|transaction\w*|cost\w*|revenue|income|month\w*|year\w*|period\w*)\b',re.I)
_BUDGET_RX = re.compile(r'\b(budget|target|allocation|planned spending)\b',re.I)


def recognizes_period_comparison(question: str) -> bool:
    """Prioritize time-period comparisons but leave budget comparisons to their own tools."""
    q=' '.join(str(question).lower().split())
    return bool(_COMPARISON_RX.search(q) and _FINANCE_RX.search(q) and not _BUDGET_RX.search(q))


def parse_comparison_periods(question: str) -> list[dict]:
    """Extract two explicit calendar periods without guessing missing years.

    Supported forms: October 2026, Oct 2026, 2026-10, 2025, full year 2025.
    Unspecified years/quarters require clarification; no default to all data.
    """
    q=' '.join(str(question).lower().split())
    found=[]
    occupied=[]
    for m in re.finditer(r'(?<!\d)(20\d{2})[-/](0?[1-9]|1[0-2])(?!\d)',q):
        year=int(m.group(1)); month=int(m.group(2))
        found.append((m.start(),{'key':f'{year:04d}-{month:02d}','kind':'month','label':f'{year:04d}-{month:02d}'}))
        occupied.append(m.span())
    month_rx=r'\b('+_MONTH_RX+r')\.?\s*,?\s*(20\d{2})\b'
    for m in re.finditer(month_rx,q):
        year=int(m.group(2)); month=_ALIASES[m.group(1)]
        found.append((m.start(),{'key':f'{year:04d}-{month:02d}','kind':'month','label':f'{year:04d}-{month:02d}'}))
        occupied.append(m.span())
    for m in re.finditer(r'\b20\d{2}\b',q):
        if not any(a<=m.start()<b for a,b in occupied):
            year=m.group(0)
            found.append((m.start(),{'key':year,'kind':'year','label':year}))
            occupied.append(m.span())
    found.sort(key=lambda x:x[0])
    periods=[]
    for _,p in found:
        if p not in periods:
            periods.append(p)
    # Don't turn "October" with no year into an implicit period.
    masked=list(q)
    for a,b in occupied:
        for i in range(a,b):masked[i]=' '
    remaining=''.join(masked)
    if re.search(r'\b('+_MONTH_RX+r')\b',remaining):
        raise ValueError('Please specify the year for every named month. No comparison was performed.')
    if re.search(r'\b(quarter|q[1-4]|last month|this month|last year|year to date|ytd)\b',remaining):
        raise ValueError('Please specify two calendar months or years; relative periods and quarters are not supported in this pilot.')
    if len(periods)!=2:
        raise ValueError('A period comparison needs two distinct, explicit periods, such as September 2026 and October 2026. No comparison was performed.')
    return periods


def compare_periods(results: dict | None, workspace: str, question: str) -> dict:
    """Run verifiable read-only steps. Every failure stops before producing numbers."""
    steps=['verify_source_data','interpret_requested_periods','check_period_data','validate_comparability',
           'calculate_period_outflows','prepare_comparison']
    plan=[{'tool':step,'status':'pending'} for step in steps]
    outputs={}
    def run(idx, fn):
        try:
            value=fn()
            plan[idx]['status']='completed'
            outputs[plan[idx]['tool']]=value
            return value
        except (ValueError,TypeError,KeyError,ArithmeticError) as err:
            plan[idx].update(status='blocked', message=str(err))
            for p in plan[idx+1:]:p['status']='not_run'
            raise
    try:
        run(0,lambda:get_verified_summary(results,workspace))
        tx=_loaded(results,workspace)['transactions']
        periods=run(1,lambda:parse_comparison_periods(question))
        def scoped_rows(period):
            key=period['key']
            return [r for r in tx if str(r.get('Date','')).startswith(key)
                    and (period['kind']=='month' or str(r.get('Date',''))[:4]==key)]
        def check():
            selected=[scoped_rows(p) for p in periods]
            missing=[p['label'] for p,rows in zip(periods,selected) if not rows]
            if missing:
                raise ValueError('No accepted transactions are available for '+', '.join(missing)+'. IAS cannot compare these periods or replace missing records with other dates.')
            return selected
        selected=run(2,check)
        def compatible():
            if periods[0]['kind']!=periods[1]['kind']:
                raise ValueError('The requested periods have different durations (one month versus one year). IAS will not compare unadjusted totals as if they were equivalent. Choose two months or two complete years.')
            if periods[0]['kind']=='year':
                for p,rows in zip(periods,selected):
                    actual={str(r.get('Date',''))[:7] for r in rows}
                    if len(actual)!=12:
                        raise ValueError(f"{p['label']} contains accepted transactions in only {len(actual)} of 12 months. A full-year comparison would be misleading.")
            return {'duration':periods[0]['kind'],'comparable':True}
        run(3,compatible)
        def amounts():
            data=[]
            for p,rows in zip(periods,selected):
                paid=sum((-_money(r['Amount']) for r in rows if _money(r['Amount'])<0),Decimal('0.00'))
                categories=defaultdict(lambda:Decimal('0.00'))
                for row in rows:
                    amount=_money(row['Amount'])
                    if amount<0:categories[str(row.get('Category') or 'Uncategorized')]-=amount
                data.append({'period':p['label'],'accepted':len(rows),'cash_paid':paid,'categories':dict(categories)})
            return {'periods':data, 'difference':data[1]['cash_paid']-data[0]['cash_paid']}
        calculation=run(4,amounts)
        run(5,lambda:{'explanation':'Cash outflows only, not audited expenses or profit.','user_approval_required':False})
        return {'status':'complete','verified':True,'goal':'period_comparison','plan':plan,'outputs':outputs,
                'comparison':calculation,'proposed_actions':[]}
    except (ValueError,TypeError,KeyError,ArithmeticError) as err:
        return {'status':'blocked','verified':False,'goal':'period_comparison','plan':plan,'outputs':outputs,
                'error':str(err),'comparison':None,'proposed_actions':[]}


def format_comparison(result: dict, currency: str='$') -> str:
    if result['status']=='blocked':
        return 'I cannot complete that period comparison: '+result['error']+' No report was generated and no financial records were changed.'
    data=result['comparison']['periods']
    delta=result['comparison']['difference']
    direction='higher' if delta>0 else 'lower' if delta<0 else 'the same'
    detail=(f"Cash paid in {data[0]['period']}: **{currency}{data[0]['cash_paid']:,.2f}** "
            f"({data[0]['accepted']} accepted transactions). "
            f"Cash paid in {data[1]['period']}: **{currency}{data[1]['cash_paid']:,.2f}** "
            f"({data[1]['accepted']} accepted transactions). ")
    if delta==0:detail+='Cash outflow totals are equal.'
    else:detail+=f"The second period is **{currency}{abs(delta):,.2f} {direction}** than the first."
    return detail+' This read-only comparison uses accepted cash transactions, not audited accounting expenses or profit.'

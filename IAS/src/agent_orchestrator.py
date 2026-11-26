"""Human-supervised IAS planning-and-execution agent.

A narrow, auditable process agent. It plans from a supported user goal, invokes
real deterministic read-only tools, verifies their results, and prepares an
explicit UI action when a separate user approval or export is required.
No payments, tax filing, silent mutations or remote API calls are performed.
"""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
from collections import defaultdict
from datetime import datetime
from typing import Any
import re

SUPPORTED_GOALS = {
    'financial_health': 'Summarize verified financial cash movements',
    'review_exceptions': 'Identify items that require human review',
    'prepare_report': 'Prepare a report from analyzed transactions',
    'budget_assessment': 'Compare analyzed spending with an approved budget',
}


def recognize_goal(question: str) -> str | None:
    """Route supported finance requests; unknown requests remain conversational."""
    q = ' '.join(str(question).casefold().split())
    if re.search(r'\b(report|export|download|pdf)\b', q) and re.search(r'\b(financ|spend|business|transaction|cash|report|summary)\w*', q):
        return 'prepare_report'
    if re.search(r'\b(flag|unusual|suspicious|exception|review|duplicate|anomal|uncategorized)\w*', q):
        return 'review_exceptions'
    if re.search(r'\b(budget|overspend|over budget|under budget|target|allocation)\w*', q) and re.search(r'\b(compare|assess|check|review|how|spend|performance|against|doing)\w*', q):
        return 'budget_assessment'
    if (re.search(r'\b(financ|cash|money|inflow|outflow|spend|performance|income|expense)\w*', q)
        and re.search(r'\b(how|look|summari|overview|analy|explain|status|health|check|trend|total|doing|insight)\w*', q)):
        return 'financial_health'
    return None


def _money(value: Any) -> Decimal:
    try:
        amount = Decimal(str(value))
        if not amount.is_finite(): raise ValueError('Non-finite amount')
        return amount.quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError) as exc:
        raise ValueError('Invalid numeric value in analysis') from exc


def _loaded(results: dict | None, workspace: str) -> dict:
    if workspace not in ('Personal', 'Business'):
        raise ValueError('Unknown workspace')
    if results is None or not isinstance(results.get('summary'), dict):
        raise ValueError('No completed analysis loaded for this workspace. Open Start Analysis.')
    if results.get('profile') != workspace:
        raise ValueError('Workspace mismatch: current analysis belongs to a different workspace.')
    return results


def get_verified_summary(results: dict | None, workspace: str) -> dict:
    r = _loaded(results, workspace)
    tx = r.get('transactions', [])
    # Recalculate from the underlying accepted records, not from claimed dashboard totals.
    money_in = sum((_money(x['Amount']) for x in tx if _money(x['Amount']) > 0), Decimal('0'))
    money_out = sum((-_money(x['Amount']) for x in tx if _money(x['Amount']) < 0), Decimal('0'))
    s = r['summary']
    if (money_in != _money(s.get('inflows', 0)) or money_out != _money(s.get('outflows', 0))
            or money_in-money_out != _money(s.get('net', 0)) or len(tx) != int(s.get('valid', -1))):
        raise ValueError('Verification failed: financial totals do not match accepted transactions.')
    return {'accepted':len(tx), 'cash_received':money_in, 'cash_paid':money_out,
            'net_cash_movement':money_in-money_out, 'invalid':int(s.get('invalid', 0)),
            'flagged':len(r.get('review', [])), 'workspace':workspace}


def get_category_breakdown(results: dict, workspace: str) -> list[dict]:
    r = _loaded(results, workspace)
    sums = defaultdict(lambda: Decimal('0'))
    for row in r.get('transactions', []):
        amount = _money(row['Amount'])
        if amount < 0:
            sums[str(row.get('Category') or 'Uncategorized')] += -amount
    return [{'category':k,'cash_paid':v} for k,v in sorted(sums.items(),key=lambda x:(-x[1],x[0]))]


def get_review_details(results: dict, workspace: str) -> list[dict]:
    r = _loaded(results, workspace)
    return [{'date':str(x.get('Date','')), 'description':str(x.get('Description',''))[:100],
             'reason':str(x.get('Review reason',''))[:180]}
            for x in r.get('review', [])[:10]]


def compare_budget(results: dict, workspace: str, budget: dict | None) -> dict:
    _loaded(results, workspace)
    if not budget or not budget.get('targets'):
        raise ValueError('No approved budget saved for this workspace. Open Budget Planner.')
    # Monthly targets cannot be meaningfully compared to multiple months of uploads.
    months={str(row.get('Date',''))[:7] for row in results.get('transactions',[]) if row.get('Date')}
    if len(months) != 1:
        raise ValueError('Budget comparison requires one month of transactions; this upload spans multiple months. Filter to one month first.')
    spending = {x['category']:x['cash_paid'] for x in get_category_breakdown(results, workspace)}
    items=[]
    for category, target in budget['targets'].items():
        cap = _money(target)
        if cap < 0: raise ValueError('Budget targets cannot be negative')
        actual = spending.get(str(category),Decimal('0'))
        items.append({'category':str(category), 'target':cap,'cash_paid':actual,'variance':cap-actual})
    return {'comparisons':items, 'caution':'Compare a single month with a single-month budget; cash payments are not automatically accounting expenses.'}


PLAN_STEPS = {
    'financial_health': ['verify_summary','category_breakdown'],
    'review_exceptions': ['verify_summary','review_details'],
    'prepare_report': ['verify_summary','category_breakdown','review_details','report_navigation'],
    'budget_assessment': ['verify_summary','budget_compare'],
}


def make_plan(goal: str, workspace: str) -> list[dict]:
    if goal not in SUPPORTED_GOALS: raise ValueError('Unsupported goal')
    if workspace not in ('Personal','Business'): raise ValueError('Unknown workspace')
    return [{'tool':tool,'status':'pending','workspace':workspace} for tool in PLAN_STEPS[goal]]


def run_goal(goal: str, results: dict | None, workspace: str, budget: dict | None = None) -> dict:
    """Execute a supported goal; return machine-readable audit and proposed UI actions."""
    plan=make_plan(goal,workspace)
    outputs={}
    proposed_actions=[]
    funcs={
        'verify_summary':lambda:get_verified_summary(results,workspace),
        'category_breakdown':lambda:get_category_breakdown(results,workspace),
        'review_details':lambda:get_review_details(results,workspace),
        'budget_compare':lambda:compare_budget(results,workspace,budget),
        'report_navigation':lambda:{'status':'ready_for_user_to_export','page':'Reports'},
    }
    for step in plan:
        try:
            result=funcs[step['tool']]()
            outputs[step['tool']]=result
            step['status']='completed'
            if step['tool']=='report_navigation':
                step['status']='pending_user_action'
                proposed_actions.append({'type':'navigate','page':'Reports'})
        except (ValueError, KeyError, TypeError, OverflowError) as error:
            step['status']='blocked'
            step['message']=str(error)
            # Stop dependent steps: don't report a success if verification fails.
            for remaining in plan[plan.index(step)+1:]:
                remaining['status']='not_run'
            return {'goal':goal,'status':'blocked','plan':plan,'outputs':outputs,
                    'proposed_actions':[],'error':str(error),'verified':False}
    return {'goal':goal,'status':'awaiting_user' if proposed_actions else 'complete',
            'plan':plan,'outputs':outputs,'proposed_actions':proposed_actions,'verified':True}


def format_result(result: dict, currency: str = '$') -> str:
    if result['status']=='blocked':
        return 'I could not complete the workflow: '+str(result['error'])+' No financial records were changed.'
    totals=result['outputs']['verify_summary']
    def cash(n):return f'{currency}{n:,.2f}'
    answer=(f"**{totals['workspace']} analysis verified:** {totals['accepted']} accepted transactions, "
            f"{cash(totals['cash_received'])} cash received, {cash(totals['cash_paid'])} cash paid, "
            f"and {cash(totals['net_cash_movement'])} net cash movement. "
            f"There are {totals['flagged']} review flags and {totals['invalid']} invalid rows.")
    if 'category_breakdown' in result['outputs']:
        top=result['outputs']['category_breakdown'][:3]
        if top: answer+=' Largest cash-outflow categories: '+', '.join(f"{x['category']} ({cash(x['cash_paid'])})" for x in top)+'.'
    if 'review_details' in result['outputs']:
        details=result['outputs']['review_details']
        if details:
            answer+=' Review examples: '+'; '.join(f"{x['description']} — {x['reason']}" for x in details[:3])+'.'
        else: answer+=' No accepted transactions are flagged for review.'
    if 'budget_compare' in result['outputs']:
        comparisons=result['outputs']['budget_compare']['comparisons']
        over=[x for x in comparisons if x['variance']<0]
        answer+= (' Categories above their approved targets: '+', '.join(f"{x['category']} ({cash(-x['variance'])} over)" for x in over[:5])+'.' if over else ' No categories exceed the approved targets in the current analysis.')
        answer+=' Compare only equivalent time periods.'
    if result['status']=='awaiting_user':
        answer+=' The report is ready to open in Reports; **nothing has been downloaded or saved by the agent**.'
    answer+=' These are **cash movements**, not audited profit, deductible expenses, or tax liabilities. IAS performed this read-only workflow locally.'
    return answer


def try_local_agent(question: str, results: dict | None, workspace: str, budget: dict | None=None, currency: str='$') -> tuple[str,list[dict],dict] | None:
    goal=recognize_goal(question)
    if not goal:return None
    result=run_goal(goal,results,workspace,budget)
    return format_result(result,currency),result['proposed_actions'],result

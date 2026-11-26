"""IAS's auditable transaction-processing workflow (planning then execution).

One core processor handles validation, categorization and exception detection as a
single processing tool. Subsequent steps actually inspect and verify its result.
The plan never claims that multiple separate processing calls happened.
"""
from __future__ import annotations
from core import process_dataframe
from agent_orchestrator import get_verified_summary, get_category_breakdown


def build_plan(profile, row_count):
    if profile not in ('Personal','Business'):raise ValueError('Unknown workspace')
    if row_count<1:raise ValueError('No transactions to analyze')
    return [
        {'step':'Process and validate uploaded data','tool':'core.process_dataframe','status':'pending'},
        {'step':'Verify accepted rows and cash totals','tool':'agent_orchestrator.get_verified_summary','status':'pending'},
        {'step':'Calculate cash-outflow categories','tool':'agent_orchestrator.get_category_breakdown','status':'pending'},
        {'step':'Determine next human action','tool':'agent_workflow.review_decision','status':'pending'},
    ]


def execute_analysis(df,profile,lookup=None):
    plan=build_plan(profile,len(df))
    result=None
    try:
        result=process_dataframe(df,profile,lookup)
        plan[0]['status']='complete'
        verified=get_verified_summary(result,profile)
        plan[1]['status']='complete'
        plan[1]['evidence']=f"{verified['accepted']} accepted transactions, cash totals reconciled"
        outflows=get_category_breakdown(result,profile)
        plan[2]['status']='complete'
        plan[2]['evidence']=f'{len(outflows)} cash-outflow categories calculated'
        review_count=len(result['review'])
        invalid_count=result['summary']['invalid']+result['summary']['duplicates']
        plan[3]['status']='complete'
        plan[3]['evidence']=f'{review_count} items flagged; {invalid_count} invalid or duplicate rows'
    except (KeyError,ValueError,TypeError) as exc:
        for item in plan:
            if item['status']=='pending':
                item['status']='blocked'
                item['error']=str(exc)
                break
        raise ValueError('IAS could not safely complete analysis: '+str(exc)) from exc
    plan.append({'step':'Human transaction review' if review_count else 'Human review not required for accepted items',
                 'tool':'Review & Corrections' if review_count else 'dashboard',
                 'status':'needs_approval' if review_count else 'complete'})
    if invalid_count:
        plan.append({'step':'Resolve invalid or duplicate records','tool':'Reports: Data Quality','status':'needs_attention'})
    result['agent_plan']=plan
    result['next_action']='Review & Corrections' if review_count else ('Reports' if invalid_count else 'Dashboard')
    return result

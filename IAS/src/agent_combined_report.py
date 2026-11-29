"""Safely join an explicit comparison with a separately approved PDF report.

Two independent read-only workflows are executed in order. A failed comparison
blocks report drafting rather than silently producing a partial result.
"""
from __future__ import annotations
import re
from agent_period_comparison import recognizes_period_comparison, compare_periods, format_comparison
from agent_custom_report import recognizes_custom_report, build_custom_report, format_custom_report_summary

MONTH = r'(?:january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)'
TARGET = re.compile(r'\breport\b[^.!?\n]{0,100}?\b(?:for|covering)\s+('+MONTH+r'\s*,?\s*20\d{2}|20\d{2}[-/](?:0?[1-9]|1[0-2]))\b', re.I)


def recognizes_combined_report(question: str) -> bool:
    return recognizes_period_comparison(question) and recognizes_custom_report(question)


def run_combined_report(results, workspace, question, source='Current analysis', currency='$'):
    """Return reply, proposed actions, auditable plan and approval-bound draft.

    Never infer an intended report month from two comparison periods: require an
    explicit month after 'report for' or 'report covering'.
    """
    comparison = compare_periods(results, workspace, question)
    if not comparison['verified']:
        return format_comparison(comparison, currency), [], comparison, None
    match = TARGET.search(question)
    if not match:
        audit = {'status':'blocked','verified':False,'plan':comparison['plan']+[{
            'tool':'select_custom_report_target','status':'blocked',
            'message':'Specify the report month explicitly, e.g. prepare a report for October 2026.'}],
            'error':'Specify the report month explicitly, e.g. prepare a report for October 2026.',
            'proposed_actions':[]}
        return (format_comparison(comparison,currency)+'\n\nI also need a single explicit report target: '
                'please say **prepare a report for October 2026**. No PDF was generated.'), [], audit, None
    period = match.group(1)
    # Report planner accepts only ONE month; separate the explicit single-month
    # report from the two-month comparison, with both tasks audited in sequence.
    request = f'Analyze financial transactions, identify unusual expenses and review flags, and prepare a custom financial report for {period}.'
    report = build_custom_report(results,workspace,request,source)
    audit = {'status':report['status'], 'verified':report['verified'],
             'plan':comparison['plan'] + report['plan'],
             'proposed_actions':report['proposed_actions'],
             'comparison':comparison['comparison']}
    if not report['verified']:
        audit['error']=report['error']
    reply = format_comparison(comparison,currency)+'\n\n'+format_custom_report_summary(report)
    return reply, report['proposed_actions'], audit, report['draft']

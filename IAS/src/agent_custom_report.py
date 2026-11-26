"""Auditable, request-driven financial report agent. Local and read-only until user approves PDF export.

The draft differs from a dashboard export: it selects the reporting period, compares
monthly category cash outflows where prior data exist, inspects individual outliers
under a disclosed small-sample heuristic, and composes a bespoke narrative report.
No LLM, bank transfer, accounting reclassification, or tax decision is made.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape
import re
from typing import Any

from agent_orchestrator import _loaded, _money, get_verified_summary


def recognizes_custom_report(question: str) -> bool:
    q = ' '.join(str(question).lower().split())
    wants_output = bool(re.search(r'\b(report|brief|briefing|document|pdf|writeup|write-up)\b', q))
    wants_review = bool(re.search(r'\b(analy[sz]e|review|investigat\w*|unusual|outlier|exception\w*|flag\w*|expense\w*|spend\w*|financ\w*|monthly|custom|tailor\w*)\b',q))
    return wants_output and (wants_review or bool(re.search(r'\b20\d{2}\b',q)))



_MONTH_NAMES = {name: i for i, name in enumerate(
    ('january','february','march','april','may','june','july','august','september','october','november','december'), 1)}
_MONTH_PATTERN = '|'.join(_MONTH_NAMES)


def select_reporting_period(question: str, available_months: list[str]) -> dict:
    """Parse user-requested scope conservatively; never replace explicit scope with all data.

    This pilot supports exactly one explicit calendar month (or a clearly indicated
    latest month), plus all-data reports when no period was requested. Year-only,
    multiple-month and unclear period requests require clarification instead.
    """
    q = ' '.join(str(question).lower().split())
    mentions=[]
    # ISO and US numeric year-month forms.
    for m in re.finditer(r'(?<!\d)(20\d{2})[-/](0?[1-9]|1[0-2])(?!\d)', q):
        mentions.append((m.start(),f'{m.group(1)}-{int(m.group(2)):02d}'))
    # English full month names (January 2025 / Jan 2025 / January, 2025).
    month_aliases={name[:3]:i for name,i in _MONTH_NAMES.items()}
    month_aliases.update(_MONTH_NAMES)
    month_regex=r'\b('+'|'.join(sorted(month_aliases,key=len,reverse=True))+r')\.?\s*,?\s*(20\d{2})\b'
    for m in re.finditer(month_regex,q):
        mentions.append((m.start(),f'{m.group(2)}-{month_aliases[m.group(1)]:02d}'))
    periods=sorted({v for _,v in mentions})
    if len(periods)>1:
        raise ValueError('Multiple requested months ('+', '.join(periods)+') are not supported in one report. Please request one month at a time.')
    if re.search(r'\b(compare|comparison|versus|\bvs\.?|against)\b',q) and re.search(r'\b(quarter|year|months?|periods?)\b',q) and len(periods) != 1:
        raise ValueError('This reporting-period comparison needs one unambiguous month and compatible data. Please specify a single month and year.')
    # Detect unsupported explicit year-only or month-name-only reporting scopes.
    unparsed_years={m.group(0) for m in re.finditer(r'\b20\d{2}\b',q)}-{p[:4] for p in periods}
    if unparsed_years:
        raise ValueError('Reporting period '+', '.join(sorted(unparsed_years))+' is not a supported single month. Please specify a month and year.')
    if not periods:
        month_without_year=re.search(r'\b('+'|'.join(sorted(month_aliases,key=len,reverse=True))+r')\b',q)
        if month_without_year:
            raise ValueError('Please specify a year for '+month_without_year.group(0).title()+'; no report has been prepared.')
        if re.search(r'\b(month with no data|month without data|a specific month|a month with no|unavailable month)\b',q):
            raise ValueError('Please specify the exact month and year. No report has been prepared.')
    if periods:
        chosen=periods[0]
        if chosen not in available_months:
            raise ValueError(f'No accepted transactions were found for {chosen}. The requested period will not be replaced by other months.')
        return {'scope':chosen,'months_available':available_months,'basis':'explicit month and year'}
    wants_month=bool(re.search(r'\b(monthly|this month|latest month|last month|per month)\b',q))
    if wants_month:
        if not available_months:raise ValueError('No transaction months are available')
        return {'scope':available_months[-1],'months_available':available_months,'basis':'latest available transaction month'}
    return {'scope':'all months','months_available':available_months,'basis':'all accepted transactions (no period specified)'}


def _sum(values):
    return sum(values, Decimal('0.00'))


def build_custom_report(results: dict | None, workspace: str, question: str, source: str='Uploaded transactions') -> dict:
    """Return a new report draft with a real step log; never mutate input."""
    plan=[{'tool':name,'status':'pending'} for name in (
        'verify_source_data','select_reporting_period','analyze_period_cashflow',
        'compare_category_periods','screen_unusual_payments','inspect_review_queue','draft_custom_report','request_export_approval')]
    outputs={}
    def execute(index, function):
        try:
            output=function()
            outputs[plan[index]['tool']]=output
            plan[index]['status']='completed'
            return output
        except (ValueError,KeyError,TypeError,ArithmeticError) as err:
            plan[index].update(status='blocked',message=str(err))
            for later in plan[index+1:]:later['status']='not_run'
            raise
    try:
        verified=execute(0,lambda:get_verified_summary(results,workspace))
        loaded=_loaded(results,workspace)
        tx=loaded['transactions']
        if not tx:raise ValueError('No accepted records available for a report')
        months=sorted({str(r['Date'])[:7] for r in tx})
        period=execute(1,lambda:select_reporting_period(question,months))
        month=None if period['scope']=='all months' else period['scope']
        filtered=[r for r in tx if month is None or str(r['Date']).startswith(month)]
        received=_sum(_money(r['Amount']) for r in filtered if _money(r['Amount'])>0)
        paid=_sum(-_money(r['Amount']) for r in filtered if _money(r['Amount'])<0)
        flow=execute(2,lambda:{'count':len(filtered),'received':received,'paid':paid,'net':received-paid})
        if month is None:
            if flow['count'] != verified['accepted'] or received != verified['cash_received'] or paid != verified['cash_paid']:
                raise ValueError('Draft report differs from verified source totals')
        grouped=defaultdict(lambda:Decimal('0.00'))
        for r in filtered:
            amount=_money(r['Amount'])
            if amount<0:grouped[str(r.get('Category') or 'Uncategorized')]+=-amount
        categories=sorted(({'category':category,'cash_paid':amount} for category,amount in grouped.items()),key=lambda x:(-x['cash_paid'],x['category']))
        # Compare only consecutive calendar months, not the previous available
        # month if a month of data is missing in between.
        prior_calendar=(int(month[:4])*12+int(month[5:7])-2) if month else None
        prior_key=(f'{prior_calendar//12:04d}-{prior_calendar%12+1:02d}' if prior_calendar is not None else None)
        prev_month=prior_key if prior_key in months else None
        previous=defaultdict(lambda:Decimal('0.00'))
        if prev_month:
            for r in tx:
                if str(r['Date']).startswith(prev_month) and _money(r['Amount'])<0:
                    previous[str(r.get('Category') or 'Uncategorized')]+=-_money(r['Amount'])
        comparisons=[]
        if prev_month:
            for x in categories:
                prior=previous[x['category']]
                delta=x['cash_paid']-prior
                if prior>0 and delta>0:
                    comparisons.append({'category':x['category'],'current':x['cash_paid'],'previous':prior,'increase':delta})
        comparisons.sort(key=lambda x:-x['increase'])
        execute(3,lambda:{'categories':categories,'previous_month':prev_month,'increases':comparisons})
        # Explainable, conservative screen: a transaction must be >= $75 above and
        # >= 2.5x median of at least three OTHER cash-outflows in the SAME category,
        # within the requested period. These are leads for review, not fraud findings.
        negatives=[r for r in filtered if _money(r['Amount'])<0]
        # Don't mislabel a regular payment repeated in separate months as an anomaly.
        recurring=defaultdict(set)
        for r in tx:
            if _money(r['Amount'])<0:
                recurring[(str(r.get('Description','')).casefold().strip(),_money(r['Amount']))].add(str(r['Date'])[:7])
        unusual=[]
        for r in negatives:
            if len(recurring[(str(r.get('Description','')).casefold().strip(),_money(r['Amount']))])>=2:
                continue
            amount=-_money(r['Amount'])
            peers=[-_money(v['Amount']) for v in negatives if v is not r and v.get('Category')==r.get('Category')]
            if len(peers)<3:continue
            typical=Decimal(str(median(peers)))
            if typical>0 and amount >= typical*Decimal('2.5') and amount-typical>=Decimal('75'):
                unusual.append({'date':str(r['Date']),'description':str(r['Description'])[:110],
                    'category':str(r.get('Category') or 'Uncategorized'),
                    'amount':amount,'peer_median':typical.quantize(Decimal('0.01')),
                    'reason':'Above 2.5× the median of at least 3 same-category peer payments; verify context.'})
        unusual.sort(key=lambda x:-x['amount'])
        execute(4,lambda:unusual[:12])
        flagged=[{'date':str(x.get('Date','')),'description':str(x.get('Description',''))[:110],
                  'reason':str(x.get('Review reason',''))[:220]}
                 for x in loaded.get('review',[]) if month is None or str(x.get('Date','')).startswith(month)]
        execute(5,lambda:flagged[:15])
        notes=[]
        if month and len(months)>1:notes.append(f'Latest selected month {month}; full upload contains {len(months)} months. Monthly totals must not be confused with upload-wide totals.')
        if not prev_month:notes.append('No earlier month is available for category change comparisons in this report.')
        if not unusual:notes.append('No individual transaction met the conservative peer-median outlier rule. This does not rule out unusual activity.')
        notes.append('Transfers, principal payments, refunds and tax classifications may require accounting review. Amounts represent signed cash movements, not audited business profit or personal disposable income.')
        draft={'workspace':workspace,'source':str(source)[:180],'request':str(question)[:220],
               'scope':period['scope'],'period_basis':period['basis'], 'flow':flow,
               'categories':categories,'previous_month':prev_month,
               'increases':comparisons[:8],'unusual':unusual[:12], 'reviews':flagged[:15],
               'notes':notes,'verified':True}
        execute(6,lambda:draft)
        plan[7]['status']='pending_user_action'
        return {'status':'awaiting_user','verified':True,'plan':plan,'draft':draft,
                'proposed_actions':[{'type':'approve_custom_report','workspace':workspace}],
                'outputs':outputs}
    except (ValueError,KeyError,TypeError,ArithmeticError) as error:
        blocked=next((p for p in plan if p['status']=='blocked'),None)
        if blocked is None:
            step=next((p for p in plan if p['status']=='pending'),None)
            if step:step.update(status='blocked',message=str(error))
            for p in plan:
                if p['status']=='pending':p['status']='not_run'
        return {'status':'blocked','verified':False,'plan':plan,'error':str(error),'draft':None,
                'proposed_actions':[],'outputs':outputs}


def format_custom_report_summary(result: dict) -> str:
    if not result['verified']:
        return 'I could not safely prepare a custom report: '+result['error']+'. No files were generated and no financial records were changed.'
    d=result['draft']; flow=d['flow']
    def cash(n):return f'${n:,.2f}'
    lines=[f"**Custom {d['workspace']} report drafted for {d['scope']}**: {flow['count']} accepted transactions, {cash(flow['received'])} received, {cash(flow['paid'])} paid, {cash(flow['net'])} net cash movement."]
    if d['categories']:
        lines.append('Largest outflows: '+', '.join(f"{r['category']} ({cash(r['cash_paid'])})" for r in d['categories'][:3])+'.')
    if d['increases']:
        lines.append('Compared with '+d['previous_month']+', category increases include '+', '.join(f"{x['category']} (+{cash(x['increase'])})" for x in d['increases'][:3])+'.')
    lines.append(f"**Outlier screen:** {len(d['unusual'])} payments met our disclosed peer-median rule. **Existing review flags:** {len(d['reviews'])} for this reporting period.")
    if d['unusual']:
        lines.append('Potentially unusual examples: '+'; '.join(f"{x['description']} ({cash(x['amount'])})" for x in d['unusual'][:3])+'.')
    lines.append('A **new, tailored report draft** is ready. Review the summary and choose **Approve & generate PDF** below. Nothing has been exported or changed yet; this analysis used local tools and no OpenAI credits.')
    return '\n\n'.join(lines)


def export_custom_report_pdf(draft: dict) -> bytes:
    """Only call after explicit user approval. Generate a new, tailored, branded PDF."""
    if not draft or not draft.get('verified'):raise ValueError('Only verified report drafts may be exported')
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    buf=BytesIO()
    navy=colors.HexColor('#17365D');blue=colors.HexColor('#376CA5');pale=colors.HexColor('#EAF3FC')
    doc=SimpleDocTemplate(buf,pagesize=letter,leftMargin=43,rightMargin=43,topMargin=37,bottomMargin=42)
    body=ParagraphStyle('IASCustomBody',fontName='Helvetica',fontSize=8.8,leading=12.4,textColor=navy,spaceAfter=4)
    small=ParagraphStyle('IASCustomSmall',parent=body,fontSize=7.6,leading=10)
    title=ParagraphStyle('IASCustomTitle',parent=body,fontName='Helvetica-Bold',fontSize=18,leading=23,spaceAfter=12)
    section=ParagraphStyle('IASCustomSection',parent=body,fontName='Helvetica-Bold',fontSize=11,leading=15,spaceBefore=7,spaceAfter=5)
    story=[]
    logo=Path(__file__).resolve().parents[1]/'assets'/'IAS_Approved_Floral_Wordmark.png'
    if logo.is_file():story.append(Image(str(logo),width=215,height=45))
    story.extend([Spacer(1,6),Paragraph(f"Custom {escape(draft['workspace'])} Financial Review",title),
                  Paragraph('Scope: '+escape(draft['scope'])+' | Source: '+escape(draft['source']),small),
                  Paragraph('Prepared in response to: '+escape(draft['request']),small)])
    f=draft['flow']
    story.append(Paragraph('Verified cash movements',section))
    rows=[['Accepted records','Cash received','Cash paid','Net cash movement'],
          [str(f['count']),f"${f['received']:,.2f}",f"${f['paid']:,.2f}",f"${f['net']:,.2f}"]]
    t=Table(rows,colWidths=[120,133,132,133]);t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,-1),pale),('TEXTCOLOR',(0,0),(-1,-1),navy),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('FONTSIZE',(0,0),(-1,-1),8),('FONTSIZE',(0,1),(-1,1),10),('BOTTOMPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4)]));story.append(t)
    def table(headers,rows,widths):
        table=Table([headers]+rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),pale),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F9FD')]),
             ('VALIGN',(0,0),(-1,-1),'TOP'),('TEXTCOLOR',(0,0),(-1,-1),navy),('FONTSIZE',(0,0),(-1,-1),8),
             ('BOTTOMPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4)]))
        return table
    story.append(Paragraph('Highest category cash outflows',section))
    story.append(table(['Category','Cash paid'],[[Paragraph(escape(x['category']),small),f"${x['cash_paid']:,.2f}"] for x in draft['categories'][:7]] or [['None','--']],[380,138]))
    if draft['previous_month']:
        story.append(Paragraph('Largest category increases versus '+escape(draft['previous_month']),section))
        story.append(table(['Category','Increase'],[[Paragraph(escape(x['category']),small),f"${x['increase']:,.2f}"] for x in draft['increases'][:5]] or [['No increases with comparable prior amounts','--']],[380,138]))
    story.append(Paragraph('Payments suggested for further review',section))
    if draft['unusual']:
        story.append(table(['Transaction','Amount','Peer median'],[[Paragraph(escape(x['date']+' '+x['description']),small),f"${x['amount']:,.2f}",f"${x['peer_median']:,.2f}"] for x in draft['unusual'][:8]],[310,104,104]))
    else:story.append(Paragraph('No transactions met the conservative outlier threshold.',small))
    story.append(Paragraph('Other review flags',section))
    if draft['reviews']:
        for x in draft['reviews'][:8]:story.append(Paragraph(escape(x['date']+' — '+x['description']+': '+x['reason']),small))
    else:story.append(Paragraph('No existing review flags in the selected period.',small))
    story.append(Paragraph('Method and limitations',section))
    story.append(Paragraph('Outlier rule: non-recurring payments are flagged only if they are at least 2.5 times the median of three or more other same-category payments in the selected period and exceed that median by at least $75. Recurring same-description, same-amount payments across different months are excluded. This heuristic does not establish fraud or accounting errors.',small))
    for note in draft['notes']:story.append(Paragraph(escape(note),small))
    def footer(canvas, doc):
        canvas.saveState();canvas.setFont('Helvetica',7.5);canvas.setFillColor(blue)
        canvas.drawString(43,26,'IAS | Human-supervised financial review | Local pilot')
        canvas.drawRightString(569,26,f'Page {doc.page}');canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()

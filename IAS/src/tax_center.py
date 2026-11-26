"""Tax record organization only: no tax liability, deductibility or filing determinations."""
from __future__ import annotations
import csv, hashlib, io
from xml.sax.saxutils import escape
from collections import Counter
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image

TAGS=('Not reviewed','Income documentation','Possible expense - accountant review','Tax payment record','Sales tax collected','Sales tax remitted','Exclude from tax records','Other - review')
OFFICIAL_LINKS={
 'Texas sales tax':'https://comptroller.texas.gov/taxes/sales/',
 'Texas franchise tax':'https://comptroller.texas.gov/taxes/franchise/',
 'Texas tax filing dates':'https://comptroller.texas.gov/taxes/file-pay/due-dates.php',
 'IRS federal tax calendars':'https://www.irs.gov/publications/p509',
 'IRS estimated tax':'https://www.irs.gov/publications/p505',
}

def record_id(profile,row,index):
    """Stable within an analyzed file: user tagging never alters the underlying transaction."""
    raw='|'.join([profile,str(index)]+[str(row.get(k,'')) for k in ('Date','Description','Amount','Account','Source row')])
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]

def tax_rows(profile,results,stored):
    if not results:return []
    rows=[]
    for index,t in enumerate(results.get('transactions',[])):
        rid=record_id(profile,t,index)
        previous=stored.get(rid,{})
        rows.append({'record_id':rid,'date':str(t.get('Date','')),'description':str(t.get('Description','')),'amount':float(t.get('Amount',0)),'category':str(t.get('Category','')),'tax_tag':previous.get('tag','Not reviewed'),'note':previous.get('note','')})
    return rows

def export_tax_csv(rows):
    buf=io.StringIO(newline='')
    writer=csv.DictWriter(buf,fieldnames=['date','description','amount','category','tax_tag','note'],extrasaction='ignore')
    writer.writeheader()
    for row in rows:writer.writerow(row)
    return buf.getvalue().encode('utf-8-sig')

def export_sales_csv(entries):
    buf=io.StringIO(newline='')
    writer=csv.DictWriter(buf,fieldnames=['period','gross_sales','taxable_sales','tax_collected','tax_remitted','notes'],extrasaction='ignore')
    writer.writeheader();writer.writerows(entries)
    return buf.getvalue().encode('utf-8-sig')

def tax_pdf(profile,rows,entries=()):
    """A tax RECORDS PDF - not a return or a tax-liability statement."""
    buf=io.BytesIO()
    navy=colors.HexColor('#17365D'); pale=colors.HexColor('#E8F3FC')
    doc=SimpleDocTemplate(buf,pagesize=letter,leftMargin=42,rightMargin=42,topMargin=38,bottomMargin=48)
    body=ParagraphStyle('ias-tax-body',fontName='Helvetica',fontSize=8,leading=11,textColor=navy,spaceAfter=7)
    small=ParagraphStyle('ias-tax-small',parent=body,fontSize=7,leading=9)
    header=ParagraphStyle('ias-tax-head',parent=body,fontName='Helvetica-Bold',fontSize=17,leading=22)
    story=[]
    logo=Path(__file__).resolve().parents[1]/'assets'/'IAS_Approved_Floral_Wordmark.png'
    if logo.is_file():story.extend([Image(str(logo),width=250,height=52),Spacer(1,12)])
    story.extend([Paragraph(f'{escape(profile)} Tax Records - Texas Pilot',header),Paragraph('For recordkeeping and professional review only. Not a tax return, tax estimate, verified deduction list, or compliance determination.',body)])
    reviewed=[x for x in rows if x['tax_tag']!='Not reviewed']
    story.append(Paragraph(f'Transactions: {len(rows)} | Manually tagged: {len(reviewed)} | Not reviewed: {len(rows)-len(reviewed)}',body))
    story.append(Paragraph('User-tagged transactions',ParagraphStyle('ias-tax-section',parent=body,fontName='Helvetica-Bold',fontSize=11,leading=15,spaceBefore=9)))
    data=[['Date','Description','Amount','User tax tag']]
    for x in reviewed[:250]:
        data.append([Paragraph(escape(str(x['date'])),small),Paragraph(escape(str(x['description'])[:95]),small),Paragraph(f"{x['amount']:,.2f}",small),Paragraph(escape(x['tax_tag']),small)])
    if len(data)==1:data.append(['','No records tagged yet','',''])
    table=Table(data,colWidths=[63,191,65,208],repeatRows=1,hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),pale),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F6FAFE')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6)]))
    story.append(table)
    if entries and profile=='Business':
        story.append(Spacer(1,10));story.append(Paragraph('User-entered sales-tax records (not verified tax due)',header))
        data=[['Period','Gross sales','Taxable sales','Collected','Remitted']]
        for x in entries:data.append([x['period'],f"${x['gross_sales']:,.2f}",f"${x['taxable_sales']:,.2f}",f"${x['tax_collected']:,.2f}",f"${x['tax_remitted']:,.2f}"])
        t=Table(data,colWidths=[76,114,114,114,109],repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),pale),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F6FAFE')]),('FONTSIZE',(0,0),(-1,-1),8),('PADDING',(0,0),(-1,-1),7)]))
        story.append(t)
    story.append(Spacer(1,13));story.append(Paragraph('Categories and labels are user-entered and are NOT determinations of tax eligibility. Validate against official rules or consult a qualified tax professional.',small))
    def footer(canvas,doc):
        canvas.saveState();canvas.setFillColor(navy);canvas.setFont('Helvetica',8)
        canvas.drawString(42,25,'IAS  |  Texas Tax Records Pilot  |  Local only')
        canvas.drawRightString(568,25,f'Page {doc.page}')
        canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()

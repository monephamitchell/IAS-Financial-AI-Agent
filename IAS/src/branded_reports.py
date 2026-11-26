"""Branded, local-only PDF summary for IAS pilot. No external service involved."""
from io import BytesIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, Image
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from collections import defaultdict
from xml.sax.saxutils import escape

NAVY=colors.HexColor('#17365D')
BLUE=colors.HexColor('#376CA5')
PALE=colors.HexColor('#E9F3FC')

def branded_pdf(results, filename='IAS analysis'):
    buffer=BytesIO()
    def footer(canvas,doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#CFDFED'))
        canvas.line(40,40,570,40)
        canvas.setFont('Helvetica',8);canvas.setFillColor(BLUE)
        canvas.drawString(42,28,'IAS  |  Immaculate Automation Solutions  |  Local pilot')
        canvas.drawRightString(570,28,f'Page {doc.page}')
        canvas.restoreState()
    doc=SimpleDocTemplate(buffer,pagesize=letter,leftMargin=44,rightMargin=44,topMargin=36,bottomMargin=47)
    normal=ParagraphStyle('body',fontName='Helvetica',fontSize=9,leading=12.2,textColor=NAVY,spaceAfter=5)
    title=ParagraphStyle('title',parent=normal,fontName='Helvetica-Bold',fontSize=20,leading=24,spaceAfter=10)
    section=ParagraphStyle('heading',parent=normal,fontName='Helvetica-Bold',fontSize=11.3,spaceBefore=9,spaceAfter=5)
    small=ParagraphStyle('small',parent=normal,fontSize=7.5,leading=10)
    approved_logo=Path(__file__).resolve().parents[1]/'assets'/'IAS_Approved_Floral_Wordmark.png'
    story=([Image(str(approved_logo),width=249,height=52),Spacer(1,6)] if approved_logo.exists() else [])
    story += [Paragraph('IAS  |  IMMACULATE AUTOMATION SOLUTIONS',ParagraphStyle('brand',parent=small,fontName='Helvetica-Bold',textColor=BLUE,spaceAfter=7)),Paragraph(f'{escape(results["profile"])} Financial Overview',title),Paragraph(f'Source: {escape(str(filename))}',normal),Paragraph('Cash movements from accepted transactions; not audited financial statements or tax advice.',small),Spacer(1,7)]
    s=results['summary']
    metrics=[['MONEY IN','MONEY OUT','NET CASH MOVEMENT'],[f'${float(s["inflows"]):,.2f}',f'${float(s["outflows"]):,.2f}',f'${float(s["net"]):,.2f}']]
    t=Table(metrics,colWidths=[172]*3,rowHeights=[26,36]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),('TEXTCOLOR',(0,0),(-1,-1),NAVY),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,0),8),('FONTNAME',(0,1),(-1,1),'Helvetica-Bold'),('FONTSIZE',(0,1),(-1,1),17),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),12),('BOX',(0,0),(-1,-1),.5,colors.HexColor('#CDDFEF'))]))
    story.extend([t,Spacer(1,9),Paragraph('Analysis quality',section)])
    quality=[['Accepted transactions',str(s['valid'])],['Needs review',str(len(results['review']))],['Invalid records',str(s['invalid'])],['Potential duplicates',str(s['duplicates'])]]
    q=Table(quality,colWidths=[260,255]);q.setStyle(TableStyle([('ROWBACKGROUNDS',(0,0),(-1,-1),[colors.white,PALE]),('TEXTCOLOR',(0,0),(-1,-1),NAVY),('PADDING',(0,0),(-1,-1),5)]))
    story.append(q)
    category=defaultdict(float)
    exclude={'Transfers','Auto Loans','Debt Payments','Loan Payments'}
    for r in results['transactions']:
        if float(r['Amount'])<0 and r['Category'] not in exclude:
            category[r['Category']]+=-float(r['Amount'])
    story.append(Paragraph('Spending by category',section))
    if category:
        rows=[[Paragraph('Category',small),Paragraph('Outflows',small)]]
        rows.extend([[Paragraph(escape(k),small),Paragraph(f'${v:,.2f}',small)] for k,v in sorted(category.items(),key=lambda x:-x[1])])
        cat_table=Table(rows,colWidths=[350,165],repeatRows=1,hAlign='LEFT')
        cat_table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),PALE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F7FAFD')]),('LINEBELOW',(0,0),(-1,0),.6,BLUE),('VALIGN',(0,0),(-1,-1),'TOP'),('PADDING',(0,0),(-1,-1),4.3)]))
        story.append(cat_table)
    else:story.append(Paragraph('No accepted spending transactions to summarize.',normal))
    story.append(Paragraph('Review notes',section))
    if results['review']:
        for item in results['review'][:20]:
            story.append(Paragraph(escape(f'{item["Date"]}: {item["Description"]} — {item["Review reason"]}'),small))
        if len(results['review'])>20:story.append(Paragraph(f'{len(results["review"])-20} more items are available in the IAS review page.',small))
    else:story.append(Paragraph('No accepted transactions currently require manual classification review.',normal))
    if results['issues']:
        story.append(Paragraph('Data quality findings',section))
        for x in results['issues'][:10]:story.append(Paragraph(escape(f'Row {x["Source row"]}: {x["Issue"]}'),small))
    story.append(Spacer(1,8))
    story.append(Paragraph('IAS does not make payments or move money. You remain responsible for verifying categories and making financial decisions.',small))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()

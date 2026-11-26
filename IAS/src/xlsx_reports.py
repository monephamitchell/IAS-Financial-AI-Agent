"""Create styled XLSX report downloads with Python's standard library (Office Open XML).

Excel reports preserve formatting, unlike CSV. The first transactions sheet uses the
same compatible column names as IAS templates; no external API or workbook access.
"""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape
from datetime import datetime, date
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from budget_tools import category_spending_summary

MAIN='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
OFFICE='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
CONTENT='http://schemas.openxmlformats.org/package/2006/content-types'
DRAWING='http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
DRAWINGML='http://schemas.openxmlformats.org/drawingml/2006/main'

@dataclass(frozen=True)
class FormulaCell:
    formula: str
    cached: float


def column_name(n):
    out=''
    while n:
        n,r=divmod(n-1,26);out=chr(65+r)+out
    return out

def _cell(v,coordinate,header=False,currency=False):
    style='1' if header else ('2' if currency else '3')
    if isinstance(v,FormulaCell):
        return f'<c r="{coordinate}" s="{style}"><f>{escape(v.formula.lstrip("="))}</f><v>{float(v.cached)}</v></c>'
    if isinstance(v,(int,float)) and not isinstance(v,bool):
        return f'<c r="{coordinate}" s="{style}"><v>{v}</v></c>'
    if v is None:v=''
    text=escape(str(v))
    return f'<c r="{coordinate}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'

def _worksheet(rows,currency_cols=(),column_widths=None,has_logo=False):
    if not rows:rows=[['No data']]
    count=len(rows[0]);column_widths=column_widths or [20]*count
    cols=''.join(f'<col min="{i+1}" max="{i+1}" width="{max(10,min(50,column_widths[i] if i<len(column_widths) else 20))}" customWidth="1"/>' for i in range(count))
    xmlrows=[]
    for i,row in enumerate(rows,1):
        cells=''.join(_cell(v,f'{column_name(j+1)}{i}',header=i==1,currency=(i>1 and j in currency_cols)) for j,v in enumerate(row))
        xmlrows.append(f'<row r="{i}" ht="{25 if i==1 else 19}" customHeight="1">{cells}</row>')
    last=column_name(count)
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{MAIN}" xmlns:r="{OFFICE}"><dimension ref="A1:{last}{len(rows)}"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><sheetFormatPr defaultRowHeight="17"/><cols>{cols}</cols><sheetData>{"".join(xmlrows)}</sheetData><autoFilter ref="A1:{last}{len(rows)}"/>{'<drawing r:id="rId1"/>' if has_logo else ''}</worksheet>').encode()

def _logo_drawing():
    w=300*9525;h=75*9525
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<xdr:wsDr xmlns:xdr="{DRAWING}" xmlns:a="{DRAWINGML}" xmlns:r="{OFFICE}">
<xdr:oneCellAnchor><xdr:from><xdr:col>3</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>1</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>
<xdr:ext cx="{w}" cy="{h}"/><xdr:pic><xdr:nvPicPr><xdr:cNvPr id="1" name="IAS Floral Wordmark"/><xdr:cNvPicPr/></xdr:nvPicPr>
<xdr:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>
<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr>
</xdr:pic><xdr:clientData/></xdr:oneCellAnchor></xdr:wsDr>'''

def workbook_bytes(sheets):
    """sheets: list[(name, rows, currency_column_indices, column_widths)]."""
    output=BytesIO()
    logo_path=Path(__file__).resolve().parents[1]/'assets'/'IAS_Approved_Floral_Wordmark.png'
    logo=logo_path.read_bytes() if logo_path.is_file() else None
    types=[f'<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>','<Default Extension="xml" ContentType="application/xml"/>','<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>','<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    workbook_sheets=[];book_rels=[]
    for i,(name,rows,currency_cols,widths) in enumerate(sheets,1):
        types.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        workbook_sheets.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
        book_rels.append(f'<Relationship Id="rId{i}" Type="{OFFICE}/worksheet" Target="worksheets/sheet{i}.xml"/>')
    book_rels.append(f'<Relationship Id="rId{len(sheets)+1}" Type="{OFFICE}/styles" Target="styles.xml"/>')
    styles=f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="{MAIN}"><numFmts count="1"><numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0.00;[Red](&quot;$&quot;#,##0.00)"/></numFmts><fonts count="2"><font><sz val="11"/><color rgb="FF17365D"/><name val="Aptos"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Aptos"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF17365D"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFill="1" applyFont="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'''
    if logo:
        types.append('<Default Extension="png" ContentType="image/png"/>')
        types.append('<Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>')
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',f'<?xml version="1.0"?><Types xmlns="{CONTENT}">{"".join(types)}</Types>')
        z.writestr('_rels/.rels',f'<?xml version="1.0"?><Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{OFFICE}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml',f'<?xml version="1.0"?><workbook xmlns="{MAIN}" xmlns:r="{OFFICE}"><sheets>{"".join(workbook_sheets)}</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels',f'<?xml version="1.0"?><Relationships xmlns="{PKG}">{"".join(book_rels)}</Relationships>')
        z.writestr('xl/styles.xml',styles)
        for i,(_,rows,currency_cols,widths) in enumerate(sheets,1):
            z.writestr(f'xl/worksheets/sheet{i}.xml',_worksheet(rows,currency_cols,widths,has_logo=bool(logo and i==1)))
        if logo:
            z.writestr('xl/media/IAS_floral_wordmark.png',logo)
            z.writestr('xl/drawings/drawing1.xml',_logo_drawing())
            z.writestr('xl/worksheets/_rels/sheet1.xml.rels',f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{OFFICE}/drawing" Target="../drawings/drawing1.xml"/></Relationships>')
            z.writestr('xl/drawings/_rels/drawing1.xml.rels',f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{OFFICE}/image" Target="../media/IAS_floral_wordmark.png"/></Relationships>')
    return output.getvalue()

def export_analysis_xlsx(results,filename='IAS analysis'):
    s=results['summary'];spend=category_spending_summary(results)
    summary=[['IAS FINANCIAL OVERVIEW','VALUE'],['Workspace',results['profile']],['Source',filename],['Accepted records',s['valid']],['Invalid records',s['invalid']],['Potential duplicates',s['duplicates']],['Needs review',len(results['review'])],['Money in',float(s['inflows'])],['Money out',float(s['outflows'])],['Net cash movement',float(s['net'])],['NOTE','Cash movements, not audited financial statements or accounting profit.']]
    txhead=['Date','Description','Amount','Category','Account','Notes','Review required','Review reason']
    tx=[txhead]+[[r.get('Date',''),r.get('Description',''),float(r.get('Amount',0)),r.get('Category',''),r.get('Account',''),r.get('Notes',''),str(r.get('Review required',False)),r.get('Review reason','')] for r in results['transactions']]
    review=[['Date','Description','Amount','Category','Review reason']]+[[r.get('Date',''),r.get('Description',''),float(r.get('Amount',0)),r.get('Category',''),r.get('Review reason','')] for r in results['review']]
    categories=[['Category','Categorized cash outflow']]+[[k,v] for k,v in spend.items()]
    return workbook_bytes([('Summary',summary,{1},[45,60]),('Transactions',tx,{2},[16,34,18,25,22,30,20,44]),('Spending Categories',categories,{1},[35,25]),('Review Items',review,{2},[16,35,18,25,62])])

def export_budget_xlsx(budget,profile):
    income=float(budget['income']);targets=budget['targets'];allocated=sum(float(x) for x in targets.values())
    rows=[['IAS APPROVED '+profile.upper()+' BUDGET','AMOUNT'],['Monthly income / revenue',income]]+[[k,float(v)] for k,v in targets.items()]+[['Total planned allocations',FormulaCell(f'SUM(B3:B{2+len(targets)})',allocated)],['Unallocated / shortfall',FormulaCell(f'B2-B{3+len(targets)}',income-allocated)],['Notes',budget.get('notes','')]]
    return workbook_bytes([('Monthly Budget',rows,{1},[42,27])])

"""Shared A4 report layout with the approved vector warehouse mark."""
import io
import os
from pathlib import Path
from xml.sax.saxutils import escape


def build(title, headers, rows, notes=(), widths=None):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, LongTable, TableStyle, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    fonts=[Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/arial.ttf',Path('/System/Library/Fonts/Supplemental/Arial.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
    font=next((p for p in fonts if p.is_file()),None)
    if font is None: raise ValueError('Chybí systémové písmo Arial nebo DejaVu Sans.')
    pdfmetrics.registerFont(TTFont('Sklad',str(font)))
    style=getSampleStyleSheet()['Normal']; style.fontName='Sklad'; style.fontSize=9; style.leading=13
    def paragraph(s): return Paragraph(escape(str(s)),style)
    data=[[paragraph(h) for h in headers]]+[[paragraph(v) for v in row] for row in rows]
    table=LongTable(data,repeatRows=1,hAlign='LEFT',colWidths=widths or [505/len(headers)]*len(headers))
    table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf1f7')),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#d5deeb')),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5)]))
    def page(canvas,doc):
        canvas.saveState(); canvas.setFont('Sklad',14); canvas.setStrokeColor(colors.HexColor('#245b86')); canvas.setLineWidth(1.7)
        # Identical warehouse outline to ui.ICONS['warehouse'].
        p=canvas.beginPath(); x,y,scale=45,800,1.3
        def move(a,b): p.moveTo(x+a*scale,y-b*scale)
        def line(a,b): p.lineTo(x+a*scale,y-b*scale)
        move(3,21); line(3,8); line(12,3); line(21,8); line(21,21); line(3,21)
        move(7,21); line(7,10); line(17,10); line(17,21)
        move(7,14); line(17,14); move(7,18); line(17,18); canvas.drawPath(p)
        canvas.drawString(85,780,'SKLAD 1.0'); canvas.setFont('Sklad',9); canvas.drawString(85,766,'Skladové hospodářství · CZK bez DPH')
        canvas.setFont('Sklad',8); canvas.drawString(45,28,'SKLAD · '+title); canvas.drawRightString(550,28,str(doc.page)); canvas.restoreState()
    out=io.BytesIO()
    SimpleDocTemplate(out,pagesize=A4,leftMargin=45,rightMargin=45,topMargin=90,bottomMargin=50,title=title,author='SKLAD').build([paragraph(title),Spacer(1,12)]+[paragraph(n) for n in notes]+[Spacer(1,12),table],onFirstPage=page,onLaterPages=page)
    return out.getvalue()


def document_data(c,did,audit,money,fmt):
    """Identical line breakdown for preview, history and A4 printing."""
    d=c.execute('SELECT d.*,p.name partner_name,u.name author FROM docs d JOIN partners p ON p.id=d.partner JOIN users u ON u.id=d.user WHERE d.id=?',(did,)).fetchone()
    if not d: raise ValueError('Doklad neexistuje.')
    issue=d['kind']=='V'
    title=('Výdejka ' if issue else 'Příjemka ')+d['num']
    headers=['Číslo dílu','Název','Umístění','Počet','MJ','Cena / MJ','Celkem']
    if issue: headers.append('Původ FIFO')
    rows=[]; total=0; sources={}
    for r in c.execute("SELECT l.*,i.code,i.name,i.unit,o.warehouse,o.rack,o.shelf FROM lines l JOIN items i ON i.id=l.item JOIN locations o ON o.id=l.location WHERE doc=? ORDER BY l.id",(did,)):
        location=' / '.join((r['warehouse'],r['rack'],r['shelf']))
        for origin,price,qty in audit[r['id']]:
            total+=price*qty
            unit_price=fmt(price)+' Kč' if price%10 else money(price*1000)
            row=[r['code'],r['name'],location,fmt(qty),r['unit'],unit_price,money(price*qty)]
            if issue:
                if origin[1] not in sources:
                    sources[origin[1]]=c.execute('SELECT num FROM docs WHERE id=?',(origin[1],)).fetchone()[0]
                row.append(sources[origin[1]])
            rows.append(row)
    ref=None
    if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='document_refs'").fetchone():
        ref=c.execute('SELECT reference FROM document_refs WHERE doc=?',(did,)).fetchone()
    detail=((' · Oprava / protokol: ' if issue else ' · Objednávka: ')+ref[0]) if ref else ''
    return title, ['Datum pohybu: '+d['day']+' · Partner: '+d['partner_name']+' · Vystavil: '+d['author']+detail,
                   'Celkem bez DPH: '+money(total)], headers, rows


def document(c,did,money,fmt):
    from fifo import replay
    audit={}
    replay(c,audit=audit,audit_docs={did})
    title,notes,headers,rows=document_data(c,did,audit,money,fmt)
    trace=['Storno: '+r[0] for r in c.execute('SELECT o.num FROM operations o JOIN cancellations s ON s.operation=o.id WHERE s.source_doc=?',(did,))] if c.execute("SELECT 1 FROM sqlite_master WHERE name='cancellations'").fetchone() else []
    if c.execute("SELECT 1 FROM sqlite_master WHERE name='corrections'").fetchone():
        trace += ['Oprava původního '+r[0]+': '+r[1] for r in c.execute('SELECT d.num,s.reason FROM corrections s JOIN docs d ON d.id=s.source_doc WHERE s.new_doc=?',(did,))]
    widths=[56,82,73,43,29,68,71,77] if len(headers)==8 else [64,108,87,52,34,73,81]
    return build(title,headers,rows,notes+trace,widths)


def operation(c,oid,money,fmt):
    from fifo import replay
    op=c.execute('SELECT * FROM operations WHERE id=?',(oid,)).fetchone()
    if not op: raise ValueError('Protokol neexistuje.')
    notes=[op['day']+' · '+(op['warehouse'] or '')+' · '+op['reason']]
    if op['kind']=='I':
        rows=[(r['code']+' '+r['name'],r['rack']+' / '+r['shelf'],fmt(r['previous']),fmt(r['counted']),fmt(r['counted']-r['previous']),fmt(r['price'])) for r in c.execute('SELECT n.*,i.code,i.name,l.rack,l.shelf FROM counts n JOIN items i ON i.id=n.item JOIN locations l ON l.id=n.location WHERE operation=? ORDER BY i.code,l.id',(oid,))]
        headers=['Materiál','Umístění','Evidence','Skutečnost','Rozdíl','Cena přebytku']
    elif op['kind']=='U':
        rows=[(r['code']+' '+r['name'],r['warehouse'],fmt(r['quantity']),money(r['value'])) for r in c.execute('SELECT s.*,i.code,i.name FROM closing_stock s JOIN items i ON i.id=s.item WHERE operation=?',(oid,))]
        headers=['Materiál','Sklad','Množství','Hodnota FIFO']
        notes+=['Uzavřený rok '+str(op['year'])+' · FIFO vrstvy zachovány.']
    else:
        costs=replay(c)[1]
        rows=[(r['num'],r['code']+' '+r['name'],r['warehouse']+' / '+r['rack']+' / '+r['shelf'],fmt(r['qty']),money(costs[r['id']])) for r in c.execute('SELECT d.num,l.*,i.code,i.name,o.warehouse,o.rack,o.shelf FROM operation_docs od JOIN docs d ON d.id=od.doc JOIN lines l ON l.doc=d.id JOIN items i ON i.id=l.item JOIN locations o ON o.id=l.location WHERE od.operation=? ORDER BY d.id,l.id',(oid,))]
        headers=['Doklad','Materiál','Umístění','Množství','Hodnota FIFO']
        notes+=['Původní doklad: '+r[0] for r in c.execute('SELECT d.num FROM cancellations s JOIN docs d ON d.id=s.source_doc WHERE s.operation=?',(oid,))]
    return build(op['num'],headers,rows,notes)

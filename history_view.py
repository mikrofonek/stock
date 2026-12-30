"""Hledání běžných dokladů i protokolů, včetně inventur bez rozdílu."""
from datetime import date
from html import escape
from urllib.parse import urlencode

from stock_view import matches, search_terms


def search(c, args):
    params = {k: args.get(k,'').strip() for k in ('q','number','reference','start','end')}
    fields = [('q','Kód nebo název dílu','search'),('number','Číslo dokladu','search'),
              ('reference','Objednávka, oprava nebo protokol','search'),
              ('start','Od','date'),('end','Do','date')]
    form = '<form action="/docs" class="history-filter">' + ''.join(
        f'<label>{label}<input type="{kind}" name="{key}" value="{escape(params[key])}"></label>'
        for key,label,kind in fields) + '<button>Hledat</button><a href="/docs">Zrušit filtr</a></form>'
    start = date.fromisoformat(params['start'] or '0001-01-01').isoformat()
    end = date.fromisoformat(params['end'] or '9999-12-31').isoformat()
    if start>end:
        return form+'<p role="alert">Datum Od nesmí být později než Do.</p>',[],[],None
    terms = search_terms(params['q'])
    if terms:
        ids = {r['id'] for r in c.execute('SELECT id,code,name FROM items') if matches(r,terms)}
        c.create_function('selected_item',1,ids.__contains__)
    filters = {k:v for k,v in params.items() if v}
    doc_item = ' AND EXISTS (SELECT 1 FROM lines l WHERE l.doc=d.id AND selected_item(l.item))' if terms else ''
    op_item = """ AND (EXISTS (SELECT 1 FROM operation_docs od JOIN lines l ON l.doc=od.doc
                    WHERE od.operation=d.id AND selected_item(l.item))
                    OR EXISTS (SELECT 1 FROM counts x WHERE x.operation=d.id AND selected_item(x.item))
                    OR EXISTS (SELECT 1 FROM closing_stock x WHERE x.operation=d.id AND selected_item(x.item)))""" if terms else ''
    if params['reference']:
        c.create_function('match_reference',1,lambda value:params['reference'].casefold() in value.casefold())
        doc_item+=' AND EXISTS (SELECT 1 FROM document_refs r WHERE r.doc=d.id AND match_reference(r.reference))'
        op_item+=' AND 0'
    def page(source,condition,limit,prefix):
        before=args.get(prefix+'day','9999-12-31')
        last=int(args.get(prefix+'id',str(2**63-1)))
        sql=f"""SELECT d.* FROM {source} d WHERE d.day BETWEEN ? AND ?
                AND (d.day,d.id)<(?,?) AND instr(lower(d.num),lower(?))>0 {condition}
                ORDER BY d.day DESC,d.id DESC LIMIT ?"""
        rows=list(c.execute(sql,(start,end,before,last,params['number'],limit+1)))
        link=''
        if len(rows)>limit:
            rows.pop()
            cursor={k:args[k] for k in ('before_day','before_id','op_day','op_id') if k in args}
            cursor.update({prefix+'day':rows[-1]['day'],prefix+'id':rows[-1]['id']})
            link='/docs?'+urlencode({**filters,**cursor})
        return rows,link
    docs,older=page('docs',' AND d.id NOT IN (SELECT doc FROM operation_docs)'+doc_item,50,'before_')
    ops,previous=page('operations',op_item,100,'op_')
    if not docs and not ops:
        form+='<p role="status">Žádný doklad neodpovídá výběru.</p>'
    return form,docs,ops,(older,previous)


def actions(c,docs,ops):
    # Only offer actions for the displayed documents, including transfer legs.
    ids=[d['id'] for d in docs]
    for op in ops:
        if op['kind']=='T':
            ids.extend(r[0] for r in c.execute('SELECT doc FROM operation_docs WHERE operation=?',(op['id'],)))
    if not ids:
        return ''
    marks=','.join('?' for _ in ids)
    cancel=c.execute(f"""SELECT id,num FROM docs WHERE id IN ({marks})
        AND id NOT IN (SELECT source_doc FROM cancellations) ORDER BY day DESC,id DESC""",ids)
    links=[f'<p><a href="/cancel?id={did}">Stornovat {escape(num)}</a></p>' for did,num in cancel]
    result='<h2>Řízené storno</h2>'+''.join(links) if links else ''
    correct=c.execute(f"""SELECT id,num,kind FROM docs WHERE id IN ({marks})
        AND id IN (SELECT source_doc FROM cancellations)
        AND id NOT IN (SELECT source_doc FROM corrections)
        AND id NOT IN (SELECT doc FROM operation_docs) ORDER BY day DESC,id DESC""",ids)
    links=[]
    for did,num,kind in correct:
        path='receipt' if kind=='P' else 'issue'
        links.append(f'<p><a href="/{path}?corrects={did}">Vytvořit opravu {escape(num)}</a></p>')
    return result+('<h2>Opravné doklady</h2>'+''.join(links) if links else '')

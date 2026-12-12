"""Analytics UI and exports; calculated amounts remain integer/Decimal."""
import io
import json
import re
from datetime import date
from decimal import Decimal
from urllib.parse import urlencode
from flask import request, send_file
import analytics
import reports


def register(web,store):
    @web.get('/chart.js')
    def chart(): return send_file(store.BASE/'static/vendor/chart.umd.min.js',mimetype='application/javascript')

    @web.get('/charts.js')
    def charts(): return send_file(store.BASE/'static/charts.js',mimetype='application/javascript')

    def data(c):
        start=request.args.get('start',f'{date.today().year}-01-01'); end=request.args.get('end',date.today().isoformat())
        date.fromisoformat(start); date.fromisoformat(end)
        if start>end: raise ValueError('Neplatné období.')
        w=request.args.get('warehouse',''); item=int(request.args.get('item','0') or 0); group=request.args.get('group','month'); idle=int(request.args.get('idle','180'))
        if group not in ('day','month','year') or not 1<=idle<=36500: raise ValueError('Neplatné seskupení nebo období ležáků.')
        return analytics.extended(c,start,end,w,item,group,idle,complete=request.path.endswith(('.xlsx','.pdf'))),start,end,w,item,group,idle

    @web.get('/analytics')
    @web.get('/statistics.xlsx')
    @web.get('/statistics.pdf')
    def page():
        view=store.Controller(); _,user=view.session()
        if not user: return view.render()
        if user.get('must_change'): return view.redirect('/password')
        try:
            with store.connect() as c:
                result,start,end,w,item,group,idle=data(c)
                sections=[
                    ('Příjmy a výdeje',['Období','Příjem CZK','Výdej CZK'],[(k,store.money(a),store.money(b)) for k,(a,b) in sorted(result['buckets'].items())]),
                    ('Historická hodnota',['Datum','Hodnota'],[(d,store.money(v)) for d,v in result['values']]),
                    ('ABC 80/95/100',['Materiál','Spotřeba FIFO','Třída'],[(name,store.money(v),category) for i,name,v,category in result['abc']]),
                    ('Nepohyblivé zásoby',['Materiál','Sklad','Množství','Hodnota','Poslední pohyb'],[(name,wh,store.fmt(q)+' '+unit,store.money(v),last) for i,name,wh,q,v,last,unit in result['idle']]),
                    ('Doporučení k nákupu',['Materiál','Sklad','Stav','Minimum','Dokoupit'],[(name,wh,store.fmt(q),store.fmt(minimum),store.fmt(need)+' '+unit) for i,name,wh,q,minimum,need,unit in result['recommendations']]),
                    ('Nákupní ceny',['Datum','Materiál','Cena / MJ','Partner'],[(d,name,store.fmt(price)+' Kč / '+unit,partner) for d,i,name,price,unit,partner in result['prices']]),
                    ('Partneři',['Název','Typ','Množství','Hodnota','Počet řádků'],[(partner,typ,store.fmt(q),store.money(value),count) for (partner,typ),(q,value,count) in result['partners'].items()]),
                ]
                for title,index in [('TOP 10 množství',0),('TOP 10 četnost',2),('TOP 10 hodnota',1)]:
                    ranked=sorted(result['top'].items(),key=lambda x:len(x[1][index]) if index==2 else x[1][index],reverse=True)[:10]
                    sections.append((title,['Materiál','Množství','MJ','Počet dokladů','Hodnota'],[(k[1],store.fmt(v[0]),k[2],len(v[2]),store.money(v[1])) for k,v in ranked]))
                if request.path.endswith('.xlsx'):
                    from openpyxl import Workbook
                    book=Workbook(); book.remove(book.active)
                    for title,headers,rows in sections:
                        ws=book.create_sheet(re.sub(r'[\\/*?:\[\]]','_',title)[:31]); ws.append(headers)
                        for row in rows:
                            ws.append(row)
                            for cell in ws[ws.max_row]:
                                if isinstance(cell.value,str): cell.data_type='s'
                    out=io.BytesIO(); book.save(out); return view.download(out.getvalue(),'statistiky.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                if request.path.endswith('.pdf'):
                    flattened=[(title,' / '.join(headers),' / '.join(map(str,row))) for title,headers,rows in sections for row in rows]
                    return view.download(reports.build('Statistiky '+start+' až '+end,['Sestava','Údaje','Hodnoty'],flattened),'statistiky.pdf','application/pdf')
                body='<h1>Statistiky a analýzy</h1><form>'+store.field('Od','start','date',start)+store.field('Do','end','date',end)+store.field('Sklad (prázdný = všechny)','warehouse',value=w).replace(' required','')+store.select('Materiál','item',[(0,'Všechny')]+list(c.execute("SELECT id,code||' – '||name FROM items ORDER BY name")),item).replace(' required','')+store.select('Seskupit','group',[('day','Den'),('month','Měsíc'),('year','Rok')],group)+store.field('Ležák bez pohybu (dní)','idle','number',str(idle))+'<button>Zobrazit</button></form>'
                query=urlencode(dict(start=start,end=end,warehouse=w,item=item,group=group,idle=idle))
                body+='<p><a href="/statistics.xlsx?'+store.esc(query)+'">Export Excel</a> · <a href="/statistics.pdf?'+store.esc(query)+'">Export PDF</a></p>'
                chartdata={'flows':[(k,[str(Decimal(v)/1000000) for v in values]) for k,values in sorted(result['buckets'].items())], 'values':[(d,str(Decimal(v)/1000000)) for d,v in result['values']]}
                body+='<section><h2>Příjmy a výdeje</h2><canvas id="flow-chart" height="100" aria-label="Graf příjmů a výdejů"></canvas><button type="button" data-chart-export="flow-chart">Uložit graf PNG</button></section><section><h2>Historická hodnota</h2><canvas id="value-chart" height="100" aria-label="Graf hodnoty zásob"></canvas><button type="button" data-chart-export="value-chart">Uložit graf PNG</button></section><div id="chart-data" data-values="'+store.esc(json.dumps(chartdata,ensure_ascii=False))+'"></div><script src="/chart.js" defer></script><script src="/charts.js" defer></script>'
                for title,index in [('TOP 10 množství',0),('TOP 10 četnost',2),('TOP 10 hodnota',1)]:
                    ranked=sorted(result['top'].items(),key=lambda x:len(x[1][index]) if index==2 else x[1][index],reverse=True)[:10]
                    body+='<section><h2>'+title+'</h2><ul>'+''.join('<li><a href="/analytics?'+store.esc(urlencode(dict(start=start,end=end,warehouse=w,item=k[0],group=group,idle=idle)))+'">'+store.esc(k[1])+'</a> · '+store.esc(store.fmt(v[0])+' '+k[2]+' / '+str(len(v[2]))+' dokladů / '+store.money(v[1]))+'</li>' for k,v in ranked)+'</ul></section>'
                for title,headers,rows in sections:
                    if title.startswith('TOP 10'):continue
                    body+='<section><h2>'+title+'</h2>'+store.table(headers,rows)+'</section>'
                body+='<p>Zobrazeno '+str(len(result['rows']))+' z '+str(result['row_count'])+' pohybů; úplná historie je v kompletním Excel exportu. Nákupní ceny: '+str(min(result['price_count'],1000))+' z '+str(result['price_count'])+' záznamů, celý výběr v exportu statistik.</p><h2>Detail pohybů</h2>'+store.table(['Doklad','Datum','Typ','Materiál','Sklad','Množství','Hodnota FIFO'],[(r['num'],r['day'],r['typ'],r['name'],r['warehouse'],store.fmt(r['qty'])+' '+r['unit'],store.money(r['value'])) for r in result['rows']])
                return view.page(body,user)
        except (ValueError,KeyError) as e: return view.page('<h1>Statistiky a analýzy</h1>',user,str(e))

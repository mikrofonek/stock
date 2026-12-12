"""Rozšíření skladu; všechny zápisy probíhají v transakci volajícího."""
import sqlite3, io, os
from decimal import Decimal
from datetime import date, datetime
from pathlib import Path

def migrate(c):
    c.executescript('''CREATE TABLE IF NOT EXISTS transfers(out_line INTEGER PRIMARY KEY REFERENCES lines(id), in_line INTEGER UNIQUE NOT NULL REFERENCES lines(id));
CREATE TABLE IF NOT EXISTS closures(year INTEGER PRIMARY KEY, created TEXT NOT NULL, user INTEGER NOT NULL REFERENCES users(id));
CREATE TABLE IF NOT EXISTS inventories(id INTEGER PRIMARY KEY, day TEXT, item INTEGER REFERENCES items(id), location INTEGER REFERENCES locations(id), counted INTEGER, previous INTEGER, doc INTEGER REFERENCES docs(id), user INTEGER REFERENCES users(id));''')

def check_day(c,day):
    day=date.fromisoformat(day).isoformat()
    if day>date.today().isoformat(): raise ValueError('Datum nesmí být v budoucnosti.')
    if c.execute('SELECT 1 FROM closures WHERE year>=?',(int(day[:4]),)).fetchone(): raise ValueError('Období je uzavřeno.')
    if c.execute("SELECT 1 FROM inventories WHERE day>?",(day,)).fetchone(): raise ValueError("Datum před dokončenou inventurou není povoleno.")
    if c.execute("SELECT 1 FROM sqlite_master WHERE name='operations'").fetchone() and c.execute("SELECT 1 FROM operations WHERE kind='I' AND day>?",(day,)).fetchone(): raise ValueError('Datum před dokončenou inventurou není povoleno.')
    return day

def doc(c,kind,day,user):
    partner='Interní skladová operace'; pk='D' if kind=='P' else 'O'
    c.execute('INSERT OR IGNORE INTO partners(name,kind) VALUES(?,?)',(partner,pk))
    pid=c.execute('SELECT id FROM partners WHERE name=? AND kind=?',(partner,pk)).fetchone()[0]
    return c.execute('INSERT INTO docs(num,kind,day,partner,user) VALUES(?,?,?,?,?)',(next_number(c,kind,day),kind,day,pid,user)).lastrowid

def next_number(c,kind,day):
    prefix=kind+'-'+day[:4]+'-'
    existing=[r[0][len(prefix):] for r in c.execute('SELECT num FROM docs WHERE num LIKE ?',(prefix+'%',))]
    n=max((int(n) for n in existing if n.isdigit()),default=0)+1
    return prefix+f'{n:05}'

def line(c,d,i,l,q,p=0):
    return c.execute('INSERT INTO lines(doc,item,location,qty,price) VALUES(?,?,?,?,?)',(d,i,l,q,p)).lastrowid

def backup(c,folder):
    import backups
    return backups.snapshot(c.execute('PRAGMA database_list').fetchone()[2],folder)

def excel(c,stock):
    from openpyxl import Workbook
    w=Workbook(); w.remove(w.active)
    for name,headers,rows in [('Karty',['code','name','unit'],c.execute('SELECT code,name,unit FROM items')),('Partneři',['name','kind'],c.execute('SELECT name,kind FROM partners')),('Umístění',['warehouse','rack','shelf'],c.execute('SELECT warehouse,rack,shelf FROM locations')),('Zásoby',['item','location','quantity','value'],[(i,l,str(Decimal(q)/1000),str(Decimal(v)/1000000)) for (i,l),(q,v) in stock.items()])]:
        s=w.create_sheet(name); s.append(headers)
        for row in rows:
            s.append(list(row))
            for cell in s[s.max_row]:
                if isinstance(cell.value,str): cell.data_type='s'
    b=io.BytesIO(); w.save(b); return b.getvalue()

def import_excel(c,data):
    from openpyxl import load_workbook
    w=load_workbook(io.BytesIO(data),read_only=True,data_only=False)
    try:
        for name,cols,t in [('Karty',('code','name','unit'),'items'),('Partneři',('name','kind'),'partners'),('Umístění',('warehouse','rack','shelf'),'locations')]:
            if name not in w: continue
            rows=iter(w[name].values); header=next(rows,None)
            if tuple(header or ())!=cols: raise ValueError('Neplatná hlavička: '+name)
            for idx,row in enumerate(rows):
                if idx>=10000: raise ValueError('Příliš mnoho řádků.')
                if all(x is None for x in row): continue
                if len(row)!=len(cols) or any(x is None or str(x).startswith('=') or not str(x).strip() for x in row): raise ValueError('Neplatný řádek: '+name)
                c.execute(f'INSERT INTO {t}({",".join(cols)}) VALUES({",".join("?" for _ in cols)})',tuple(str(x).strip() for x in row))
    finally: w.close()

def pdf(c,did,costs,money,fmt,base):
    import reports
    return reports.document(c,did,costs,money,fmt)

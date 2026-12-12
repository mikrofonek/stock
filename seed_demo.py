"""Vytvoření výhradně nové demonstrační databáze; nikdy nepřepisuje existující data."""
import app, secrets, sqlite3
from datetime import date, timedelta

def seed():
    if app.DB.exists(): raise FileExistsError('Databáze již existuje; žádná data nebyla změněna.')
    app.init()
    today=date.today()
    with app.connect() as c:
        for name,role,pw in [('admin','admin','DemoSklad2027!'),('skladnik','worker','DemoSkladnik2027!')]:
            s=secrets.token_hex(16); c.execute('INSERT INTO users(name,salt,hash,role) VALUES(?,?,?,?)',(name,s,app.password(pw,s),role))
        for w in ['Hlavní sklad','Náhradní díly','Dílna']:
            for r in ['A','B']:
                for p in ['01','02']: c.execute('INSERT INTO locations(warehouse,rack,shelf) VALUES(?,?,?)',(w,r,p))
        for kind,names in [('D',['DEMO – Traktor díly','DEMO – Agro servis','DEMO – Ložiska a hydraulika']),('O',['DEMO – Údržba traktorů','DEMO – Polní provoz','DEMO – Dílna'])]:
            c.executemany('INSERT INTO partners(name,kind) VALUES(?,?)',[(n,kind) for n in names])
        groups=[('Zetor 7211',['Náhradní přední kolo','Náhradní zadní kolo','Pneumatika přední','Pneumatika zadní','Disk kola','Duše kola','Olejový filtr','Palivový filtr','Vzduchový filtr','Vodní čerpadlo','Startér','Alternátor','Spojková lamela','Brzdový válec','Chladič','Řemen ventilátoru','Těsnění hlavy','Hydraulické čerpadlo','Kulový čep','Ložisko náboje']),('Zetor 7745',['Náhradní kolo','Disk kola','Poloosa','Kardanový hřídel','Hydraulická hadice','Olejový filtr','Palivový filtr','Startér','Alternátor','Vodní čerpadlo','Brzdové obložení','Spojková lamela','Čep řízení','Ložisko','Těsnění','Světlomet','Zadní světlo','Spínač','Pojistka','Zrcátko']),('Dílenský materiál',['Šroub M8','Šroub M10','Šroub M12','Matice M8','Matice M10','Podložka M8','Podložka M10','Ložisko 6204','Ložisko 6205','Maznice','Hadicová spona','Rychlospojka','O-kroužek','Těsnicí kroužek','Pojistný kroužek','Závlačka','Kabelové oko','Konektor','Pružina','Ventilek'])]
        items=[(f'{part} – {group}','ks') for group,parts in groups for part in parts]
        items += [(f'{name} {spec}',unit) for name,unit,specs in [('Hydraulický olej','l',['ISO VG 32','ISO VG 46','ISO VG 68']),('Motorový olej','l',['10W-40','15W-40','5W-40']),('Mazací tuk','kg',['EP2','grafitový','univerzální']),('Hydraulická hadice','m',['DN6','DN8','DN10','DN12']),('Elektrický kabel','m',['1,5 mm²','2,5 mm²','4 mm²']),('Ocelový profil','m',['20×20','30×30','40×40']),('Svařovací elektrody','kg',['2,0 mm','2,5 mm','3,2 mm']),('Čisticí prostředek','l',['A','B']),('Převodový olej','l',['80W-90','85W-140']),('Šroub','ks',[f'M{x}×{y}' for x in (6,8,10,12) for y in (20,30,40,50)])] for spec in specs]
        c.executemany('INSERT INTO items(code,name,unit) VALUES(?,?,?)',[(f'MAT-{i:04}',n,u) for i,(n,u) in enumerate(items,1)])
        def doc(kind,day,partner,rows):
            prefix=f'{kind}-{day.year}-'; n=c.execute('SELECT count(*) FROM docs WHERE num LIKE ?',(prefix+'%',)).fetchone()[0]+1
            d=c.execute('INSERT INTO docs(num,kind,day,partner,user) VALUES(?,?,?,?,?)',(prefix+f'{n:05}',kind,day.isoformat(),partner,1 if kind=='P' else 2)).lastrowid
            return [app.ex.line(c,d,i,l,q*1000,p*1000) for i,l,q,p in rows]
        active=list(range(1,len(items)-3)); price=lambda i: (8500 if i==1 else 12500 if i==2 else 35+i*17)
        loc=lambda i: (i-1)%12+1
        for batch in range(0,len(active),5):
            ids=active[batch:batch+5]; doc('P',today-timedelta(days=60-batch//5),1+batch%3,[(i,loc(i),10+i%12,price(i)) for i in ids])
        for batch in range(0,len(active),5):
            ids=active[batch:batch+5]; doc('P',today-timedelta(days=35-batch//5),2,[(i,loc(i),5,price(i)+50) for i in ids])
        for batch in range(0,len(active),5):
            ids=active[batch:batch+5]; doc('V',today-timedelta(days=20-batch//5),4+batch%3,[(i,loc(i),3+i%4,0) for i in ids])
        day=today-timedelta(days=1)
        import ledger
        op=ledger.transfer(c,day.isoformat(),1,[(1,1,5,2000)])
        a,b=c.execute('SELECT t.out_line,t.in_line FROM transfers t JOIN lines l ON l.id=t.out_line JOIN operation_docs d ON d.doc=l.doc WHERE d.operation=?',(op,)).fetchone()
        stock,costs=app.replay(c); assert costs[a]==costs[b]==17000*1000000
        assert all(q>=0 for q,v in stock.values()); assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
        print(f'{len(items)} karet, {c.execute("SELECT count(*) FROM docs").fetchone()[0]} dokladů, hodnota {app.money(sum(v for q,v in stock.values()))}')
if __name__=='__main__': seed()

"""Two-step Excel import; preview cannot mutate the ledger."""
import secrets
from flask import request, session
import workbooks


def register(web,store):
    pending={}

    @web.post('/excel')
    def excel():
        view=store.Controller(); token,user=view.session()
        try:
            if not user or user['role']!='admin' or user.get('must_change'):
                raise ValueError('Přihlaste se jako administrátor.')
            if not secrets.compare_digest(request.form.get('csrf',''),user['csrf']):
                raise ValueError('Neplatný formulář.')
            with store.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                key=request.form.get('preview','')
                if key:
                    data=pending.pop((token,key),None)
                    if data is None: raise ValueError('Náhled již není platný. Nahrajte soubor znovu.')
                    parsed,errors=workbooks.preview(c,data,user['id'])
                    if errors: raise ValueError('; '.join(errors))
                    workbooks.apply(c,parsed,user['id'])
                else:
                    uploaded=request.files.get('file')
                    if uploaded is None: raise ValueError('Vyberte soubor Excel.')
                    data=uploaded.stream.read(5_000_001)
                    parsed,errors=workbooks.preview(c,data,user['id'])
                    body='<h1>Náhled importu Excel</h1>'
                    body+=store.table(['List','Počet řádků'],[(name,len(rows)) for name,rows in parsed.items()])
                    for name,rows in parsed.items():
                        body+='<h2>'+store.esc(name)+'</h2>'+store.table(workbooks.SHEETS[name],[[r[k] for k in workbooks.SHEETS[name]] for n,r in rows[:30]])
                    if errors:
                        body+='<h2>Chybový protokol</h2>'+store.table(['Chyba'],[(e,) for e in errors])+'<p>Žádná data nebyla uložena.</p>'
                    else:
                        key=secrets.token_urlsafe(32)
                        # At most one preview per authenticated session, at most 20 total.
                        for k in list(pending):
                            if k[0]==token: del pending[k]
                        if len(pending)>=20: pending.pop(next(iter(pending)))
                        pending[(token,key)]=data
                        body+=view.form('/excel','<input type="hidden" name="preview" value="'+key+'"><p>Potvrzením se všechny řádky uloží atomicky.</p>',user)
                    return view.page(body,user)
            return view.redirect('/excel?saved=1')
        except Exception as e:
            if isinstance(e,(KeyboardInterrupt,SystemExit)): raise
            return view.render('Import nebyl uložen: '+str(e))

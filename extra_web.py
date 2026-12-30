from flask import request,Response,redirect
import hmac,sqlite3
import catalog,ledger,backups,usb_backup,counting,purchases


def register(web,app):
    @web.post('/catalog')
    @web.post('/save-count')
    @web.post('/orders')
    @web.post('/usb-setup')
    @web.post('/usb-off')
    @web.post('/usb-now')
    @web.post('/integrity')
    def extra():
        view=app.Controller()
        token,u=view.session()
        p=request.path
        f=request.form
        if not u or u.get('must_change') or not hmac.compare_digest(f.get('csrf',''),u['csrf']):
            return Response('Přihlaste se znovu.',403)
        if p not in ('/catalog','/save-count') and u['role']!='admin':
            return Response('Přístup odepřen.',403)
        try:
            if p=='/integrity':
                backups.validate_database(app.DB)
                return view.page('<h1>Kontrola databáze</h1><p>SQLite, vazby a historie FIFO jsou v pořádku.</p><a href="/backup">Zpět na zálohy</a>',u)
            if p.startswith('/usb-'):
                folder=app.DB.parent
                if p=='/usb-off':
                    (folder/'usb.json').unlink(missing_ok=True)
                else:
                    if p=='/usb-setup':usb_backup.setup(folder,f['root'],f['password'])
                    if not (folder/'usb.json').exists():raise ValueError('Nastavte USB disk.')
                    copy=backups.snapshot(app.DB,folder/'backups')
                    backups.verify_snapshot(copy)
                    usb_backup.run(folder,copy)
                (folder/'usb-error.txt').unlink(missing_ok=True)
                return redirect('/backup?saved=1',303)
            with app.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                if p=='/save-count':
                    return {'revision':counting.save(c,f,u['id'])}
                if p=='/catalog':
                    item=int(f['item'])
                    catalog.update(c,u,item,f,request.files)
                    return redirect(f'/item?id={item}&saved=1',303)
                purchases.create(c,u['id'],f,app.number)
                return redirect('/orders?saved=1',303)
        except (ValueError,KeyError,OverflowError,OSError,sqlite3.Error) as err:
            message=str(err) if isinstance(err,ValueError) else 'Zkontrolujte údaje, duplicity a dostupnost disku.'
            if p=='/save-count':return {'error':message},409
            url='/orders' if p=='/orders' else '/items' if p=='/catalog' else '/backup'
            return view.page('<h1>Operaci nelze dokončit</h1><a href="'+url+'">Zpět</a>',u,message)


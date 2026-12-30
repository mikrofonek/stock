"""Flask endpoints for bounded chunk uploads and background recovery."""
import secrets
import re
import threading
from pathlib import Path
from flask import request, jsonify, Response, session
import backups


def register(web, store):
    uploads = {}
    jobs = {}
    job_lock = threading.RLock()

    def manager():
        root = str(store.DB.resolve())
        if root not in uploads:
            uploads[root] = backups.Uploads(store.DB.parent / 'uploads')
        return uploads[root]

    def owner():
        token, user = store.Controller().session()
        with store.connect() as c:
            empty = not c.execute('SELECT 1 FROM users').fetchone()
        if user:
            if user['role'] != 'admin' or user.get('must_change'):
                raise ValueError('Obnovu provádí pouze administrátor.')
            return token, user['csrf']
        if empty:
            return 'setup:' + session.setdefault('csrf', secrets.token_urlsafe(32)), session['csrf']
        raise ValueError('Přihlaste se jako administrátor.')

    def authorized():
        identity, csrf = owner()
        supplied = request.headers.get('X-CSRF-Token', '') or request.form.get('csrf', '')
        if not secrets.compare_digest(supplied, csrf):
            raise ValueError('Neplatné potvrzení formuláře. Obnovte stránku.')
        return identity

    def result_error(e):
        return jsonify(error=str(e)), 400

    @web.post('/backup-api/start')
    def start():
        try:
            identity = authorized()
            size = int(request.get_json()['size'])
            return jsonify(id=manager().start(identity, size), chunk=4 * backups.CHUNK)
        except (ValueError, KeyError, TypeError) as e:
            return result_error(e)

    @web.post('/backup-api/chunk/<uid>')
    def chunk(uid):
        try:
            identity = authorized()
            offset = int(request.headers.get('X-Upload-Offset', '-1'))
            n = manager().append(uid, identity, offset, request.stream, request.content_length or 0)
            return jsonify(offset=n)
        except (ValueError, OSError) as e:
            return result_error(e)

    @web.post('/backup-api/cancel/<uid>')
    def cancel(uid):
        try:
            manager().cancel(uid, authorized())
            return jsonify(cancelled=True)
        except ValueError as e:
            return result_error(e)

    @web.post('/backup-api/restore/<uid>')
    def restore(uid):
        try:
            identity = authorized()
            form = request.get_json()
            if form.get('confirm') != 'yes':
                raise ValueError('Potvrďte nahrazení všech dat.')
            password = form.get('password', '')
            if not 8 <= len(password) <= 1024:
                raise ValueError('Heslo zálohy musí mít 8 až 1024 znaků.')
            upload_manager = manager()
            source, size = upload_manager.finish(uid, identity)
            db = Path(store.DB)
            job_id = secrets.token_urlsafe(32)
            state = {'stage': 'Čekání na dokončení operací', 'done': 0, 'total': size, 'finished': False, 'success': False}
            with job_lock:
                # Job IDs are capabilities and responses contain no database data.
                jobs[job_id] = state
                if len(jobs) > 100:
                    for old in list(jobs):
                        if jobs[old]['finished'] and old != job_id:
                            del jobs[old]
                            if len(jobs) <= 100:
                                break

            def progress(n, total):
                with job_lock:
                    state.update(stage='Dešifrování a kontrola zálohy', done=n, total=total)

            def run():
                try:
                    with backups.DB_LOCK:
                        with source.open('rb') as f:
                            magic = f.read(8)
                            f.seek(0)
                            if magic == backups.MAGIC:
                                backups.restore_stream(db, f, size, password, progress)
                            else:
                                import migration
                                if size > 8_000_000:
                                    raise ValueError('Starší formát zálohy překračuje původní limit.')
                                migration.restore(db, f.read(8_000_001), password)
                        store.SESS.clear()
                        with job_lock:
                            state.update(stage='Obnova dokončena. Přihlaste se původním účtem.', success=True)
                except Exception as e:
                    with job_lock:
                        state.update(stage='Obnova selhala. Původní databáze byla zachována.', error=str(e))
                finally:
                    upload_manager.cancel(uid, identity,completed=True)
                    with job_lock:
                        state['finished'] = True

            threading.Thread(target=run, daemon=True, name='SKLAD-recovery').start()
            return jsonify(job=job_id)
        except (ValueError, TypeError, OSError) as e:
            return result_error(e)

    @web.get('/backup-api/status/<job_id>')
    def status(job_id):
        with job_lock:
            state = jobs.get(job_id)
            if state is None:
                return jsonify(error='Neznámá obnova.'), 404
            return jsonify(state)

    @web.post('/portable-export')
    def export():
        try:
            authorized()
            password = request.form.get('password', '')
            # Derivation validates the password before allocating a snapshot.
            backups.key(password, b'\0' * 16)
            source=request.form.get('source','current')
            if source=='current':
                snapshot=backups.snapshot(store.DB,store.DB.parent/'backups')
            elif re.fullmatch(r'(backups|pred-aktualizaci)/sklad-[0-9-]+[.]db',source):
                snapshot=store.DB.parent/source
                backups.verify_snapshot(snapshot)
            else:
                raise ValueError('Neplatný zdroj zálohy.')
            length=snapshot.stat().st_size+backups.OVERHEAD
            if length>backups.MAX_IMPORT: raise ValueError('Přenosná záloha přesahuje 5 GB.')
            response=Response(backups.encrypted_chunks(snapshot,password),mimetype='application/octet-stream',headers={'Content-Disposition':'attachment; filename="sklad.sklad"','Content-Length':str(length)})
            return response
        except (ValueError, OSError) as e:
            return store.Controller().render(str(e))

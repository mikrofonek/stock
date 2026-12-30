"""Named accounts, forced password rotation, deactivation and audit."""
import hmac
import secrets
from ledger import admin, audit


def create(c, name, password, role, actor, hash_password):
    admin(c,actor)
    if not name.strip() or len(name)>100 or not 8<=len(password)<=1024 or role not in ('admin','worker'):
        raise ValueError('Vyplňte jméno, roli a heslo alespoň 8 znaků.')
    salt=secrets.token_hex(16)
    uid=c.execute('INSERT INTO users(name,salt,hash,role) VALUES(?,?,?,?)',(name.strip(),salt,hash_password(password,salt),role)).lastrowid
    c.execute('INSERT INTO user_state(user,must_change) VALUES(?,1)',(uid,))
    audit(c,actor,'Založení účtu '+name.strip())
    return uid


def update(c, target, role, active, actor, name=None):
    admin(c,actor)
    if role not in ('admin','worker') or active not in (0,1):
        raise ValueError('Neplatná role nebo aktivace účtu.')
    if not c.execute('SELECT 1 FROM users WHERE id=?',(target,)).fetchone():
        raise ValueError('Uživatel neexistuje.')
    if not(active and role=='admin'):
        others=c.execute("SELECT 1 FROM users u LEFT JOIN user_state s ON s.user=u.id WHERE u.id<>? AND u.role='admin' AND COALESCE(s.active,1)=1",(target,)).fetchone()
        if not others: raise ValueError('Musí zůstat alespoň jeden aktivní administrátor.')
    if name is not None:
        name=name.strip()
        if not name or len(name)>100:
            raise ValueError('Jméno musí obsahovat 1 až 100 znaků.')
        if c.execute('SELECT 1 FROM users WHERE name=? AND id<>?',(name,target)).fetchone():
            raise ValueError('Toto přihlašovací jméno již používá jiný účet.')
        previous=c.execute('SELECT name FROM users WHERE id=?',(target,)).fetchone()[0]
        if previous!=name:
            c.execute('UPDATE users SET name=? WHERE id=?',(name,target))
            audit(c,actor,f'Přejmenování účtu {target}: {previous} → {name}')
    c.execute('UPDATE users SET role=? WHERE id=?',(role,target))
    c.execute('INSERT INTO user_state(user,active) VALUES(?,?) ON CONFLICT(user) DO UPDATE SET active=excluded.active',(target,active))
    audit(c,actor,'Změna role/aktivace účtu '+str(target))


def change_password(c, target, new, actor, hash_password, old=None):
    if not 8<=len(new)<=1024: raise ValueError('Heslo musí mít 8 až 1024 znaků.')
    r=c.execute('SELECT * FROM users WHERE id=?',(target,)).fetchone()
    if not r: raise ValueError('Účet neexistuje.')
    resetting=old is None
    if resetting: admin(c,actor)
    elif actor!=target or not hmac.compare_digest(r['hash'],hash_password(old,r['salt'])):
        raise ValueError('Nesprávné současné heslo.')
    salt=secrets.token_hex(16)
    c.execute('UPDATE users SET salt=?,hash=? WHERE id=?',(salt,hash_password(new,salt),target))
    c.execute('INSERT INTO user_state(user,must_change) VALUES(?,?) ON CONFLICT(user) DO UPDATE SET must_change=excluded.must_change',(target,int(resetting)))
    audit(c,actor,'Reset hesla účtu '+str(target) if resetting else 'Vlastní změna hesla')

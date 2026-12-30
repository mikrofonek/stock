"""Opt-in real ~5 GB HTTP restore. Requires >10.1 GB free disk; always temporary.

The source is a valid SQLite database with a sparse, valid freelist, not a mock.
Every encrypted byte traverses HTTP/Waitress and is written/decrypted/verified.
Sparse free pages reduce source disk allocation only, never HTTP transfer size.
"""
import http.cookiejar
import bisect
import json
import os
import re
try:
    import resource
except ImportError:
    resource=None
import secrets
import shutil
import sqlite3
import struct
import sys
import tempfile
import time
import urllib.request
import urllib.error
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app,backups
from support import LocalServer


def expand_sparse_database(path, size):
    with closing(sqlite3.connect(path)) as c:
        page_size=c.execute('PRAGMA page_size').fetchone()[0]
        old_count=c.execute('PRAGMA page_count').fetchone()[0]
    final=(size-backups.OVERHEAD)//page_size
    capacity=page_size//4-8
    reserved=0x40000000//page_size+1
    groups=[]; page=old_count+1
    while page<=final:
        if page==reserved: page+=1; continue
        trunk=page; page+=1; leaves=[]
        while page<=final and len(leaves)<capacity:
            if page!=reserved: leaves.append(page)
            page+=1
        groups.append((trunk,leaves))
    trunks=[t for t,leaves in groups]
    with path.open('r+b') as f:
        header=bytearray(f.read(100))
        struct.pack_into('>I',header,28,final)
        struct.pack_into('>I',header,32,trunks[0])
        struct.pack_into('>I',header,36,final-old_count-int(old_count<reserved<=final))
        f.seek(0); f.write(header)
        for n,(trunk,leaves) in enumerate(groups):
            block=struct.pack('>II',trunks[n+1] if n+1<len(trunks) else 0,len(leaves))
            block+=struct.pack('>'+str(len(leaves))+'I',*leaves)
            f.seek((trunk-1)*page_size); f.write(block)
        f.truncate(final*page_size)
    with closing(sqlite3.connect(path)) as c:
        integrity=c.execute('PRAGMA integrity_check').fetchone()[0]
        assert integrity=='ok',integrity
    return final*page_size+backups.OVERHEAD


def main():
    folder=app.BASE/'docs/qa'; folder.mkdir(parents=True,exist_ok=True)
    result={'status':'FAIL','method':'actual HTTP/Waitress, valid SQLite sparse freelist','limit_bytes':backups.MAX_IMPORT}
    started=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='sklad-5gb-') as tmp:
        root=Path(tmp)
        backups.space(root,2*backups.MAX_IMPORT)
        app.DB=root/'live.db'; app.init()
        source=root/'source.db'; shutil.copyfile(app.DB,source)
        with closing(sqlite3.connect(source)) as c:
            salt=secrets.token_hex(16)
            c.execute('INSERT INTO users(name,salt,hash,role) VALUES(?,?,?,?)',('restored-admin',salt,app.password('LargeBackupTest123',salt),'admin'))
            c.execute("INSERT INTO items(code,name,unit) VALUES('BOUNDARY','Test skuteÄŤnĂ© 5GB obnovy','ks')")
            c.commit()
        prefix_size=source.stat().st_size
        size=expand_sparse_database(source,backups.MAX_IMPORT)
        # APFS may reserve the entire sparse logical length. Preserve just its
        # nonzero regions in a bounded sparse-image reader, then remove the file.
        segments=[]
        with source.open('rb') as f:
            prefix=f.read(prefix_size); segments.append((0,prefix))
            trunk=struct.unpack_from('>I',prefix,32)[0]
            page_size=struct.unpack_from('>H',prefix,16)[0]
            while trunk:
                offset=(trunk-1)*page_size; f.seek(offset); block=f.read(page_size)
                segments.append((offset,block)); trunk=struct.unpack_from('>I',block,0)[0]
        source.unlink()
        class SparseImage:
            offset=0
            def read(self,length):
                length=min(length,size-backups.OVERHEAD-self.offset)
                if length<=0:return b''
                data=bytearray(length); start=self.offset; end=start+length
                for pos,block in segments:
                    if pos>=end:break
                    if pos+len(block)<=start:continue
                    lo=max(start,pos); hi=min(end,pos+len(block)); data[lo-start:hi-start]=block[lo-pos:hi-pos]
                self.offset=end
                return bytes(data)
        result['transferred_bytes']=size
        server=LocalServer(app.web); app.PORT=server.port; server.start()
        base=f'http://127.0.0.1:{app.PORT}'
        client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        try:
            with client.open(base) as r: body=r.read().decode()
            csrf=re.search('name="csrf" value="([^"]+)',body)[1]
            def post(path,data,extra=None):
                headers={'X-CSRF-Token':csrf,**(extra or {})}
                try:
                    with client.open(urllib.request.Request(base+path,data=data,headers=headers),timeout=120) as r: return json.loads(r.read())
                except urllib.error.HTTPError as error:
                    print('HTTP ERROR',path,error.code,error.read().decode(),flush=True); raise
            def json_post(path,data): return post(path,json.dumps(data).encode(),{'Content-Type':'application/json'})
            uid=json_post('/backup-api/start',{'size':size})['id']
            buf=bytearray(); offset=0; last_print=0
            for block in backups.encrypted_chunks(SparseImage(),'LargeBackupTest123',size=size-backups.OVERHEAD):
                buf.extend(block)
                if len(buf)>=4*backups.CHUNK:
                    part=bytes(buf[:4*backups.CHUNK]); del buf[:4*backups.CHUNK]
                    offset=post('/backup-api/chunk/'+uid,part,{'Content-Type':'application/octet-stream','X-Upload-Offset':str(offset)})['offset']
                    if offset-last_print>=500_000_000:
                        print(f'HTTP upload {offset:,} / {size:,}',flush=True); last_print=offset
            if buf:
                offset=post('/backup-api/chunk/'+uid,bytes(buf),{'Content-Type':'application/octet-stream','X-Upload-Offset':str(offset)})['offset']
            assert offset==size
            job=json_post('/backup-api/restore/'+uid,{'password':'LargeBackupTest123','confirm':'yes'})['job']
            deadline=time.monotonic()+300
            while time.monotonic()<deadline:
                with client.open(base+'/backup-api/status/'+job,timeout=120) as r: state=json.loads(r.read())
                if state['finished']:break
                time.sleep(.25)
            else:raise AssertionError('Recovery timed out')
            assert state['success'],state
            with closing(sqlite3.connect(app.DB)) as c:
                assert c.execute("SELECT name FROM items WHERE code='BOUNDARY'").fetchone()[0]=='Test skuteÄŤnĂ© 5GB obnovy'
                assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            assert app.DB.stat().st_size==size-backups.OVERHEAD
            assert not list((root/'uploads').glob('*'))
            peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None
            if sys.platform=='win32':
                import ctypes
                counters=(ctypes.c_size_t*9)()
                size=ctypes.sizeof(counters)
                assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(counters),size)
                peak=counters[1]
            elif sys.platform!='darwin':peak*=1024
            result.update(status='PASS',elapsed_seconds=round(time.perf_counter()-started,3),peak_rss_bytes=peak,restored_database_bytes=app.DB.stat().st_size)
            assert peak<512*1024*1024,result
        finally:
            server.close()
            (folder/'large-backup.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()

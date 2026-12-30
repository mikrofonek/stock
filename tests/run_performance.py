"""Opt-in 1,000 cards / 1,000,000 ledger movements on temporary data."""
import json
try:
    import resource
except ImportError:
    resource=None
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app


def main():
    result={'status':'FAIL','cards':1000,'movements':1_000_000}
    with tempfile.TemporaryDirectory(prefix='sklad-million-') as td:
        app.DB=Path(td)/'db'; app.init()
        with app.connect() as c:
            c.execute("INSERT INTO users VALUES(1,'test','salt','hash','admin')")
            c.execute("INSERT INTO locations VALUES(1,'Sklad','R','P')")
            c.execute("INSERT INTO partners VALUES(1,'Test','D')")
            c.executemany('INSERT INTO items VALUES(?,?,?,?)',[(i,'MAT-'+str(i),'Materiál '+str(i),'ks') for i in range(1,1001)])
            c.commit(); started=time.perf_counter(); c.execute('BEGIN IMMEDIATE')
            for n in range(1,1_000_001):
                # Each of 1,000 cards receives then issues one unit, 500 cycles.
                kind='P' if ((n-1)//1000)%2==0 else 'V'; item=(n-1)%1000+1
                c.execute('INSERT INTO docs VALUES(?,?,?,?,?,?)',(n,'BENCH-'+str(n),kind,'2025-01-01',1,1))
                c.execute('INSERT INTO lines VALUES(?,?,?,?,?,?)',(n,n,item,1,1000,12345 if kind=='P' else 0))
            c.commit(); result['insert_seconds']=round(time.perf_counter()-started,3)
            started=time.perf_counter(); stock,costs=app.replay(c); elapsed=time.perf_counter()-started
            assert all(q==0 and v==0 for q,v in stock.values())
            assert len(costs)==1_000_000
            assert elapsed<15,elapsed
            import secrets
            token=secrets.token_urlsafe(32); app.SESS[token]={'id':1,'role':'admin','csrf':'benchmark','last':time.monotonic()}
            client=app.web.test_client(); client.set_cookie('sid',token,domain='127.0.0.1')
            latencies={}
            for path in ['/','/docs','/analytics?start=2025-01-01&end=2025-12-31']:
                started=time.perf_counter(); response=client.get(path,base_url=f'http://127.0.0.1:{app.PORT}')
                latency=time.perf_counter()-started; assert response.status_code==200
                assert latency<45,(path,latency)
                latencies[path]={'seconds':round(latency,3),'response_bytes':len(response.data)}
            result.update(status='PASS',fifo_seconds=round(elapsed,3),database_bytes=app.DB.stat().st_size,peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None,http_views=latencies)
    (app.BASE/'docs/qa/performance-million.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()

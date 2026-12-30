"""Build native DEMO/CLEAN bundles. Cross-platform builds belong on native CI."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
RELEASE=ROOT/'release'


def run(args,**kw): subprocess.run([str(x) for x in args],check=True,**kw)


def icon():
    from PIL import Image,ImageDraw
    folder=ROOT/'build/icons'; folder.mkdir(parents=True,exist_ok=True)
    image=Image.new('RGBA',(1024,1024),(0,0,0,0)); draw=ImageDraw.Draw(image)
    def line(points):
        draw.line([(round(x*1024/24),round(y*1024/24)) for x,y in points],fill='#245b86',width=round(1.7*1024/24),joint='curve')
    line([(3,21),(3,8),(12,3),(21,8),(21,21),(3,21)])
    line([(7,21),(7,10),(17,10),(17,21)]); line([(7,14),(17,14)]); line([(7,18),(17,18)])
    ico=folder/'SKLAD.ico'; image.save(ico,format='ICO',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
    if sys.platform!='darwin':return ico
    iconset=folder/'SKLAD.iconset'; iconset.mkdir(exist_ok=True)
    for size in (16,32,128,256,512):
        image.resize((size,size),Image.Resampling.LANCZOS).save(iconset/f'icon_{size}x{size}.png')
        image.resize((size*2,size*2),Image.Resampling.LANCZOS).save(iconset/f'icon_{size}x{size}@2x.png')
    target=folder/'SKLAD.icns'; run(['iconutil','-c','icns','-o',target,iconset]); return target

def source_fingerprint():
    digest=hashlib.sha256()
    paths=list(ROOT.glob('*.py'))+[ROOT/'schema.sql']+list((ROOT/'static').rglob('*'))
    paths += [ROOT/'docs'/name for name in ['SKLAD-Uzivatel.pdf','USER_MANUAL.md','ADMIN_MANUAL.md','TECHNICAL.md','DATABASE.md','FIFO_SPECIFICATION.md','DECISION_LOG.md']]
    for path in sorted(p for p in paths if p.is_file()):
        digest.update(str(path.relative_to(ROOT)).encode()); digest.update(b'\0'); digest.update(path.read_bytes()); digest.update(b'\0')
    return digest.hexdigest()

def native(variant):
    import app
    name='SKLAD-'+variant
    stage=ROOT/'build'/'resources'/variant; stage.mkdir(parents=True,exist_ok=True)
    fingerprint=source_fingerprint()
    metadata=stage/'distribution.json'; metadata.write_text(json.dumps({'variant':variant,'version':'0.9.2','rc_accepted':False,'source_sha256':fingerprint}))
    manuals=stage/'docs'; manuals.mkdir(exist_ok=True)
    for filename in ['SKLAD-Uzivatel.pdf','USER_MANUAL.md','ADMIN_MANUAL.md','TECHNICAL.md','DATABASE.md','FIFO_SPECIFICATION.md','DECISION_LOG.md']:
        shutil.copyfile(ROOT/'docs'/filename,manuals/filename)
    args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--name',name,'--distpath',RELEASE,'--workpath',ROOT/'build'/variant,'--specpath',ROOT/'build'/variant,'--icon',icon(),
          '--add-data',f'{ROOT/"static"}:static','--add-data',f'{ROOT/"schema.sql"}:.','--add-data',f'{manuals}:docs','--add-data',f'{metadata}:.']
    if variant=='DEMO':
        import seed_demo
        demo=stage/'demo.db'; demo.unlink(missing_ok=True); old=app.DB
        try: app.DB=demo; seed_demo.seed()
        finally:app.DB=old
        args+=['--add-data',f'{demo}:resources']
    if sys.platform=='darwin':
        args+=['--windowed','--target-arch',platform.machine(),'--osx-bundle-identifier','cz.sklad.'+variant.lower()]
    elif sys.platform=='win32':args+=['--noconsole']
    args+=[ROOT/'app.py']; run(args,cwd=ROOT)
    if sys.platform=='darwin':
        app_bundle=RELEASE/(name+'.app')
        with tempfile.TemporaryDirectory(dir=ROOT/'build',prefix='dmg-') as td:
            content=Path(td); shutil.copytree(app_bundle,content/app_bundle.name,symlinks=True); (content/'Applications').symlink_to('/Applications')
            (content/'ČTĚTE.txt').write_text('SKLAD 0.9.2 – probíhá ověření RC.\nPřetáhněte aplikaci do Applications. Data se ukládají mimo aplikaci a při odstranění aplikace zůstanou zachována.\nDEMO a CLEAN mají oddělené datové adresáře.\n',encoding='utf-8')
            target=RELEASE/f'SKLAD-0.9.2-{variant}-macOS-{platform.machine()}.dmg'; target.unlink(missing_ok=True)
            run(['hdiutil','create','-volname',name,'-srcfolder',content,'-format','UDZO',target])
    elif sys.platform=='win32':
        compiler=shutil.which('ISCC') or Path(os.environ['LOCALAPPDATA'])/'Programs/Inno Setup 6/ISCC.exe'
        run([compiler,f'/DVariant={variant}',ROOT/'installer.iss'],cwd=ROOT)
        if variant=='CLEAN':
            setup=RELEASE/'SKLAD-0.9.2-CLEAN-Windows-Setup.exe'
            with zipfile.ZipFile(RELEASE/'SKLAD-Windows-10-x64.zip','w',zipfile.ZIP_STORED) as z:
                z.write(setup,setup.name)
                z.write(ROOT/'docs/WINDOWS-CLEAN.txt','CTETE.txt')
                z.writestr('SHA256.txt',hashlib.sha256(setup.read_bytes()).hexdigest()+'  '+setup.name+'\r\n')
    if source_fingerprint()!=fingerprint: raise RuntimeError('Zdroj se během sestavení změnil; balíček musí být vytvořen znovu.')


def source(variant):
    import app
    target=RELEASE/f'SKLAD-0.9.2-{variant}-PyCharm.zip'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(ROOT.rglob('*')):
            rel=path.relative_to(ROOT)
            if rel.parts[0] in ('tmp','output','import') or not path.is_file() or any(p in {'.git','.venv','.idea','__pycache__','build','release','dist','data'} for p in rel.parts):continue
            if path.suffix in {'.zip','.dmg','.exe','.pyc'} or rel.parts[:2]==('docs','qa'):continue
            if variant=='CLEAN' and (path.name in {'seed_demo.py','README-DEMO.md','START-HERE-CODEX.md'} or rel.parts[0]=='tests'):continue
            z.write(path,Path('SKLAD-'+variant)/rel)
        if variant=='DEMO':
            import seed_demo
            with tempfile.TemporaryDirectory(dir=ROOT/'build') as td:
                old=app.DB
                try:app.DB=Path(td)/'demo.db'; seed_demo.seed(); z.write(app.DB,'SKLAD-DEMO/data/sklad.db')
                finally:app.DB=old
    return target


def archives():
    for label,folder in [('Dokumentace',ROOT/'docs'),('QA',ROOT/'docs/qa')]:
        with zipfile.ZipFile(RELEASE/f'SKLAD-0.9.2-{label}.zip','w',zipfile.ZIP_DEFLATED) as z:
            for path in folder.rglob('*'):
                if path.is_file() and path.suffix!='.zip' and not(label=='Dokumentace' and 'qa' in path.relative_to(folder).parts): z.write(path,path.relative_to(folder))
    with zipfile.ZipFile(RELEASE/'SKLAD-0.9.2-QA.zip','a',zipfile.ZIP_DEFLATED) as z:
        for path in (ROOT/'tests').rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts: z.write(path,path.relative_to(ROOT))
        for path in (ROOT/'output/pdf').glob('*.pdf'): z.write(path,path.relative_to(ROOT))
    files={}
    for p in RELEASE.iterdir():
        if p.is_file() and p.suffix in ('.zip','.dmg','.exe'):
            with p.open('rb') as f: checksum=hashlib.file_digest(f,'sha256').hexdigest()
            files[p.name]={'bytes':p.stat().st_size,'sha256':checksum}
    (RELEASE/'manifest.json').write_text(json.dumps({'version':'0.9.2','rc_accepted':False,'source_sha256':source_fingerprint(),'artifacts':files},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--native',action='store_true'); parser.add_argument('--variant',choices=['DEMO','CLEAN','both'],default='both' if (ROOT/'seed_demo.py').is_file() else 'CLEAN'); args=parser.parse_args()
    RELEASE.mkdir(exist_ok=True); (ROOT/'build').mkdir(exist_ok=True)
    for variant in (['DEMO','CLEAN'] if args.variant=='both' else [args.variant]):
        source(variant)
        if args.native:native(variant)
    archives()

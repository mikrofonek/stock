"""Exercise the frozen CLEAN application with external browser requests blocked."""
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


def main():
    exe = ROOT / 'release/SKLAD-CLEAN/SKLAD-CLEAN.exe'
    with tempfile.TemporaryDirectory() as td:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}/'
        env = dict(os.environ, SKLAD_DATA_DIR=td, SKLAD_PORT=str(port), SKLAD_NO_BROWSER='1',
                   PATH=str(Path(os.environ['WINDIR'])/'System32'))
        process = subprocess.Popen([str(exe)], cwd=td, env=env)
        try:
            deadline = time.monotonic() + 30
            while True:
                try:
                    with urllib.request.urlopen(base, timeout=3) as response:
                        assert response.status == 200
                    break
                except OSError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        raise
                    time.sleep(.25)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel='msedge')
                context = browser.new_context(service_workers='block')
                errors = []
                def restrict(route):
                    if route.request.url.startswith(base):
                        route.continue_()
                    else:
                        errors.append(route.request.url)
                        route.abort()
                context.route('**/*', restrict)
                page = context.new_page()
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
                page.goto(base)
                password = secrets.token_hex(16)
                for path in ('setup', 'login'):
                    form = page.locator(f'form[action="/{path}"]')
                    form.locator('[name=name]').fill('QA')
                    form.locator('[name=password]').fill(password)
                    form.locator('button').click()
                page.get_by_role('heading', name='Přehled skladu', exact=True).wait_for()
                page.goto(base+'receipt')
                assert 'Nejdřív založte díl' in page.locator('main').inner_text()
                for code in ('DL-001','DL-002'):
                    page.goto(base+'items')
                    card=page.locator('form:has([name=unit])[action="/items"]')
                    card.locator('[name=code]').fill(code)
                    card.locator('[name=name]').fill('Řemen čerpadla')
                    card.locator('button').click()
                    assert code in page.locator('main table').first.inner_text()
                page.goto(base+'receipt')
                assert page.locator('#add-row').count()==1
                row=page.locator('fieldset').last
                row.locator('input[type=search]').fill('remen cer')
                assert page.locator('#part-results [role=option]').count()==2
                page.locator('#part-results [role=option]').filter(has_text='DL-002').click()
                assert row.locator('[name=item0]').input_value()=='2'
                assert row.locator('[data-part-code]').input_value()=='DL-002'
                page.goto(base+'item?id=1')
                page.get_by_text('Upravit kartu',exact=True).click()
                edit=page.locator('details form')
                edit.locator('[name=unit]').fill('bal')
                edit.get_by_role('button',name='Uložit změny').click()
                page.get_by_text('Měrná jednotka: bal',exact=True).wait_for()
                page.locator('#theme').click()
                pages = 'receipt issue transfer inventory stock items analytics users backup manual docs close excel'.split()
                for path in pages:
                    assert page.goto(base + path).status == 200
                    assert page.locator('html').get_attribute('data-theme') == 'dark'
                    assert page.locator('h1').count() == 1
                    if path == 'analytics':
                        with page.expect_download() as downloaded:
                            page.locator('[data-chart-export="flow-chart"]').click()
                        assert downloaded.value.path().read_bytes().startswith(b'\x89PNG')
                assert not errors, errors
                result = dict(status='PASS', edge=browser.version, pages=pages, first_setup=True,
                              external_requests=0, chart_png=True, theme_persisted=True,
                              empty_catalog_help=True, single_receipt_same_name_search=True)
                browser.close()
                output = ROOT / 'docs/qa/native-edge.json'
                output.parent.mkdir(exist_ok=True, parents=True)
                output.write_text(json.dumps(result, indent=2), encoding='utf-8')
                print(result)
        finally:
            process.terminate()
            process.wait(timeout=30)


if __name__ == '__main__':
    main()

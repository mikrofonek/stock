import os
import tempfile
import unittest
from pathlib import Path
import app,seed_demo
from support import LocalServer


class Visual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old=app.DB; cls.old_port=app.PORT
        app.DB=Path(cls.tmp.name)/'demo.db'; seed_demo.seed(); app.SESS.clear(); app.ATTEMPTS.clear()
        cls.server=LocalServer(app.web); app.PORT=cls.server.port; cls.server.start(); cls.url=f'http://127.0.0.1:{app.PORT}'
        cls.folder=app.BASE/'docs/qa/screenshots'; cls.folder.mkdir(parents=True,exist_ok=True)
    @classmethod
    def tearDownClass(cls):
        cls.server.close(); app.DB=cls.old; app.PORT=cls.old_port; cls.tmp.cleanup(); app.SESS.clear()

    def test_three_engines_day_and_night(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            for engine in os.environ.get('SKLAD_GUI_ENGINES','chromium,firefox,webkit').split(','):
                with self.subTest(engine=engine):
                    browser=getattr(p,engine).launch(headless=not(engine=='firefox' and os.environ.get('SKLAD_FIREFOX_HEADED')=='1'),timeout=20000)
                    try:
                        for theme in ('light','dark'):
                            context=browser.new_context(viewport={'width':1366,'height':768},locale='cs-CZ')
                            page=context.new_page(); errors=[]
                            page.on('pageerror',lambda e: errors.append(str(e)))
                            page.goto(self.url)
                            page.evaluate('(theme)=>localStorage.setItem("sklad-theme",theme)',theme); page.reload()
                            page.screenshot(path=str(self.folder/f'{engine}-{theme}-login.png'))
                            page.locator('form[action="/login"] [name=name]').fill('admin')
                            page.locator('form[action="/login"] [name=password]').fill('DemoSklad2027!')
                            page.locator('form[action="/login"] button').click()
                            page.get_by_role('heading',name='Přehled skladu',exact=True).wait_for()
                            for path,label in [('/','dashboard'),('/receipt','receipt'),('/issue','issue'),('/transfer','transfer'),('/inventory','inventory'),('/stock','stock'),('/items','items'),('/item?id=1','item-detail'),('/analytics','analytics'),('/users','users'),('/backup','backup-restore'),('/manual','manual'),('/docs','documents'),('/close','closure'),('/excel','excel')]:
                                response=page.goto(self.url+path); self.assertEqual(response.status,200,path)
                                self.assertEqual(page.locator('h1').count(),1,path)
                                self.assertNotIn('Stránka není dostupná',page.locator('body').inner_text(),path)
                                self.assertEqual(page.locator('html').get_attribute('data-theme'),theme)
                                if path=='/analytics':
                                    with page.expect_download() as downloaded:
                                        page.locator('[data-chart-export="flow-chart"]').click()
                                    target=self.folder/f'{engine}-{theme}-exported-flow.png'
                                    downloaded.value.save_as(str(target))
                                    self.assertTrue(target.read_bytes().startswith(b'\x89PNG'))
                                    self.assertGreater(target.stat().st_size,5000)
                                page.screenshot(path=str(self.folder/f'{engine}-{theme}-{label}.png'))
                            page.goto(self.url+'/receipt')
                            page.get_by_role('button',name='Přidat položku').click()
                            self.assertEqual(page.locator('fieldset').count(),6)
                            self.assertEqual(errors,[])
                            if theme=='light':
                                form=page.locator('form[action="/receipt"]')
                                form.locator('[name=partner]').select_option('1')
                                form.locator('[name=item0]').select_option('1')
                                form.locator('[name=loc0]').select_option('1')
                                form.locator('[name=qty0]').fill('2')
                                form.locator('[name=price0]').fill('100')
                                form.get_by_role('button',name='Uložit',exact=True).click()
                                page.get_by_role('heading',name='Historie dokladů',exact=True).wait_for()
                                self.assertIn('Data byla úspěšně uložena',page.locator('body').inner_text())
                                self.assertEqual(page.locator('[role=alert]').count(),0)
                            context.close()
                    finally:browser.close()

import unittest
from playwright.sync_api import sync_playwright
from support import LocalServer
import app,test_features


class DesktopFlow(unittest.TestCase):
    setUp=test_features.Features.setUp
    tearDown=test_features.Features.tearDown
    post=test_features.Features.post
    token=test_features.Features.token

    def test_operator(self):
        old=app.PORT
        server=LocalServer(app.web)
        server.start()
        app.PORT=server.port
        url=f'http://127.0.0.1:{app.PORT}'
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                p=browser.new_page(locale='cs-CZ')
                p.set_default_timeout(6500)
                errors=[]
                p.on('pageerror',lambda e:errors.append(str(e)))
                p.goto(url)
                p.locator('[name=name]').fill('admin')
                p.locator('[name=password]').fill('TestPassword123')
                p.locator('form[action="/login"] button').click()
                p.locator('.status-tiles').wait_for()
                p.locator('.level-empty').click()
                p.locator('#card-links a').first.click()
                p.get_by_text('Přidat k oblíbeným',exact=False).click()
                p.get_by_text('Kategorie, stroj, dodavatel a fotografie').click()
                profile=p.locator('form[action="/catalog"]').filter(has=p.locator('[name=barcode]'))
                profile.locator('[name=barcode]').fill('859000123')
                profile.locator('[name=category]').fill('Ložiska')
                profile.locator('[name=supplier]').select_option('1')
                profile.locator('button').click()
                p.wait_for_url('**/item?id=1&saved=1')
                p.goto(url+'/items')
                f=p.locator('form[action="/minimum"]')
                f.locator('[name=item]').select_option('1')
                f.locator('[name=warehouse]').select_option('Sklad')
                f.locator('[name=qty]').fill('5')
                f.locator('[name=maximum]').fill('12')
                f.locator('button').click()
                p.wait_for_url('**/items?saved=1')
                p.goto(url+'/orders')
                p.get_by_text('Založit objednávku').click()
                p.get_by_text('Přijmout díl').click()
                self.assertEqual(p.locator('[name=qty0]').input_value(),'12')
                p.locator('[name=price0]').fill('10')
                p.locator('form[action="/receipt"] button[type=submit],form[action="/receipt"] button:not([type])').last.click()
                p.get_by_text('Duplikovat P-',exact=False).click()
                self.assertEqual(p.locator('[name=qty0]').input_value(),'12')
                self.assertEqual(p.locator('[name=part]').count(),0)
                p.goto(url+'/issue')
                p.locator('[data-part-code]').first.fill('859000123')
                p.locator('[data-part-code]').first.press('Enter')
                p.get_by_text('Na místě: 12 ks',exact=False).wait_for()
                p.goto(url+'/inventory')
                p.locator('[name=qty0]').fill('11')
                p.locator('.deficit').wait_for()
                p.get_by_text('Uloženo ·',exact=False).wait_for()
                p.reload()
                self.assertEqual(p.locator('[name=qty0]').input_value(),'11')
                with p.expect_download() as downloaded:
                    p.locator('#count-pdf').click()
                self.assertTrue(downloaded.value.path().read_bytes().startswith(b'%PDF'))
                self.assertFalse(errors,errors)
                browser.close()
        finally:
            server.close()
            app.PORT=old


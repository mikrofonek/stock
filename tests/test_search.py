"""Exercise the actual item picker in both original and newly added rows."""
import os
import tempfile
import unittest
from pathlib import Path

import app
import seed_demo
from support import LocalServer


class ItemSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.old_db, cls.old_port = app.DB, app.PORT
        cls.tmp = tempfile.TemporaryDirectory()
        app.DB = Path(cls.tmp.name) / 'search.db'
        seed_demo.seed()
        app.SESS.clear()
        app.ATTEMPTS.clear()
        cls.server = LocalServer(app.web)
        app.PORT = cls.server.port
        cls.server.start()
        cls.url = f'http://127.0.0.1:{app.PORT}'
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.close()
        app.DB, app.PORT = cls.old_db, cls.old_port
        app.SESS.clear()
        cls.tmp.cleanup()

    def login(self, browser):
        page = browser.new_page(locale='cs-CZ')
        if browser is self.browser:
            self.addCleanup(page.close)
        page.set_default_timeout(5000)
        page.goto(self.url)
        page.locator('[name=name]').fill('admin')
        page.locator('[name=password]').fill('DemoSklad2027!')
        page.locator('form[action="/login"] button').click()
        page.get_by_role('heading', name='Přehled skladu', exact=True).wait_for()
        return page

    def test_partial_name_in_added_row(self):
        for engine in os.environ.get('SKLAD_GUI_ENGINES','chromium,firefox,webkit').split(','):
            with self.subTest(engine=engine):
                browser = getattr(self.pw,engine).launch()
                try:
                    page = self.login(browser)
                    for path in ('receipt','issue','transfer','inventory'):
                        page.goto(self.url+'/'+path)
                        if path=='receipt':
                            self.assertEqual(page.locator('fieldset').count(),1)
                            self.assertEqual(page.locator('#add-row').count(),1)
                        else:
                            page.locator('#add-row').click()
                        row = page.locator('fieldset').last
                        search = row.locator('input[type=search]')
                        search.fill('lozisKo 6204')
                        results = page.locator('[role=listbox]')
                        self.assertTrue(results.is_visible(),path)
                        self.assertIn('MAT-0048',results.inner_text())
                        results.get_by_role('option').first.click()
                        self.assertEqual(row.locator('select[name^=item]').input_value(),'48')
                        search.fill('neexistuje-xyz')
                        self.assertIn('Nenalezen',results.inner_text())
                        self.assertEqual(row.locator('select[name^=item]').input_value(),'')
                        search.fill('0049')
                        search.press('ArrowDown')
                        search.press('Enter')
                        self.assertEqual(row.locator('select[name^=item]').input_value(),'49')
                        self.assertFalse(results.is_visible())
                        self.assertTrue(page.url.endswith('/'+path))
                    page.close()
                finally:
                    browser.close()

    def test_mobile_multiple_matches_escape_and_selected_name(self):
        page=self.login(self.browser)
        page.set_viewport_size(dict(width=390,height=720))
        page.goto(self.url+'/issue')
        search=page.locator('[data-part-code]').first
        search.fill('fIlTr')
        self.assertGreater(page.locator('#part-results [role=option]').count(),1)
        rect=page.locator('#part-results').bounding_box()
        self.assertLessEqual(rect['x']+rect['width'],390)
        search.press('Enter')
        self.assertEqual(page.locator('[name=item0]').input_value(),'')
        search.press('Escape')
        self.assertFalse(page.locator('#part-results').is_visible())
        search.fill('7211 olejovy')
        search.press('Enter')
        self.assertEqual(search.input_value(),'MAT-0007')
        page.locator('[name=item0]').select_option('8')
        self.assertEqual(search.input_value(),'MAT-0008')
        search.fill('')
        self.assertEqual(page.locator('[name=item0]').input_value(),'')

    def test_card_filter_syncs_links_and_table(self):
        page=self.login(self.browser)
        page.goto(self.url+'/items')
        query=page.locator('#card-search')
        for value in ('lozisko 6204','mat-0048','6204 LOŽISKO','mat0048'):
            query.fill(value)
            self.assertEqual(page.locator('main table tbody tr:visible').count(),1)
            self.assertEqual(page.locator('#card-links li:visible a').get_attribute('href'),'/item?id=48')
        query.fill('xxxxxyyyyy')
        self.assertIn('Žádná karta',page.locator('#card-result').inner_text())
        query.fill('')
        self.assertEqual(page.locator('#card-links li:visible').count(),102)

    def test_exact_code_and_clearing_dont_reuse_selection(self):
        page=self.login(self.browser)
        page.goto(self.url+'/receipt')
        search=page.locator('[data-part-code]').first
        search.fill('mat-0048')
        self.assertEqual(page.locator('[name=item0]').input_value(),'48')
        search.fill('mat0049')
        search.press('Enter')
        self.assertEqual(search.input_value(),'MAT-0049')
        search.fill('chyba')
        self.assertFalse(search.evaluate('el => el.validity.valid'))
        self.assertEqual(page.locator('[name=item0]').input_value(),'')
        search.fill('')
        self.assertTrue(search.evaluate('el => el.validity.valid'))

    def test_single_receipt_validation_then_correct_save(self):
        from playwright.sync_api import expect
        page=self.login(self.browser)
        page.goto(self.url+'/receipt')
        page.locator('[name=partner]').select_option('1')
        row=page.locator('fieldset').last
        search=row.locator('[data-part-code]')
        self.assertEqual(search.input_value(),'')
        search.fill('lozisko 6204')
        search.press('Enter')
        expect(row.locator('[name=loc0]')).not_to_have_value('')
        row.locator('[name=loc0]').select_option('')
        save=page.get_by_role('button',name='Uložit',exact=True)
        save.click()
        self.assertIn('umístění',row.locator('[role=alert]').inner_text())
        row.locator('[name=loc0]').select_option('1')
        for field,value,expected in [('qty0','0','množství'),('qty0','1,0001','množství'),
                                    ('qty0','2,5','cenu'),('price0','-1','cenu')]:
            row.locator(f'[name={field}]').fill(value)
            page.locator('#preview').click()
            self.assertIn(expected,row.locator('[role=alert]').inner_text())
        row.locator('[name=price0]').fill('0')
        page.locator('#preview').click()
        page.locator('#document-preview table').wait_for()
        self.assertEqual(page.locator('#document-preview tbody tr').count(),1)
        save.click()
        page.get_by_role('heading',name='Historie dokladů',exact=True).wait_for()
        self.assertEqual(page.locator('main section').first.locator('tbody tr td:first-child').all_text_contents(),['MAT-0048'])

    def test_rejected_issue_restores_all_fields(self):
        page=self.login(self.browser)
        page.goto(self.url+'/issue')
        page.locator('[name=partner]').select_option('4')
        page.locator('#add-row').click()
        row=page.locator('fieldset').last
        row.locator('[data-part-code]').fill('MAT-0007')
        row.locator('[name=loc5]').select_option('7')
        row.locator('[name=qty5]').fill('99999')
        page.get_by_role('button',name='Uložit',exact=True).click()
        self.assertIn('Nedostatek',page.locator('[role=alert]').inner_text())
        self.assertEqual(page.locator('[name=partner]').input_value(),'4')
        self.assertEqual(row.locator('[data-part-code]').input_value(),'MAT-0007')
        self.assertEqual(row.locator('[name=loc5]').input_value(),'7')
        self.assertEqual(row.locator('[name=qty5]').input_value(),'99999')

    def test_same_transfer_location_is_flagged(self):
        page=self.login(self.browser)
        page.goto(self.url+'/transfer')
        page.locator('[name=item0]').select_option('1')
        page.locator('[name=loc0]').select_option('1')
        page.locator('[name=target0]').select_option('1')
        page.locator('[name=qty0]').fill('1')
        page.get_by_role('button',name='Uložit',exact=True).click()
        self.assertIn('cílové',page.locator('.row-error').inner_text())

    def test_stock_search_from_dashboard_and_clear(self):
        page=self.login(self.browser)
        page.locator('input[name=q]').fill('MAT0001')
        page.locator('input[name=q]').press('Enter')
        page.get_by_text('Zobrazit všechny výsledky',exact=False).click()
        form=page.locator('#stock-filter')
        self.assertEqual(form.locator('[name=q]').input_value(),'MAT0001')
        self.assertEqual(page.locator('main table').first.locator('tbody tr').count(),1)
        self.assertEqual(page.locator('main table').nth(1).locator('tbody tr').count(),2)
        form.locator('[name=warehouse]').select_option(index=1)
        form.locator('[name=day]').fill('2026-01-01')
        form.locator('button').click()
        page.get_by_text('Zrušit filtr').click()
        self.assertEqual(form.locator('[name=q]').input_value(),'')
        self.assertEqual(form.locator('[name=warehouse]').input_value(),'')
        self.assertEqual(form.locator('[name=day]').input_value(),'2026-01-01')

    def test_issue_sheet_rows_and_fifo(self):
        page=self.login(self.browser)
        page.goto(self.url+'/issue')
        form=page.locator('form[action="/issue"]')
        form.locator('[name=partner]').select_option('4')
        form.locator('[name=reference]').fill('OP-36')
        for i in range(2):
            form.locator(f'[name=item{i}]').select_option('1')
            form.locator(f'[name=loc{i}]').select_option('1')
            form.locator(f'[name=qty{i}]').fill('2')
        form.locator('[name=qty1]').press('Enter')
        self.assertTrue(form.locator('[data-part-code]').nth(2).evaluate('e=>e===document.activeElement'))
        form.locator('#add-ten').click()
        self.assertEqual(form.locator('fieldset').count(),15)
        form.locator('[name=qty14]').press('Enter')
        self.assertEqual(form.locator('fieldset').count(),16)
        form.locator('.remove-line').first.click()
        self.assertEqual(form.locator('[name=qty0]').input_value(),'2')
        self.assertEqual(form.locator('legend').last.text_content(),'Položka 15')
        self.assertIn('1 / 15',form.locator('#receipt-count').inner_text())
        form.locator('#preview').click()
        page.locator('#document-preview table').wait_for()
        self.assertIn('OP-36',page.locator('#document-preview').inner_text())

    def test_issue_live_quantities(self):
        page=self.login(self.browser)
        page.goto(self.url+'/issue')
        form=page.locator('form[action="/issue"]')
        form.locator('[name=item0]').select_option('1')
        form.locator('[name=loc0]').select_option('1')
        form.locator('[name=day]').fill('2000-01-01')
        form.get_by_text('Na místě: 0',exact=False).wait_for()
        form.locator('[name=qty0]').fill('0,125')
        form.locator('[name=item1]').select_option('1')
        form.locator('[name=loc1]').select_option('1')
        form.locator('[name=qty1]').fill('2')
        page.get_by_text('Chybí 2,125',exact=False).wait_for()
        form.locator('[name=item1]').select_option('')
        self.assertTrue(form.locator('.available').nth(1).is_hidden())

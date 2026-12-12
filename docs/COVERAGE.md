# Matice pokrytí všech 56 požadavků

Stav rozlišuje implementaci od konečné akceptace. PASS níže znamená doložené uvedené lokální ověření, nikoli splnění celého DoD. Jednotlivé platformy, CI a vlastnická akceptace se vedou samostatně v QA-REPORT.md. „DOPLNIT“ označuje nedostatečně pokrytou hranici/scénář; nesmí být vydávána za plnou akceptaci.

| ID | Požadavek | Stav ověření | Důkaz / zbývá |
|---|---|---|---|
| REQ-01 | FIFO všech 13 pravidel | PASS (lokální scénář) | test_fifo, test_fifo04, test_ledger, test_concurrency; FIFO_SPECIFICATION.md |
| REQ-02 | Příjemky bez pevného limitu řádků | PASS (lokální scénář) | test_features.test_large_document_rows_and_import_opening_transfer_inventory; test_gui |
| REQ-03 | Výdejky bez pevného limitu řádků | PASS (lokální scénář) | test_features: 120 řádků P a 120 řádků V, dynamické UI; test_gui |
| REQ-04 | Samostatné číslované vícepoložkové převodky | PASS (lokální scénář) | test_ledger.test_transfer_document_and_cancellation; test_features formuláře T/I/U |
| REQ-05 | Hromadné inventury | PASS (lokální scénář) | test_ledger.test_full_inventory_and_closure_keep_layers; test_features |
| REQ-06 | Inventurní PDF protokoly | PASS (lokální scénář) | test_features formuláře T/I/U + output/pdf/inventura.pdf |
| REQ-07 | Vypořádání inventurních rozdílů | PASS (lokální scénář) | test_ledger a test_features (manko FIFO / přebytek) |
| REQ-08 | Roční uzávěrky | PASS (lokální scénář) | test_ledger, test_features formuláře T/I/U |
| REQ-09 | Závěrečné sestavy | PASS (lokální scénář) | test_features; output/pdf/uzaverka.pdf |
| REQ-10 | Povinná inventura před uzávěrkou | PASS (lokální scénář) | test_ledger.test_inventory_must_include_stock_and_all_warehouses |
| REQ-11 | Storna a opravné doklady | PASS (lokální scénář) | test_ledger; test_features.test_corrected_document_is_linked_and_cannot_precede_storno |
| REQ-12 | Dohledatelnost původních dokladů | PASS (lokální scénář) | test_fifo04 audit; detail /item; export FIFO audit a corrections |
| REQ-13 | Excel import karet | PASS (lokální scénář) | test_features.test_excel_web_requires_confirmation |
| REQ-14 | Excel import počátečních zásob | PASS (lokální scénář) | test_features.test_large_document_rows_and_import_opening_transfer_inventory |
| REQ-15 | Excel import příjemek a výdejek | PASS (lokální scénář) | test_features.test_preview_atomic_documents_and_no_side_effects; import T |
| REQ-16 | Excel náhled a validace | PASS (lokální scénář) | test_features preview, last-row rollback, formula rejection |
| REQ-17 | Kompletní Excel export | PASS (lokální scénář) | test_features export literal strings; nativní XLSX export; workbooks.py |
| REQ-18 | Samostatné A4 PDF doklady | PASS (lokální scénář) | test_reports; nativní PDF; PDF 200 řádků / 11 stran |
| REQ-19 | Logo a jednotné sestavy | PASS (lokální scénář) | PDF náhledy v qa/pdf-preview; zachované SVG v ui.py; test_ui08 |
| REQ-20 | Správa uživatelů | PASS (lokální scénář) | test_features účty; test_quality; GUI users |
| REQ-21 | Aktivace a deaktivace účtů | PASS (lokální scénář) | test_features.test_csrf_dns_rebinding_and_inactive_session; accounts.update |
| REQ-22 | Role a hesla | PASS (lokální scénář) | test_features účty/poslední admin; test_quality security |
| REQ-23 | Vynucená změna hesla | PASS (lokální scénář) | test_features.test_worker_must_change_password_before_any_operation |
| REQ-24 | Auditní přehled | PASS (lokální scénář) | audit všech skladových operací; /audit; test_features účty |
| REQ-25 | Ruční a automatické zálohy | PASS (lokální scénář) | test_recovery.test_scheduler_uses_integrity_and_reports_failure; test_backups |
| REQ-26 | Retence záloh | PASS (lokální scénář) | test_backups.test_local_backup_integrity_retention_and_permissions |
| REQ-27 | Integrita záloh | PASS (lokální scénář) | test_backups integrita/tamper/truncation; SHA-256 manifest |
| REQ-28 | Obnova do čisté instalace | PASS (lokální scénář) | test_recovery.test_background_restore_in_empty_installation; large-backup.json |
| REQ-29 | Šifrované přenosné zálohy | PASS (lokální scénář) | test_backups wrong password/tamper; large-backup.json |
| REQ-30 | Import záloh do 5 GB | PASS (lokální scénář) | qa/large-backup.json: 4 999 999 548 B skutečně přes HTTP; 5 000 000 000 B mez |
| REQ-31 | Migrace kompatibilních starších databází | PASS (lokální scénář) | test_recovery.test_legacy_migration_preserves_data_and_creates_backup |
| REQ-32 | Průvodce prvním spuštěním | PASS (lokální scénář) | test_quality setup; nativní CLEAN instalace z DMG |
| REQ-33 | Prázdná nebo demo databáze | PASS (lokální scénář) | test_demo; native-macos.json: DEMO 102 / CLEAN 0 karet |
| REQ-34 | Grafy příjmů a výdejů | PASS (lokální scénář) | test_gui Chromium/WebKit, lokální Chart.js, test_analytics |
| REQ-35 | TOP 10 materiálů | PASS (lokální scénář) | test_analytics; /analytics; statistics.xlsx a statistics.pdf |
| REQ-36 | Historická hodnota zásob | PASS (lokální scénář) | test_analytics.test_minimum_idle_history_price_and_partner_filters |
| REQ-37 | Detail materiálu a pohybů | PASS (lokální scénář) | detail /item + FIFO audit; analytický drilldown; test_fifo04 |
| REQ-38 | Vývoj nákupních cen | PASS (lokální scénář) | test_analytics ceny; tabulka a export statistik |
| REQ-39 | Nepohyblivé zásoby | PASS (lokální scénář) | test_analytics idle; konfigurovatelný počet dní |
| REQ-40 | ABC analýza | PASS (lokální scénář) | test_analytics.test_abc_80_95_100_and_ranking_metrics; třídy A/B/C i jediná karta |
| REQ-41 | Minimální zásoby | PASS (lokální scénář) | minimums + /items; test_analytics minima |
| REQ-42 | Doporučení k nákupu | PASS (lokální scénář) | test_analytics doporučení minimum minus skutečný stav |
| REQ-43 | Statistiky dodavatelů a odběratelů | PASS (lokální scénář) | test_analytics partneři, vyloučení interních operací |
| REQ-44 | Export grafů a statistik | PASS (lokální scénář) | test_features.test_manual_links_and_statistics_exports; test_gui: skutečný PNG download grafu |
| REQ-45 | Uživatelská příručka | PASS (lokální scénář) | docs/USER_MANUAL.md; test_features manual links |
| REQ-46 | Administrátorská příručka | PASS (lokální scénář) | docs/ADMIN_MANUAL.md; test_features manual links |
| REQ-47 | Technická dokumentace | PASS (lokální scénář) | docs/TECHNICAL.md; test_features manual links |
| REQ-48 | Databázový model | PASS (lokální scénář) | docs/DATABASE.md; schema.sql a schema_updates.py |
| REQ-49 | Dokumentace v aplikaci | PASS (lokální scénář) | test_features.test_manual_links_and_statistics_exports; GUI manual |
| REQ-50 | PyCharm projekt | PASS (lokální scénář) | qa/pycharm-zips.json: skutečná CRC kontrola a startup rozbalených DEMO/CLEAN projektů |
| REQ-51 | Windows instalátor | PASS na Serveru / klientské OS BLOCKED | qa/ci-ee14848.json: skutečná kompilace, instalace, runtime, odinstalace obou EXE na Windows Server 2025; Windows 10/11 zbývají |
| REQ-52 | macOS spuštění | PASS na ARM64 i Intel | qa/native-macos.json: skutečný M1; qa/ci-native-1904dac.json: obě architektury a varianty z DMG bez systémového Pythonu |
| REQ-53 | Modularizace služeb | PASS (lokální scénář) | ledger, accounts, backups, workbooks, reports, analytics, runtime, moduly webu |
| REQ-54 | Migrace schématu | PASS (lokální scénář) | test_recovery; schema_updates verze 3; snapshot před migrací |
| REQ-55 | Produkční webový server | PASS (lokální scénář) | test_quality skutečný Waitress HTTP; test_concurrency; native-macos |
| REQ-56 | Bezpečnostní revize | BLOCKED | test_quality a test_features XSS/CSRF/Host/SQL/role; nezávislý audit NOT RUN |

## Q-01 až Q-26

Q-01/02: inventurní přebytek zadává skladník v soupisu, potvrzuje admin; manko FIFO. Q-03: cutoff testy. Q-04/05/08/09: ledger.close/inventory a uzamčení. Q-06/07/12/13: storno s důvodem, adminem, původní vrstvy, řada S. Q-10/11: aktivace karet s kontrolou nulové zásoby. Q-14/15/16/17: Flask/Waitress, SQLite, lokální Chart.js a migrace. Q-18: skutečný 5GB přenos. Q-19/20: nativní data mimo program a zachování při odinstalování. Q-21: oddělené DEMO/CLEAN. Q-22: Windows Server nativně PASS, klientské Windows 10/11 BLOCKED. Q-24: Intel DMG a skutečný nativní runtime obou variant PASS. Q-23/25: nativní ARM64 bez systémového Pythonu PASS. Q-26: workflow skutečně spuštěn; skutečný stav CI v QA-REPORT.md.

## FIFO-01 až FIFO-13

Rozpis všech 13 pravidel a konkrétních modulů/testů je v FIFO_SPECIFICATION.md. Potvrzený ledger se nepřepisuje. Hodnota polic se nevykazuje. Nové upřesnění dne storna a termínu inventury zaznamenává DECISION_LOG.md.

# Matice pokrytí všech 56 požadavků

28. 12. 2026 – společná tabulka příjmu a výdeje. Regrese 105/105. Test test_issue_sheet_rows_and_fifo kontroluje Enter, přidání deseti řádků, odebrání prvního řádku, přečíslování a náhled s číslem opravy. V samostatném testu Chromium prošly dva výdeje po 50 položkách s kontrolou úbytku každé položky na izolované databázi. [Desktop](qa/issue-36/1440.png) · [Mobilní šířka](qa/issue-36/390.png).

28. 12. 2026 – tabulková příjemka. Regrese 104/104 za 237,134 s. Skladník otestoval v automatizovaném scénáři na šířkách 1440 a 390 px přesun Enterem, přidání a odebrání řádku, mezisoučet a zápis 50 různých dílů najednou. Samostatná kontrola v Chromiu ověřila fixní záhlaví na desktopu, přepočet po odebrání prostředního řádku a náhled. [Desktop](qa/grid-35/1440.png) · [Mobilní šířka](qa/grid-35/390.png).

28. 12. 2026 – příjem dodávky na jeden doklad. Regrese 103/103, poté doplňková sada test_next.py 7/7 včetně nového testu příjmu více položek objednávky, duplikace cen a storna. Testy se překrývají. V test_user_admin.py skladník v Chromiu při šířkách 1440 a 390 px pořídil vždy jeden doklad pro 50 různých dílů, proběhla i kontrola odmítnutí celé dodávky při neplatné ceně posledního řádku. Testy pracovaly s dočasnou databází.

28. 12. 2026 – pracovní verze, 101 ze 101 automatizovaných testů prošlo. REQ-20, REQ-22 a REQ-23 doplňuje tests/test_user_admin.py. [Kontrola sedmi stránek ve dvou velikostech okna](qa/webapp-testing-28/README.md) zaznamenala dvě otevřené potíže na mobilní šířce. Uživatelská akceptace zůstává otevřená.

Aktuální výsledky pro Windows 11 jsou v [protokolu z 24. 12. 2026](QA-2026-12-24.md). Stav rozlišuje implementaci od konečné akceptace. PASS níže znamená doložené uvedené lokální ověření, nikoli splnění celého DoD. Jednotlivé platformy, CI a vlastnická akceptace se vedou samostatně v QA-REPORT.md. „DOPLNIT“ označuje nedostatečně pokrytou hranici/scénář; nesmí být vydávána za plnou akceptaci.

| ID | Požadavek | Stav ověření | Důkaz / zbývá |
|---|---|---|---|
| REQ-01 | FIFO všech 13 pravidel | PASS (lokální scénář) | test_fifo, test_fifo04, test_ledger, test_concurrency; FIFO_SPECIFICATION.md |
| REQ-02 | Jedna položka na webovou příjemku dle pokynu vlastníka 24. 12. 2026 | PASS web | test_features.test_row_validation_reports_position_without_partial_save, test_search.test_single_receipt_validation_then_correct_save, test_gui. Excel odmítá seskupené příjemky (test_excel_receipt_rejects_multiple_rows). Správce může opravit název a před prvním pohybem i MJ (test_edit_card). |
| REQ-03 | Výdejky bez pevného limitu řádků | PASS (lokální scénář) | test_features – 120 řádků výdejky a odmítnutí 120 řádků příjemky, test_fifo_preview_history_and_pdf a test_fifo_preview_preserves_thousandths_and_reprices_after_backdating, test_issue_live_quantities |
| REQ-04 | Samostatné číslované vícepoložkové převodky | PASS (lokální scénář) | test_ledger.test_transfer_document_and_cancellation; test_features formuláře T/I/U |
| REQ-05 | Hromadné inventury | PASS (lokální scénář) | test_ledger.test_full_inventory_and_closure_keep_layers; test_features |
| REQ-06 | Inventurní PDF protokoly | PASS (lokální scénář) | test_features formuláře T/I/U + output/pdf/inventura.pdf |
| REQ-07 | Vypořádání inventurních rozdílů | PASS (lokální scénář) | test_ledger a test_features (manko FIFO / přebytek) |
| REQ-08 | Roční uzávěrky | PASS (lokální scénář) | test_ledger, test_features formuláře T/I/U |
| REQ-09 | Závěrečné sestavy | PASS (lokální scénář) | test_features; output/pdf/uzaverka.pdf |
| REQ-10 | Povinná inventura před uzávěrkou | PASS (lokální scénář) | test_ledger.test_inventory_must_include_stock_and_all_warehouses |
| REQ-11 | Storna a opravné doklady | PASS (lokální scénář) | test_ledger; test_features.test_corrected_document_is_linked_and_cannot_precede_storno |
| REQ-12 | Dohledatelnost původních dokladů | PASS (lokální scénář) | test_fifo04 audit; detail /item; export FIFO audit a corrections, test_history_combined_filters |
| REQ-13 | Excel import karet | PASS (lokální scénář) | test_features.test_excel_web_requires_confirmation |
| REQ-14 | Excel import počátečních zásob | PASS (lokální scénář) | test_features.test_large_document_rows_and_import_opening_transfer_inventory |
| REQ-15 | Excel import příjemek a výdejek | PASS (lokální scénář) | test_features.test_preview_atomic_documents_and_no_side_effects; import T |
| REQ-16 | Excel náhled a validace | PASS (lokální scénář) | test_features preview, last-row rollback, formula rejection |
| REQ-17 | Kompletní Excel export | PASS (lokální scénář) | test_features export literal strings; nativní XLSX export; workbooks.py |
| REQ-18 | Samostatné A4 PDF doklady | PASS (lokální scénář) | test_reports, test_features.test_fifo_preview_history_and_pdf, [ukázka se dvěma vrstvami](../output/pdf/Ukazka-vydejky-FIFO.pdf) |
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
| REQ-31 | Migrace kompatibilních starších databází | PASS (lokální scénář) | test_recovery.test_legacy_migration_preserves_data_and_creates_backup, test_features.test_copy_upgrade_and_historical_export, run_upgrade_windows.py |
| REQ-32 | Průvodce prvním spuštěním | PASS (lokální scénář) | test_quality setup; nativní CLEAN instalace z DMG |
| REQ-33 | Prázdná nebo demo databáze | PASS (lokální scénář) | test_demo; native-macos.json: DEMO 102 / CLEAN 0 karet |
| REQ-34 | Grafy příjmů a výdejů | PASS (lokální scénář) | test_gui Chromium/WebKit, lokální Chart.js, test_analytics |
| REQ-35 | TOP 10 materiálů | PASS (lokální scénář) | test_analytics; /analytics; statistics.xlsx a statistics.pdf |
| REQ-36 | Historická hodnota zásob | PASS (lokální scénář) | test_analytics.test_minimum_idle_history_price_and_partner_filters, test_features.test_stock_filters_totals_and_fifo_scope, test_search.test_stock_search_from_dashboard_and_clear, test_selected_stock_files (PDF a Excel) |
| REQ-37 | Detail materiálu a pohybů | PASS (lokální scénář) | detail /item + FIFO audit; analytický drilldown; test_fifo04 |
| REQ-38 | Vývoj nákupních cen | PASS (lokální scénář) | test_analytics ceny; tabulka a export statistik |
| REQ-39 | Nepohyblivé zásoby | PASS (lokální scénář) | test_analytics idle; konfigurovatelný počet dní |
| REQ-40 | ABC analýza | PASS (lokální scénář) | test_analytics.test_abc_80_95_100_and_ranking_metrics; třídy A/B/C i jediná karta |
| REQ-41 | Minimální zásoby | PASS (lokální scénář) | minimums + /items; test_analytics minima, test_available_low_and_totals (přehled a detail) |
| REQ-42 | Doporučení k nákupu | PASS (lokální scénář) | test_analytics doporučení minimum minus skutečný stav |
| REQ-43 | Statistiky dodavatelů a odběratelů | PASS (lokální scénář) | test_analytics partneři, vyloučení interních operací |
| REQ-44 | Export grafů a statistik | PASS (lokální scénář) | test_features.test_manual_links_and_statistics_exports; test_gui: skutečný PNG download grafu |
| REQ-45 | Uživatelská příručka | PASS (lokální scénář) | docs/USER_MANUAL.md; test_features manual links |
| REQ-46 | Administrátorská příručka | PASS (lokální scénář) | docs/ADMIN_MANUAL.md; test_features manual links |
| REQ-47 | Technická dokumentace | PASS (lokální scénář) | docs/TECHNICAL.md; test_features manual links |
| REQ-48 | Databázový model | PASS (lokální scénář) | docs/DATABASE.md; schema.sql a schema_updates.py |
| REQ-49 | Dokumentace v aplikaci | PASS (lokální scénář) | test_features.test_manual_links_and_statistics_exports, test_worker_must_change_password_before_any_operation, test_gui. PDF pro skladníka, HTML pro správce. |
| REQ-50 | PyCharm projekt | PASS (lokální scénář) | qa/pycharm-zips.json: skutečná CRC kontrola a startup rozbalených DEMO/CLEAN projektů |
| REQ-51 | Windows instalátor | PASS CLEAN na Windows 11 pro automatizované scénáře / Windows 10 NOT RUN | [Windows 11](WINDOWS-TEST.md) – instalace ze ZIP, obnova přístupu po přeinstalaci, Edge bez externích požadavků. Ruční průchod a Windows 10 zbývají. Historické CI obou EXE na Serveru viz qa/ci-ee14848.json. |
| REQ-52 | macOS spuštění | PASS na ARM64 i Intel | qa/native-macos.json: skutečný M1; qa/ci-native-1904dac.json: obě architektury a varianty z DMG bez systémového Pythonu |
| REQ-53 | Modularizace služeb | PASS (lokální scénář) | ledger, accounts, backups, workbooks, reports, analytics, runtime, moduly webu |
| REQ-54 | Migrace schématu | PASS (lokální scénář) | test_recovery; schema_updates verze 3; snapshot před migrací |
| REQ-55 | Produkční webový server | PASS (lokální scénář) | test_quality skutečný Waitress HTTP; test_concurrency; native-macos |
| REQ-56 | Bezpečnostní revize | BLOCKED | test_quality a test_features XSS/CSRF/Host/SQL/role; nezávislý audit NOT RUN |

## Q-01 až Q-26

Q-01/02: inventurní přebytek zadává skladník v soupisu, potvrzuje admin; manko FIFO. Q-03: cutoff testy. Q-04/05/08/09: ledger.close/inventory a uzamčení. Q-06/07/12/13: storno s důvodem, adminem, původní vrstvy, řada S. Q-10/11: aktivace karet s kontrolou nulové zásoby. Q-14/15/16/17: Flask/Waitress, SQLite, lokální Chart.js a migrace. Q-18: skutečný 5GB přenos. Q-19/20: nativní data mimo program a zachování při odinstalování. Q-21: oddělené DEMO/CLEAN. Q-22: Windows Server nativně PASS, klientské Windows 10/11 BLOCKED. Q-24: Intel DMG a skutečný nativní runtime obou variant PASS. Q-23/25: nativní ARM64 bez systémového Pythonu PASS. Q-26: workflow skutečně spuštěn; skutečný stav CI v QA-REPORT.md.

## FIFO-01 až FIFO-13

Rozpis všech 13 pravidel a konkrétních modulů/testů je v FIFO_SPECIFICATION.md. Potvrzený ledger se nepřepisuje. Hodnota polic se nevykazuje. Nové upřesnění dne storna a termínu inventury zaznamenává DECISION_LOG.md.
## 0.9.1-dev – [protokol ověření](QA-0.9.1.md)

| Oblast | Ověření | Výsledek |
|---|---|---|
| Karty, role, objednávky, částečný příjem, inventura | test_next.py, test_next_gui.py | Prošlo |
| Hodinové zálohy, rotace deseti souborů a obnova | test_next.py, simulovaný výměnný disk | Prošlo |
| Čtečka | test_next_gui.py, simulace klávesnice | Prošlo |
| Migrace ze schématu 3 na 4 | Kopie 208 karet a 208 příjemek, shoda množství, ocenění a FIFO | Prošlo |
| Instalace, přenos dat i odmítnutí, offline web | Windows 11, Edge | Prošlo |

Fyzická čtečka, USB a Windows 10 čekají na ověření.

## Navigace a účty · 30. 12. 2026

| Scénář | Důkaz | Výsledek |
|---|---|---|
| Připnutí a odebrání zkratky, střídání rolí v prohlížeči | tests/test_user_admin.py, test_personal_shortcuts | Prošlo |
| Tabulka A, hledání, editace, heslo, zákaz a obnovení | test_browser, test_account_actions, [snímky](qa/menu-39/README.md) | Prošlo |
| Regrese a vizuální kontrola | 106 testů, 48 snímků | Prošlo |
| Windows CLEAN | Sestavení, shoda EXE se ZIP, spuštění aplikace na kopii | Instalace a UAT čekají |
| Stav skladu k datu, sedm sloupců, více umístění, vážená cena k datu a rozsah FIFO | test_stock_filters_totals_and_fifo_scope, [kontrola obou rolí](qa/stock-40/README.md) | Prošlo |
| Windows 0.9.2 CLEAN | [Protokol](../release/0.9.2/PROTOKOL.md), 106 testů, shoda ZIP a EXE, spuštění na kopii | Prošlo, průvodce instalací neověřen |


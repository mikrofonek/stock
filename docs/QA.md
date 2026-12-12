# Reprodukce QA

Používejte čistou kopii zdrojového projektu, Python 3.11+ a požadované knihovny. Pro kompletní testy použijte repozitář nebo DEMO zdrojový projekt; produkční CLEAN ZIP záměrně neobsahuje demo generátor a testovací hesla. Testy používají dočasné databáze a výslovnou DEMO fixture v tests/fixtures, nikoli uživatelskou data/sklad.db.

1. `python -m pip install -r requirements.txt -r requirements-dev.txt`
2. `python -m playwright install chromium firefox webkit`
3. `python check_startup.py`
4. `python -m unittest discover -s tests -v`
5. `python tests/run_large_backup.py` – skutečný přenos těsně pod 5GB mezí (SQLite stránkování), přes 10 GB volného místa.
6. `python tests/run_performance.py` – 1 000 karet, milion pohybů, FIFO a HTTP pohledy.
7. `python build_release.py --native` – PyInstaller; macOS hdiutil / Windows Inno Setup.
8. `python tests/run_native.py` na macOS – oba DMG, čistá instalace, běh bez Pythonu v PATH, export a zachování dat po odstranění aplikace.

Vizuální sada zapisuje skutečné screenshoty do docs/qa/screenshots a nepřevádí selhání browseru na úspěch. SKLAD_GUI_ENGINES dovoluje cílený běh, ale protokol musí výslovně uvést vyloučené enginy. Firefox pokus v nativním okně lze reprodukovat SKLAD_GUI_ENGINES=firefox SKLAD_FIREFOX_HEADED=1.

PDF příklady pro kontrolu tisku jsou v output/pdf, jejich náhledy v docs/qa/pdf-preview. Kontrolovala se A4, diakritika, vektorová značka, zalamování tabulek a opakování hlaviček na 200řádkové příjemce (11 stran). Testované protokoly pocházejí ze syntetických potvrzených operací v dočasné databázi.

Výsledky PASS/FAIL/BLOCKED/NOT RUN se vykazují odděleně. Změna testovacího harnessu (např. volný port nebo přesnější selektor) se zaznamená. Staré neúspěšné protokoly se zachovávají jako historie; nejnovější QA-REPORT.md určuje aktuální stav. Automatizovaný penetrační scénář vlastníka kódu není nezávislý audit.

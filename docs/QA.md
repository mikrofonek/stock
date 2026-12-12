# Reprodukce QA

Používejte čistou kopii zdrojového projektu, Python 3.11+ a požadované knihovny. Pro kompletní testy použijte repozitář nebo DEMO zdrojový projekt; produkční CLEAN ZIP záměrně neobsahuje demo generátor a testovací hesla. Testy používají dočasné databáze a syntetické generátory seed_demo.py / tests/fixture_utils.py, nikoli uživatelskou data/sklad.db.

1. `python -m pip install -r requirements.txt -r requirements-dev.txt`
2. `python -m playwright install chromium firefox webkit`
3. `python check_startup.py`
4. `python -m unittest discover -s tests -v`
5. `python tests/run_large_backup.py` – skutečný přenos těsně pod 5GB mezí (SQLite stránkování), přes 10 GB volného místa.
6. `python tests/run_performance.py` – 1 000 karet, milion pohybů, FIFO a HTTP pohledy.
7. `python build_release.py --native` – PyInstaller; macOS hdiutil / Windows Inno Setup.
8. `python tests/run_native.py` na macOS – oba DMG, čistá instalace, běh bez Pythonu v PATH, export a zachování dat po odstranění aplikace.
9. `python tests/run_native_windows.py` na Windows – skutečné Inno instalátory obou variant, runtime s PATH bez Pythonu, PDF/XLSX, odinstalace a zachování dat. Zaznamenává se skutečná verze Windows; Server nepředstavuje certifikaci Windows 10/11.

Vizuální sada zapisuje skutečné screenshoty do docs/qa/screenshots a nepřevádí selhání browseru na úspěch. SKLAD_GUI_ENGINES dovoluje cílený běh, ale protokol musí výslovně uvést vyloučené enginy. Firefox pokus v nativním okně lze reprodukovat SKLAD_GUI_ENGINES=firefox SKLAD_FIREFOX_HEADED=1.

CI používá Python 3.12 na Ubuntu 24.04, macOS 15 ARM64/Intel a Windows hosted runneru. Artefakty se při pushi nepublikují; ruční publish_artifacts vyžaduje předchozí souhlas s veřejným zveřejněním generovaných syntetických výstupů. Původní databáze a předané binární podklady se do CI nepřenášejí. Odkaz na konkrétní běh a výsledky jsou v QA-REPORT.md.

PDF příklady pro kontrolu tisku jsou v output/pdf, jejich náhledy v docs/qa/pdf-preview. Kontrolovala se A4, diakritika, vektorová značka, zalamování tabulek a opakování hlaviček na 200řádkové příjemce (11 stran). Testované protokoly pocházejí ze syntetických potvrzených operací v dočasné databázi.

Výsledky PASS/FAIL/BLOCKED/NOT RUN se vykazují odděleně. Změna testovacího harnessu (např. volný port nebo přesnější selektor) se zaznamená. Staré neúspěšné protokoly se zachovávají jako historie; nejnovější QA-REPORT.md určuje aktuální stav. Automatizovaný penetrační scénář vlastníka kódu není nezávislý audit.

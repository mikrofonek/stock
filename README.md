# SKLAD 0.9 – dokončování a ověřování RC

Existující projekt byl převzat a skutečně rozšířen; nejde o pouhý návrh. **Do splnění všech kritérií v docs/handoff/ACCEPTANCE.md se sestava dál označuje 0.9-dev, nikoli hotové RC.** Aktuální důkazy a blokace jsou v [QA protokolu](docs/QA-REPORT.md), všech 56 požadavků v [matici pokrytí](docs/COVERAGE.md).

Aplikace má české offline rozhraní se zachovanými dlaždicemi, SVG značkou a ikonami. Flask/Waitress poslouchá pouze na localhost. Doplněny jsou vícepoložkové převodky, celé inventury, uzávěrky, řízená storna a opravy, náhled Excel importu, kompletní export, účty/role, grafy/analytika a streamované šifrované zálohy do 5 GB.

## Spuštění a balíčky

Nativní DEMO a CLEAN aplikace pro Apple Silicon a jejich DMG jsou ve složce release. Nevyžadují samostatný Python. DEMO a CLEAN mají oddělená data. CLEAN při prvním spuštění založí administrátora s vlastním heslem nebo obnoví zálohu. Produkční balíček nemá přednastavený účet ani heslo.

Zdrojový projekt otevřete jako složku v PyCharmu. Python 3.11+, interpreter .venv. Na macOS lze použít start-macos.command, na Windows START-WINDOWS.bat. První příprava zdrojového prostředí vyžaduje internet; běžný provoz aplikace nikoli.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python app.py
```

Výchozí adresa je http://127.0.0.1:8765. Je-li port obsazený jiným programem, neukončujte cizí proces; pro vývoj nastavte jiný SKLAD_PORT. Pro vlastní testovací databázi nastavte SKLAD_DATA_DIR. Existující data nepřepisujte DEMO souborem.

## Ověření a sestavení

```sh
python -m playwright install chromium firefox webkit
python check_startup.py
python -m unittest discover -s tests -v
python tests/run_large_backup.py
python tests/run_performance.py
python build_release.py --native
python tests/run_native.py
```

Velký test používá skutečný přenos přibližně 5 GB a potřebuje přes 10 GB volného místa; pracuje výhradně v dočasné složce. run_native.py na macOS testuje instalaci ze skutečných DMG. Pro Windows je potřeba Inno Setup 6. V GitHub Actions skutečně prošlo 67 testů na Ubuntu 24.04, macOS 15 ARM64/Intel a Windows Serveru, se všemi třemi prohlížeči. Nativní Windows instalátor má také skutečný instalační a odinstalační test. Konkrétní revizi a výsledky jednotlivých nativních běhů uvádí QA-REPORT.md; Windows Server nenahrazuje Windows 10/11.

Aktuální Mac má problém se spuštěním testovacího Firefoxu; selhání je zachované v protokolu. Lokální běh `SKLAD_GUI_ENGINES=chromium,webkit python -m unittest discover -s tests -v` je výslovně jen ověření těchto dvou enginů. Úspěšný Firefox je doložen samostatně v CI, lokální omezení zůstává zaznamenané.

Příručky jsou v docs i v Nápovědě aplikace: USER_MANUAL.md, ADMIN_MANUAL.md, TECHNICAL.md, DATABASE.md. Schválené zadání a design zůstávají v docs/handoff. Historické TEST-RESULTS soubory dokládají dřívější sestavy a nejsou potvrzením aktuálního RC.

Vývojové balíčky nemají certifikát vydavatele ani notarizaci Apple. Nativní instalační testy ověřují vlastní aplikaci a zachování dat; neověřují stažení s příznakem karantény ani důvěryhodnost vydavatele v Gatekeeperu/SmartScreenu. Vlastnický průchod je připraven v docs/ACCEPTANCE-PROTOCOL.md a čeká na skutečné provedení.

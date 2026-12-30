# SKLAD 0.9-dev CLEAN pro Windows x64

## Aktualizace příjemek a výdejek FIFO

Výchozí běh 69/69 PASS. Po úpravě prošlo 71/71 testů za 41,412 s včetně kontroly náhledů bez uložení, rozdělení ceny na vrstvy, zpětného přepočtu a tří desetinných míst. Ve Windows 11 prošla [instalace a přeinstalace](qa/windows11-fifo.json) i [offline test Edge](qa/windows11-fifo-edge.json). Na Windows 10 zatím NOT RUN.

V samostatném průchodu zabalenou aplikací se výdej 10 ks FIL-02 rozpadl na 5 ks po 100 Kč a 5 ks po 120 Kč. Náhled, historie i PDF ukázaly 1 100 Kč. Nový archiv SKLAD-Windows-10-x64-FIFO.zip obsahuje tentýž ověřený instalátor a navíc aktualizovanou příručku a vzorovou výdejku. Součty obou PDF i instalátoru byly po zabalení porovnány s originály.

SHA-256 ZIP `d4eb30e6df5081c8b1c057a66d1cf0ee67b2a130e024b5d901baa1e5f70e75cd`

SHA-256 EXE `ee4765f29081d1d8f8ca87eafd35ffcaed152acb79a3aed960b3e89c153925c6`

## Původní sestava před změnou dokladů

Lokální ověření 23. 12. 2026 proběhlo na Windows 11, sestavení 26300. Základem je commit 6f50726 s místními změnami včetně opravy přepínače režimů a spouštění z plochy. Testovací balíček není schválené RC.

| Kontrola | Výsledek |
|---|---|
| Regrese včetně obou motivů, obsazeného portu a opakovaného spuštění | PASS, 69 testů za 39,396 s |
| Sestavení | PASS, Python 3.13.17, PyInstaller 6.22.3 a Inno Setup 6.7.3 |
| Rozbalení ZIP a ověření SHA-256 instalátoru | PASS |
| Tichá instalace do dočasného adresáře, spuštění s PATH omezenou na System32 | PASS, prázdný sklad, vytvoření administrátora, příjemka, PDF a XLSX |
| Odinstalace a opětovná instalace | PASS, stejné přihlášení, karta a PDF příjemky |
| Microsoft Edge 159.0.4402.55 nad zabalenou aplikací | PASS, první spuštění, přihlášení, 13 stránek, motiv a export PNG. Test blokoval požadavky stránky mimo místní server. Žádné takové požadavky nezaznamenal. |
| Automatické otevření zástupcem | PASS pro volbu URL a signál druhého spuštění s testovací náhradou os.startfile. Ruční průchod interaktivním instalátorem až do výchozího prohlížeče NOT RUN. |
| Windows 10 a uživatelská akceptace | NOT RUN |

Testy používaly dočasné databáze. [Výsledky instalace](qa/windows11-clean-2026-12-23.json) a [výsledky Edge](qa/windows11-edge-2026-12-23.json) vznikly ze skriptů tests/run_native_windows.py --variant CLEAN a tests/run_windows_browser.py.

ZIP obsahuje jediný instalátor, český postup a součet EXE. Balíček nemá podpis vydavatele. Pro zkoušku použijte syntetická data. Nezávislý bezpečnostní audit a vyhodnocení dřívějších nálezů u závislostí zůstávají otevřené.

| Soubor | SHA-256 |
|---|---|
| SKLAD-Windows-10-x64.zip | `2f0a16a3b084419905a45818c32fad2a379bb85ee81e24c485d19a2302948299` |
| SKLAD-0.9-dev-CLEAN-Windows-Setup.exe | `57356b5bf61d7b8c447c24fceb5e5974d2069d1c93c162c09c849d52cdce67ff` |

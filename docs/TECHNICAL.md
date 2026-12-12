# SKLAD 0.9 – technická dokumentace

## Schválená architektura

Python 3.11+, Flask 3.1, Waitress 3, SQLite, lokální HTML/CSS/JavaScript a Chart.js 4.5.1. Server poslouchá výhradně na 127.0.0.1. Výchozí port je 8765; pro izolované testy lze použít SKLAD_PORT. Internet není při provozu potřeba. Vzhled vychází z předaných static/style.css, ui.py a schváleného obrázku; dlaždice, SVG značka a ikony zůstaly zachované.

| Modul | Odpovědnost |
|---|---|
| app.py | Flask aplikace, formuláře, autentizace, konfigurace cest, spuštění Waitress |
| ledger.py | Atomické převodky, inventury, uzávěrky, storna, audit |
| fifo.py | Chronologický přepočet vrstev za sklad a fyzických množství po umístění |
| accounts.py | Role, aktivace, hesla, ochrana posledního administrátora |
| backups.py | SQLite snapshoty, SHA-256, retence, AES-GCM stream, staging, rollback, žurnál |
| backup_web.py | Části nahrávání, autentizace operace, průběh obnovy na pozadí |
| migration.py | Kompatibilní čtení malého historického formátu 0.7 |
| schema_updates.py | Automatická aditivní migrace na PRAGMA user_version=3 |
| workbooks.py / excel_web.py | Šablony, bezpečná validace ZIP/XLSX, náhled, atomický import a export |
| analytics.py / analytics_web.py | Filtry, statistiky, historické hodnoty, lokální grafy a exporty |
| reports.py | Jednotný A4 tisk s vektorovou značkou a českým vloženým fontem |
| runtime.py | Výhradní vlastnictví datové složky procesem a protokol spuštění |
| build_release.py | Samostatné DEMO/CLEAN zdroje, nativní balíčky a souhrnné archivy |

## Čísla a doklady

Množství a jednotková cena jsou celá čísla v tisícinách, hodnota je součin v miliontinách Kč. Pro převody a zobrazení se používá Decimal. JavaScript převádí již vypočtené hodnoty na čísla pouze při kreslení grafů. Číslování P/V/T/I/S/U je samostatné pro každý rok, od 00001. Původní potvrzené doklady zůstávají neměnné. Oprava navazuje na storno a nový P/V doklad; vazbu a důvod uchovává tabulka corrections.

Skladové zápisy běží pod BEGIN IMMEDIATE. Serverový RLock zajišťuje souběh požadavků a výhradní obnovu, mezitím SQLite vynucuje referenční integritu. Procesní zámek .instance.lock brání dvěma spuštěním stejné databáze. Databáze je v režimu DELETE; při obnově se normalizuje i importované WAL schéma, aby se nepoužily cizí sidecary. Převody používají neměnné interní P/V řádky s párováním transfers a vlastní samostatný protokol T. Interní řádky se nepočítají jako běžná spotřeba.

FIFO pořadí tvoří původní den, ID původního dokladu a ID řádku. Převod ukládá jednotlivé původní vrstvy. Storno výdeje vrací původní vrstvy, storno příjmu/převodu vyžaduje jejich dostupnost. Uzávěrka ukládá množství, hodnoty i zůstatky vrstev; historie se nezahazuje. Úplná pravidla a důkazy viz FIFO_SPECIFICATION.md a COVERAGE.md.

## Migrace a ochrana dat

Před změnou existujícího schématu se pořídí online SQLite kopie. Migrace přidávají tabulky/indice, zachovávají základní ledger a stará čísla. Historické párové převody se doplní o protokol T. Staré dílčí inventury se automaticky nepovažují za kompletní inventuru skladu. Obnova akceptuje pouze známé kompatibilní tabulky; cizí tabulky, odlišné definice, triggery, views a novější schéma se odmítnou. Poté se kontroluje integrita, FK, aktivní administrátor a FIFO.

Verze 1: služby operací, inventurní/uzávěrkové snímky a stav účtů/karet. Verze 2: vazby opravných dokladů. Verze 3: index inventurních pohybů. Pořadí je idempotentní; starší podporované databáze se převádějí aditivně na aktuální verzi. Vývoj a testování probíhá na kopiích; předaný data/sklad.db nebyl změněn.

## Přenosná záloha

Nový .sklad má hlavičku: 8 B `SKLAD09` s nulovým zakončením, 16 B náhodná sůl scrypt, 12 B náhodný GCM nonce, 8 B big-endian délka. Následuje ciphertext AES-256-GCM a 16 B autentizační tag. Celá hlavička je AAD. Klíč vzniká scrypt N=32768, r=8, p=1; heslo se nikam neukládá. Náhodná sůl i nonce se obnovují při každém exportu.

Přes HTTP se přenášejí části nejvýše 4 MiB s pořadím a vazbou na relaci; diskové a kryptografické zpracování používá bloky 1 MiB. Maximum celého importovaného souboru je 5 000 000 000 B. Waitress proto nikdy nebufferuje 5GB požadavek; jednotlivý HTTP požadavek je omezen na 8 MB. Části se ukládají do soukromého dočasného souboru, kontroluje se volné místo. Neúspěšné / neautentizované staging soubory nemohou nahradit provozní databázi.

Před instalací je ověřena autentizace tagu, databáze, migrace a FIFO. Následuje předobnovovací snapshot a souborový žurnál. Původní soubor zůstává pro návrat do potvrzení nové databáze. Při výjimce se vrací, při pádu se žurnál zpracuje při příštím spuštění. Úspěch zneplatní všechny relace. Hodinové kopie mají kontrolní manifest a retenci 30 dní.

## Bezpečnost

Pevný Host a loopback bind chrání proti DNS rebindingu. Mutace kontrolují Origin a Sec-Fetch-Site, formuláře mají CSRF včetně setup/login. Relace mají náhodné tokeny, HttpOnly a SameSite=Strict; expirují po hodině. Hesla používají PBKDF2-HMAC-SHA256/600000 a náhodnou sůl. SQL používá parametry, text HTML/PDF je escapovaný, XLSX export vynucuje textové typy proti vzorcům. Import kontroluje velikost ZIP po rozbalení, hlavičky, vzorce a reference.

CSP povoluje pouze lokální skripty, lokální spojení a vložené styly stávajícího designu. Na POSIX mají kopie DB/staging režim 0600 a nové datové složky 0700. Windows používá datovou složku profilu a její zděděná ACL; POSIX bity nejsou na Windows považované za ověření ACL. Výsledek vlastní bezpečnostní revize je v QA-REPORT.md; nenahrazuje nezávislý penetrační audit požadovaný DoD.

## Výkon a hranice zobrazení

Na 1 000 kartách / milionu pohybů se měří FIFO, dashboard, historie a analytika, viz qa/performance-million.json. Historie se stránkuje, analytika agreguje všechny pohyby průběžně a v UI ukazuje prvních 200 detailů a 1000 cen; výběr cen je úplný v exportu statistik. Excel historie a auditu používá write-only zápis a při limitu formátu XLSX pokračuje na dalším listu. Počet řádků dokladu neomezuje pevné číslo formuláře, pouze bezpečný limit velikosti HTTP požadavku.

## Sestavení a CI

Vývoj: `python -m pip install -r requirements.txt -r requirements-dev.txt`, potom `python app.py`. Launcher pro macOS/Windows vytvoří venv pro zdrojový projekt. Uživatelský nativní balíček Python nevyžaduje. `python build_release.py --native` vytváří varianty pro aktuální OS/architekturu. macOS používá PyInstaller a hdiutil, Windows PyInstaller a Inno Setup 6. CLEAN neobsahuje demo databázi; DEMO má oddělené úložiště.

`.github/workflows/qa.yml` ověřuje Windows/macOS ARM/macOS Intel/Linux, tři browsery (testovací Playwright 1.66) a nativní balíčky. Windows balíčky mají i instalační, runtime a odinstalační test na skutečném Windows runneru; protokol vždy uvádí jeho skutečnou verzi OS. Stav skutečného spuštění je vždy uveden v QA-REPORT.md. Samotné YAML není důkaz. Windows hosted runner je Windows Server a nenahrazuje provozní test klientských Windows 10/11. Zdroj: https://docs.github.com/en/actions/reference/runners/github-hosted-runners .

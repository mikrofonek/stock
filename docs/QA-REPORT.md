# QA protokol SKLAD 0.9 – 12. 12. 2026

**Výsledek vydání: BLOCKED – Definition of Done zatím není splněna. Sestava není hotové RC.** Implementace a ověření jednotlivých scénářů nejsou totéž co konečná akceptace všech požadavků. Matice všech 56 bodů je v COVERAGE.md a výslovně označuje i neúplné pokrytí.

## Prostředí a ochrana dat

Skutečný host: MacBookAir10,1, Apple M1, ARM64, 16 GiB RAM, macOS 27.2.1 (26B131), Python 3.14.8. Testy používají dočasné databáze nebo syntetické legacy fixture. Předaná databáze data/sklad.db zůstala bitově nezměněná; původní SHA-256 je v qa/source-database.json. Starší ZIPy mimo projekt nebyly přepisovány.

## Skutečně provedené ověření

| Oblast | Výsledek | Důkaz / hranice |
|---|---|---|
| Baseline bez knihoven | FAIL | qa/baseline.txt; chyby importů |
| Baseline po instalaci | BLOCKED/FAIL | původní pevný port 8765 obsazuje cizí Python; nebyl ukončen. Pokus s alternativním portem odhalil pevný Host testu, není započten jako PASS. |
| Regrese aktuálního zdroje | PASS: 67 testů | qa/regression-ci-portability-m1.txt; 22,365 s; Chromium + WebKit; následný visual-item-detail-m1.txt doplňuje detail karty ve dne/v noci |
| FIFO / storna / inventury / uzávěrky | PASS lokálních scénářů | test_fifo*, test_ledger, test_features; post-year inventory + pokračující pohyby |
| Souběh 20 skutečných HTTP příjemek | PASS | test_concurrency; unikátní čísla, plná zásoba, integrita |
| Excel preview/import/rollback/export | PASS uvedených scénářů | test_features včetně chyby posledního řádku, vzorců, 120 řádků, P/V/T/I a exportů |
| PDF A4 a diakritika | PASS uvedených scénářů | test_reports, output/pdf, qa/pdf-preview; příjemka 200 řádků / 11 stran |
| Chromium GUI den/noc | PASS | qa/screenshots/chromium-*; navigace + skutečné uložení příjmu |
| WebKit GUI den/noc | PASS | qa/screenshots/webkit-*; navigace + skutečné uložení příjmu |
| Firefox GUI | PASS v CI; lokálně FAIL/BLOCKED | Chromium/Firefox/WebKit prošly na všech čtyřech CI systémech v běhu 48970181718. Lokální Firefox 1.66 na macOS 27.2.1 končí chybou profilu i s privátním TMPDIR; viz qa/firefox-166-private-temp.txt. CI výsledek neruší lokální omezení. |
| Přenos zálohy přibližně 5 GB | PASS | qa/large-backup.json; 4 999 999 548 B skutečně přes HTTP/Waitress. Velikost je těsně pod 5 000 000 000 B mezí kvůli stránkování SQLite; nebyl to 5GB buffer v RAM. |
| Špatné heslo, tamper, truncation, místo, rollback | PASS | test_backups; staging nikdy nenahradí data před autentizací/integritou |
| Recovery po pádu a úklid stagingu | PASS lokálních injekčních scénářů | test_recovery; žurnál návratu i přerušené dešifrování |
| Migrace historické DEMO databáze | PASS | test_recovery; počty dokladů, integrita, snapshot, user_version |
| Milion pohybů / 1000 karet | PASS měřeného profilu | qa/performance-million.json: FIFO přibližně 2,43 s, dashboard 2,57 s, historie 2,49 s, analytika 18,20 s; nejde o srovnání s Windows ani o garanci všech možných rozložení dat. |
| Nativní ARM64 DEMO/CLEAN z DMG | PASS aktuálního zdroje s ověřeným SHA-256 | qa/native-macos.json a native-macos-ci-fix.txt: instalace do nové složky, Mach-O arm64, PATH bez Pythonu, DEMO 102/CLEAN 0 karet při prvním spuštění, PDF/XLSX, data přežijí odstranění aplikace |
| CI regrese čtyř systémů | PASS: 67 testů v každém jobu | [Běh 48970181718](https://github.com/mikrofonek/stock/actions/runs/48970181718), commit ee14848; Windows Server 2025, macOS 15 ARM64/Intel, Ubuntu 24.04, Chromium/Firefox/WebKit. Důkaz qa/ci-ee14848.json. |
| Nativní Windows DEMO/CLEAN | PASS na Windows Server 2025 | Běhy 48970181718 a 48971156425: skutečný Inno Setup EXE, instalace, běh bez Pythonu v PATH, DEMO 102/CLEAN 0 karet, PDF/XLSX, odinstalace a zachování dat. Windows 10/11 tím nejsou certifikované. |
| Vlastní bezpečnostní regrese | PASS konkrétních scénářů | XSS escaping, CSRF včetně setup/login, Origin, Host/DNS rebinding, SQL injection login, role, nucená změna hesla a deaktivace |

Přesné aktuální časy a paměť velkého přenosu jsou v JSON protokolu. Neúspěšné předchozí běhy zůstávají zachované; první generátor velké SQLite fixture chybně zahrnul rezervovanou stránku, další pokusy bezpečně odmítla kontrola volného místa. Následný proudový generátor přenáší plnou skutečnou délku bez další 5GB zdrojové alokace.

Průběžná nativní sestava selhala kvůli změně zdroje během balení (nesoulad app/ledger); viz native-macos-delivery.txt. Nebyla předána jako úspěšná. Nahrazuje ji nové neměnné sestavení: obě varianty mají shodný ověřený otisk zdrojů a skutečné nativní PASS v native-macos-frozen.txt. CLEAN se testoval i vytvořením vlastní karty, příjemky a exportem PDF.

## Stav zbývající akceptace a distribucí

| Kritérium DoD | Stav | Potřebný důkaz |
|---|---|---|
| GitHub Actions skutečně spuštěné | PASS: všechny 4 regrese a 3 nativní joby | Prověřené textové zdroje publikovány do mikrofonek/stock. Původní databáze a binární podklady nebyly přeneseny. Nahrávání artefaktů zůstává vypnuté do schválení rozsahu. |
| Windows Setup EXE | PASS na Windows Serveru | Sestavení, instalace, runtime a odinstalace obou variant ověřeny v CI; download artefaktů čeká na schválení zveřejnění. |
| macOS Intel DMG / native runtime | PASS | [Běh 48971156425](https://github.com/mikrofonek/stock/actions/runs/48971156425), qa/ci-native-1904dac.json: obě DMG skutečně sestavené a nainstalované; Mach-O x86_64, běh bez Pythonu v PATH, PDF/XLSX, data zachována po odstranění aplikace. |
| Windows 10 / Windows 11 | BLOCKED | Vlastník potvrdil, že má zatím jen Mac ARM64. Hosted Windows Server není test klientských Windows. |
| Nezávislý penetrační audit | NOT RUN | Protokol nezávislého auditora; vlastní testy jej nenahrazují. |
| Vlastnická uživatelská akceptace | NOT RUN | Vlastník projde schválené scénáře a odsouhlasí výsledek. |
| Konečná akceptace všech 56 bodů | BLOCKED | Lokální scénáře jsou doložené, úplný DoD včetně dalších platforem a vlastníka není uzavřený. |

Finální označení 0.9 RC je zakázáno, dokud povinné kritérium zůstává nesplněné. Tento protokol neprohlašuje neprovedené testy ani nedokončené externí distribuce za úspěšné.

## Opravy podle skutečných CI selhání

První Windows běh odhalil skutečnou chybu zálohy: fsync nad souborem otevřeným pouze pro čtení končil Errno 9. Snapshot nyní otevírá dočasný soubor pro čtení i zápis. Oprava prošla Windows regresí a opakovaným skutečným HTTP přenosem 4 999 999 548 B na M1 za 66,296 s, peak RSS 145 866 752 B. Starší neúspěšné běhy nejsou započtené jako úspěšné.

Další opravy se týkají testovacího prostředí: pevné Ubuntu 24.04 místo pohyblivého obrazu, Playwright 1.66, Git Bash místo prázdného WSL, LF checkout, kontrola PDF nezávislá na zalomení textu a vytvoření složky nativního protokolu na čistém runneru.

Vlastnický průchod je připravený v ACCEPTANCE-PROTOCOL.md se stavem NOT RUN. Původní binární upload automatická kontrola zamítla kvůli veřejnému přenosu neprověřených podkladů; source-only přenos prošel kontrolou. Bez schválení se nezveřejňují původní databáze, archivy ani screenshoty.

Balíčky 0.9-dev nemají certifikát vydavatele ani notarizaci Apple. Testy spouštějí skutečné zabalené aplikace po instalaci, ale necertifikují chování Gatekeeperu/SmartScreenu při stažení z internetu. Toto omezení není zaměněno za ověření klientských Windows ani za bezpečnostní audit.

Úspěšné nativní výsledky všech tří platforem jsou v qa/ci-native-1904dac.json, [CI 48971156425](https://github.com/mikrofonek/stock/actions/runs/48971156425), commit 1904dac. Navazující testovací revize bd49efb přidává screenshot detailu karty; jejích 67 testů prošlo na všech čtyřech systémech, viz qa/ci-bd49efb-*.txt a [CI 48971342777](https://github.com/mikrofonek/stock/actions/runs/48971342777). macOS CI a místní M1 mají shodný otisk zahrnutých zdrojů 27ba74f96c6fc36fd5114a7f7948401c00e19e1765d07fa304f070cb01976b24. Windows otisk používá nativní oddělovače cest a porovnává se pouze v rámci svého sestavení.

Ve složce release jsou místní ARM64 DMG obou variant, DEMO/CLEAN PyCharm ZIP, Dokumentace ZIP, QA ZIP a manifest SHA-256. Windows EXE a Intel DMG byly skutečně sestaveny a spuštěny v CI, ale nejsou dosud uchované ke stažení: nahrávání artefaktů je do schválení veřejného rozsahu vypnuté. Sestavení na runneru se nevydává za předání těchto instalačních souborů vlastníkovi.

Závěrečný běh [48971342777](https://github.com/mikrofonek/stock/actions/runs/48971342777), revize bd49efb, dokončil úspěšně všech sedm jobů: čtyři regrese a tři nativní sestavení s instalačními/runtime testy DEMO/CLEAN. Souhrn v qa/ci-bd49efb.json obsahuje výsledky a otisky každého nativního sestavení. Nahrávání artefaktů bylo skutečně přeskočeno. Následné dokumentační commity nemění otestovaný runtime ani testy.

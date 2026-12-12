# QA protokol SKLAD 0.9 – 12. 12. 2026

**Výsledek vydání: BLOCKED – Definition of Done zatím není splněna. Sestava není hotové RC.** Implementace a ověření jednotlivých scénářů nejsou totéž co konečná akceptace všech požadavků. Matice všech 56 bodů je v COVERAGE.md a výslovně označuje i neúplné pokrytí.

## Prostředí a ochrana dat

Skutečný host: MacBookAir10,1, Apple M1, ARM64, 16 GiB RAM, macOS 27.2.1 (26B131), Python 3.14.8. Testy používají dočasné databáze nebo syntetické legacy fixture. Předaná databáze data/sklad.db zůstala bitově nezměněná; původní SHA-256 je v qa/source-database.json. Starší ZIPy mimo projekt nebyly přepisovány.

## Skutečně provedené ověření

| Oblast | Výsledek | Důkaz / hranice |
|---|---|---|
| Baseline bez knihoven | FAIL | qa/baseline.txt; chyby importů |
| Baseline po instalaci | BLOCKED/FAIL | původní pevný port 8765 obsazuje cizí Python; nebyl ukončen. Pokus s alternativním portem odhalil pevný Host testu, není započten jako PASS. |
| Regrese aktuálního zdroje | PASS: 67 testů | qa/regression-delivery-67-m1.txt; 32,806 s; Chromium + WebKit; výslovně Chromium + WebKit; syntetická legacy fixture následně ověřena samostatně |
| FIFO / storna / inventury / uzávěrky | PASS lokálních scénářů | test_fifo*, test_ledger, test_features; post-year inventory + pokračující pohyby |
| Souběh 20 skutečných HTTP příjemek | PASS | test_concurrency; unikátní čísla, plná zásoba, integrita |
| Excel preview/import/rollback/export | PASS uvedených scénářů | test_features včetně chyby posledního řádku, vzorců, 120 řádků, P/V/T/I a exportů |
| PDF A4 a diakritika | PASS uvedených scénářů | test_reports, output/pdf, qa/pdf-preview; příjemka 200 řádků / 11 stran |
| Chromium GUI den/noc | PASS | qa/screenshots/chromium-*; navigace + skutečné uložení příjmu |
| WebKit GUI den/noc | PASS | qa/screenshots/webkit-*; navigace + skutečné uložení příjmu |
| Firefox GUI | FAIL/BLOCKED | qa/visual-three-engines.txt a visual-firefox-native-window.txt; browser launch selže na sandbox_extension_issue_file_to_process, pak timeout. Nebylo vykázáno jako PASS. |
| Přenos zálohy přibližně 5 GB | PASS | qa/large-backup.json; 4 999 999 548 B skutečně přes HTTP/Waitress. Velikost je těsně pod 5 000 000 000 B mezí kvůli stránkování SQLite; nebyl to 5GB buffer v RAM. |
| Špatné heslo, tamper, truncation, místo, rollback | PASS | test_backups; staging nikdy nenahradí data před autentizací/integritou |
| Recovery po pádu a úklid stagingu | PASS lokálních injekčních scénářů | test_recovery; žurnál návratu i přerušené dešifrování |
| Migrace historické DEMO databáze | PASS | test_recovery; počty dokladů, integrita, snapshot, user_version |
| Milion pohybů / 1000 karet | PASS měřeného profilu | qa/performance-million.json: FIFO přibližně 2,43 s, dashboard 2,57 s, historie 2,49 s, analytika 18,20 s; nejde o srovnání s Windows ani o garanci všech možných rozložení dat. |
| Nativní ARM64 DEMO/CLEAN z DMG | PASS aktuálního zdroje s ověřeným SHA-256 | qa/native-macos.json a native-macos-frozen.txt: instalace do nové složky, Mach-O arm64, PATH bez Pythonu, DEMO 102/CLEAN 0 karet při prvním spuštění, PDF/XLSX, data přežijí odstranění aplikace |
| Vlastní bezpečnostní regrese | PASS konkrétních scénářů | XSS escaping, CSRF včetně setup/login, Origin, Host/DNS rebinding, SQL injection login, role, nucená změna hesla a deaktivace |

Přesné aktuální časy a paměť velkého přenosu jsou v JSON protokolu. Neúspěšné předchozí běhy zůstávají zachované; první generátor velké SQLite fixture chybně zahrnul rezervovanou stránku, další pokusy bezpečně odmítla kontrola volného místa. Následný proudový generátor přenáší plnou skutečnou délku bez další 5GB zdrojové alokace.

Průběžná nativní sestava selhala kvůli změně zdroje během balení (nesoulad app/ledger); viz native-macos-delivery.txt. Nebyla předána jako úspěšná. Nahrazuje ji nové neměnné sestavení: obě varianty mají shodný ověřený otisk zdrojů a skutečné nativní PASS v native-macos-frozen.txt. CLEAN se testoval i vytvořením vlastní karty, příjemky a exportem PDF.

## Povinné chybějící ověření

| Kritérium DoD | Stav | Potřebný důkaz |
|---|---|---|
| GitHub Actions skutečně spuštěné | Čeká schválení rozsahu veřejného přenosu | Repozitář mikrofonek/stock a účet jsou ověřené. Automatická kontrola odmítla binární podklady; není obcházena. |
| Windows Setup EXE | NOT RUN | Skutečný Windows native build + kontrola instalátoru |
| macOS Intel DMG / native runtime | NOT RUN | Skutečný Intel runner a spuštění z DMG |
| Windows 10 / Windows 11 | BLOCKED | Vlastník potvrdil, že má zatím jen Mac ARM64. Hosted Windows Server není test klientských Windows. |
| Nezávislý penetrační audit | NOT RUN | Protokol nezávislého auditora; vlastní testy jej nenahrazují. |
| Vlastnická uživatelská akceptace | NOT RUN | Vlastník projde schválené scénáře a odsouhlasí výsledek. |
| Konečná akceptace všech 56 bodů | BLOCKED | Lokální scénáře jsou doložené, úplný DoD včetně dalších platforem a vlastníka není uzavřený. |

Finální označení 0.9 RC je zakázáno, dokud povinné kritérium zůstává nesplněné. Tento protokol neprohlašuje neprovedené testy ani nedokončené externí distribuce za úspěšné.

# SKLAD – administrátorská příručka

## Účty a přístupy

CLEAN nikdy nezakládá výchozí heslo. První administrátor volí jméno a heslo minimálně 8 znaků. Uživatelé mají jmenovité účty, roli skladník/administrátor a aktivaci. Nové účty a resetovaná hesla vyžadují vlastní změnu při přihlášení. Deaktivace zachová historii a zneplatní relace. Posledního aktivního administrátora nelze deaktivovat ani převést na skladníka. Změny účtů a doklady se auditují; úplný přehled je dostupný z Uživatelé.

Storno, potvrzení inventury, uzávěrku, Excel import a obnovu provádí administrátor. Skladník pořizuje běžné doklady. Relace vyprší po hodině nečinnosti. Pět neúspěšných přihlášení během minuty dočasně zablokuje další pokusy.

## Roční uzávěrka

Uzavřít lze minulý rok, s potvrzenou inventurou každého založeného skladu pro tento rok. Provoz po inventuře pokračuje. Server ověří integritu, celou historii a před zápisem vytvoří bezpečnostní zálohu. Protokol U obsahuje konečná množství, hodnoty a uložené původní FIFO vrstvy. Uzavřený rok nelze znovu otevřít; doklady v něm nelze měnit. Opravy běžných dokladů se řeší stornem k otevřenému dni.

## Excel

Stáhněte Šablony pro import, zachovejte názvy listů a anglické hlavičky. Množství/ceny mají nejvýše tři desetinná místa. Materiál se určuje kódem, umístění číselným ID z kompletního exportu, partner jménem a typem. U Pohybů slouží `number` ke seskupení řádků; aplikace přidělí vlastní schválené číslo. Typ je P/V/T, u T je `target` cílové ID. Rok inventury se zadává v listu Inventura.

Limit souboru je 5 MB a 10 000 řádků/list; rozbalený obsah nejvýše 100 MB. Vzorce, nesprávné hlavičky, duplicity, neznámé reference a záporná historie se odmítnou. Náhled simuluje celý import v savepointu a nic neuloží. Po kontrole potvrďte Uložit; znovu se validuje a celý import proběhne v jediné transakci. Při chybě je protokol na obrazovce. Kompletní export obsahuje historii, fyzické zásoby, hodnoty skladů, vrstvy a audit FIFO, minima a inventurní soupisy. Exportní listy se do provozní databáze automaticky znovu nenačítají.

## Zálohy a obnova

Při spuštěné aplikaci vzniká každou hodinu ověřená SQLite záloha. Retence je 30 dní. V Zálohách lze vytvořit i ruční kopii a stáhnout ji na USB. Lokální `.db` je nešifrovaná a chráněná oprávněním souboru. Spolu s ní se ukládá manifest velikosti a SHA-256. Chyba automatické zálohy je viditelná v administraci a souboru backup-error.txt.

Pro přenos zvolte Exportovat šifrovanou zálohu a silné heslo (8 až 1024 znaků). Heslo neukládejte vedle zálohy. Soubor `.sklad` obsahuje data i účty. Import je podporován do 5 000 000 000 bajtů včetně hlavičky. Potřebujete místo pro nahraný soubor, dešifrovanou databázi, předobnovovací kopii aktuálních dat a rezervu. Aplikace místo kontroluje předem i během operace.

V čisté instalaci nebo jako administrátor vyberte soubor, zadejte heslo a potvrďte nahrazení dat. Nahrávání probíhá po částech s průběhem; před zahájením obnovy lze nahrávání zrušit. Po zahájení probíhá autentizace, integrita, migrace kompatibilního schématu a kontrola FIFO. Před nahrazením vznikne záloha. Při chybě se zachová původní databáze. Při přerušení procesu se při dalším spuštění použije žurnál návratu. Po úspěchu se všichni odhlásí; přihlaste se účtem ze zálohy. Starší formát 0.7 je podporován v původním malém limitu; nové velké soubory používají formát 0.9.

## Data a odinstalování

Zabalená macOS aplikace ukládá CLEAN do `~/Library/Application Support/SKLAD`, DEMO do `~/Library/Application Support/SKLAD-DEMO`. Windows používá `%LOCALAPPDATA%/SKLAD-data` a `SKLAD-DEMO-data`. Instalace obsahuje program, nikoli provozní data. Odstranění programu data nemaže. Vývojový projekt používá vlastní `data/sklad.db`; nepřepisujte jej demo souborem. Pro test lze nastavit SKLAD_DATA_DIR na samostatnou složku.

Konečný RC vyžaduje všechna kritéria QA včetně externích platforem, nezávislého penetračního auditu a vlastnické akceptace. Vývojové balíčky tímto nejsou automaticky schváleny pro ostrý provoz.

# SKLAD – administrátorská příručka

## Správa přístupu v nabídce Uživatelé

V horní nabídce **Správa → Uživatelé** zvolte **Nový uživatel**. Vyplňte jméno, roli a dočasné heslo. Po uložení se okno zavře a příště se otevře prázdné. Tabulka je seřazená podle české abecedy. Hledejte i bez diakritiky a přepínejte mezi všemi, aktivními a neaktivními účty.

U konkrétního jména zvolte **Upravit** pro změnu jména nebo role. Tlačítkem **Zakázat** a potvrzením odeberete přístup a uživatele odhlásíte. Historie dokladů zůstane zachovaná. Přístup vrátíte přes **Neaktivní → Obnovit**. Alespoň jeden administrátor musí zůstat aktivní.

Volbou **Heslo** nastavíte jinému aktivnímu uživateli dočasné heslo o délce alespoň osmi znaků. Uživatel si ho při příštím přihlášení změní. Vlastní heslo změníte kliknutím na své jméno vpravo nahoře a volbou **Moje heslo**.

V horní nabídce klikněte na špendlík vedle funkce pro připnutí nebo odepnutí zkratky. Výběr se pamatuje pro každý účet v tomto prohlížeči na stejné adrese. Nemění oprávnění ani se nepřenáší v záloze databáze.

## Co se změnilo ve verzi 0.9.1

**Příjemky vystavuje skladník i administrátor. Objednávky spravuje pouze administrátor.** Skladník může vydávat, převádět, přidávat poznámky, používat oblíbené a ukládat společný soupis. Potvrzení celého skladu zůstává správci. Po hodině nečinnosti se stránka uzamkne odhlášením.

### Doplnění zásob a objednávky

1. V **Partneři** založte dodavatele typu D. V **Skladové karty → Detail materiálu** otevřete kategorii, stroj a dodavatele. Nastavte preferovaného dodavatele a uložte údaje.
2. Dole ve **Skladových kartách** vyberte díl a sklad. Zadejte minimum a případně maximum. Například při stavu 4 ks, minimu 5 ks, maximu 20 ks a 3 ks na cestě je návrh 13 ks. Bez maxima se doplňuje do minima.
3. V **Objednávky** zkontrolujte návrh pro každého dodavatele a zvolte **Založit objednávku**. Pro jiný počet použijte **Ruční objednávka**. Stáhněte PDF nebo Excel. Aplikace sama nic neposílá.
4. V evidenci objednávek zvolte **Přijmout díl**. Ověřte sklad a dodavatele, vyberte polici a zadejte skutečně přijatý počet i jednotkovou cenu. Zkontrolujte náhled. Teprve uložením vzniká pohyb. Nepřijatý zbytek zůstává na objednávce.
5. Storno propojené příjemky vrátí množství do nedodaného zbytku. Při ukončení dodávek označte **Uzavřít bez dalšího příjmu** a potvrďte. Uzavření neodepíše žádné zboží ze skladu.

### Údaje a fotografie

V detailu karty správce nastaví kategorii, podkategorii, výrobce, stroj, alternativní číslo, obsah kódu pro čtečku a náhradní díly. Čtečku nastavte jako klávesnici s ukončením Enter. Do pole uložte přesný text, který zařízení čte. Čísla s úvodními nulami zapisujte celá. Aplikace otevírání odkazů z QR neprovádí. Fotografie JPG, PNG nebo WebP se při uložení zmenší a uloží do databáze. Pro obnovu stačí přenosná záloha včetně účtů a fotografií. Nastavení konkrétního USB zařízení zůstává místní.

### Inventura po částech

Zvolte sklad a datum, připravte soupis. Filtry regálu a police omezují viditelné řádky. Tlačítko **Tisk bez množství** vytiskne zvolenou část bez evidovaného stavu. Zadejte výsledek počítání včetně nul. Pro přebytek doplňte cenu. Manka a přebytky mají odlišné barvy a textový popis.

Sporné řádky označte **Přepočítat**. Po novém přepočtu opravte počet a zrušte označení. Vyčkejte na hlášení **Uloženo** nebo klikněte na **Uložit rozpracované**. Další uživatel otevře odkaz u rozpracovaného soupisu. Změny mezi dvěma současně otevřenými formuláři se automaticky neslučují. Při konfliktu si poznamenejte vlastní hodnoty a obnovte stránku. Před potvrzením vypněte filtry a zkontrolujte všechny řádky. Teprve **Potvrdit celý sklad** zapíše rozdíly.

### Automatická rotace na USB ve Windows

1. Připojte výměnný disk. V **Zálohy → Automatická záloha na USB** obnovte stránku a zvolte správné písmeno. Windows musí médium hlásit jako výměnné.
2. Zadejte heslo přenosné zálohy a zvolte **Nastavit a zálohovat**. Heslo si bezpečně uschovejte mimo počítač i USB. Windows chrání místní kopii hesla pod aktuálním účtem pomocí DPAPI.
3. V aplikaci ověřte název složky SKLAD s jedinečnou příponou a čas zápisu. V ní vznikají soubory SKLAD-01.sklad až SKLAD-10.sklad. Po desátém úspěšném zápisu se opět nahradí první soubor. Pořadí určujte podle data změny, ne podle nejvyššího čísla. Pro okamžitou kopii použijte **Zálohovat na USB nyní**.
4. Hodinová úloha běží jen při spuštěném programu. Při chybějícím médiu místní kopie zůstane funkční. Připojte původní USB a zálohujte ručně. Neodstraňujte označení disk.json. Ruční exporty mimo rotační složku se nerotují.
5. Pro kontrolu použijte **Zkontrolovat databázi**. Aplikace ověří SQLite, vazby a přepočet FIFO. Upozornění na chybějící místní zálohu se objeví po dvou hodinách. Po přechodu na jiný účet nebo počítač nastavte USB znovu.


## Export databáze a zálohování

**Chci uložit celý sklad na USB.** Použijte šifrovaný soubor `.sklad`. Obsahuje účty, hesla v uložené podobě, karty, doklady i historii pro FIFO. Excel slouží k práci s tabulkami. Samotný soubor `.db` nelze vybrat ve formuláři pro import.

1. Požádejte kolegy, aby dokončili doklady. Poznamenejte si číslo posledního dokladu a celkovou hodnotu ze **Stav skladu k datu** pro dnešní den.
2. Jako administrátor otevřete vlevo **Zálohy**. Nahoře najdete skutečnou datovou složku této instalace. Cestu můžete zkopírovat do adresního řádku Průzkumníka a stisknout Enter.
3. Pro rychlou místní kopii klikněte na **Vytvořit zálohu**. V části **Místní kopie** zkontrolujte nový záznam. Kopie na stejném disku nepomůže při poruše disku.
4. V části **Export databáze** ponechte **Zdroj zálohy → Aktuální databáze**. Zadejte jedinečné heslo o 8 až 1024 znacích. Uschovejte ho odděleně. Bez něj soubor neobnovíte.
5. Klikněte na **Exportovat šifrovanou zálohu**. V prohlížeči stiskněte **Ctrl + J** a u dokončeného souboru `sklad.sklad` zvolte zobrazení ve složce. Obvykle jde o Stažené soubory.
6. Připojte USB. V Průzkumníku otevřete **Tento počítač**, na USB založte složku například `SKLAD\2026-12-24`. Soubor zkopírujte přes Ctrl + C a Ctrl + V. Nepřepisujte poslední funkční zálohu. Pro soubory nad 4 GB použijte exFAT nebo NTFS.
7. Porovnejte velikost obou souborů ve Vlastnostech. Ověřte obnovu v oddělené čisté instalaci podle postupu níže. USB bezpečně vysuňte a uložte mimo počítač. Export opakujte po směně a před každou aktualizací.

## Kde jsou data ve Windows

- Stiskněte **Win + R**, vložte `%LOCALAPPDATA%\SKLAD-data` a potvrďte. U číslované instalace použijte stejnou příponu jako u zástupce, například `%LOCALAPPDATA%\SKLAD-data-2` pro SKLAD CLEAN-2. Rozhodující je cesta na stránce Zálohy.
- `sklad.db` je živá databáze. Za běhu ji nekopírujte ani nepřepisujte. Do složky programu žádná data nevkládejte.
- `backups` obsahuje místní kopie včetně bezpečnostní kopie před obnovou. Při běhu aplikace se zálohuje každou hodinu, retence je 30 dní. Při chybě zkontrolujte hlášení v Zálohách, volné místo a `backup-error.txt`.
- `pred-aktualizaci` v původní datové složce obsahuje kopii před převzetím dat. Soubory `.db` jsou nešifrované. Uchovávejte je s odpovídajícím souborem `.json` stejného jména, který obsahuje velikost a kontrolní součet SHA-256.

## Migrace na novou verzi na stejném počítači

1. Exportujte aktuální databázi na USB. Restartujte Windows, přihlaste se pod stejným účtem Windows a starý SKLAD nespouštějte. Zavření okna prohlížeče samo o sobě server neukončí.
2. Rozbalte instalační ZIP a spusťte Windows-Setup.exe. Zkontrolujte cestu nabídnuté databáze. Instalátor hledá základní SKLAD CLEAN v profilu přihlášeného uživatele.
3. **Ano** vytvoří bezpečnostní kopii, převede kompatibilní databázi a ověří data v nové složce. Použijte původní přihlášení. **Ne** založí oddělenou prázdnou instalaci. V obou případech zůstane stará verze s daty zachovaná.
4. Novou verzi otevřete číslovaným zástupcem. Pokud používáte jinou nebo číslovanou databázi, zvolte Ne a obnovte její export podle další kapitoly. Při chybě převodu dál pracujte pouze s původní verzí.
5. Po kontrole určete jedinou verzi pro další zápisy. Změny mezi kopiemi se nesynchronizují.

## Obnova na novém počítači nebo opakovaná obnova

**Import nahradí všechny současné záznamy i účty.** Pokud jste od zálohy vystavili další doklady, v obnoveném skladu nebudou. Nejdříve vyexportujte současný stav do dalšího souboru.

1. Z USB zkopírujte vybraný soubor `.sklad` například do Dokumentů. Na cílovém disku ponechte místo pro nahraný soubor, rozbalenou databázi, kopii současné databáze a rezervu. Limit importu je 5 000 000 000 bajtů.
2. V čisté instalaci na obrazovce **První spuštění** přejděte k **Import zálohy** bez zakládání účtu. V používané instalaci se přihlaste jako administrátor, otevřete **Zálohy** a zkontrolujte cílovou složku.
3. Vyberte soubor z Dokumentů a zadejte heslo z exportu. Zaškrtněte **Potvrzuji nahrazení databáze** a klikněte na **Importovat zálohu**. Zrušit lze pouze nahrávání. Poté vyčkejte na výsledek kontroly a převodu.
4. Po úspěchu se přihlaste účtem platným v době zálohy. Zkontrolujte poslední doklad v Historii dokladů, množství vybrané karty a hodnotu skladu ke stejnému datu. Až pak pokračujte v práci.

## Jak vrátit starší stav nebo napravit chybnou obnovu

1. Zastavte zápisy. V **Zálohy → Export databáze → Zdroj zálohy** vyberte **Místní kopie** z okamžiku před změnou nebo **Před aktualizací** v původní instalaci. Název `sklad-20261224-143608-123456.db` znamená 24. 12. 2026 ve 14.36.08.
2. Pokud máte externí dvojici souborů `.db` a `.json`, zkopírujte oba do složky `backups` cílové instalace pod původními názvy. Nic nepřepisujte. Obnovte stránku Zálohy a zvolte tuto kopii. Při chybě kontrolního součtu použijte jinou ověřenou dvojici.
3. Exportujte vybranou kopii s novým heslem do `.sklad`. Opakujte postup obnovy výše. Pokud se po obnově nemůžete přihlásit, použijte oddělenou čistou instalaci a poslední ověřený přenosný soubor.
4. Při chybném hesle zkontrolujte soubor a rozložení klávesnice. Při přerušení obnovy spusťte stejnou instalaci znovu, aby mohla dokončit návrat. Nemažte pomocné soubory. Při opakované chybě uchovejte data i přesné znění hlášení pro podporu.

## Účty a přístupy

CLEAN nikdy nezakládá výchozí heslo. První administrátor volí jméno a heslo minimálně 8 znaků. Uživatelé mají jmenovité účty, roli skladník/administrátor a aktivaci. Nové účty a resetovaná hesla vyžadují vlastní změnu při přihlášení. Deaktivace zachová historii a zneplatní relace. Posledního aktivního administrátora nelze deaktivovat ani převést na skladníka. Změny účtů a doklady se auditují; úplný přehled je dostupný z Uživatelé.

Storno, potvrzení inventury, uzávěrku, Excel import a obnovu provádí administrátor. Skladník vystavuje příjemky, výdejky a převodky. Objednávky spravuje administrátor. Relace vyprší po hodině nečinnosti. Pět neúspěšných přihlášení během minuty dočasně zablokuje další pokusy.

## Roční uzávěrka

Uzavřít lze minulý rok, s potvrzenou inventurou každého založeného skladu pro tento rok. Provoz po inventuře pokračuje. Server ověří integritu, celou historii a před zápisem vytvoří bezpečnostní zálohu. Protokol U obsahuje konečná množství, hodnoty a uložené původní FIFO vrstvy. Uzavřený rok nelze znovu otevřít; doklady v něm nelze měnit. Opravy běžných dokladů se řeší stornem k otevřenému dni.

## Oprava skladové karty

1. V nabídce **Skladové karty** vyhledejte díl a v části **Detail materiálu** klikněte na jeho kód a název.
2. Rozbalte **Upravit kartu**. Opravte název a před prvním pohybem případně také měrnou jednotku. Zvolte **Uložit změny**.
3. Zkontrolujte výsledek v detailu. Změnu dohledáte v auditu. Nový název se použije i při opětovném zobrazení starších dokladů.

Kód zůstává stejný. Jednotka se zamkne po prvním pohybu včetně importu počátečních zásob. Ani nulová zásoba ji neodemkne. Před importem proto ověřte sloupec `unit` na listu Karty. Množství a cenu opravujte přes storno a opravný doklad v Historii dokladů.

## Excel

Stáhněte Šablony pro import, zachovejte názvy listů a anglické hlavičky. Množství/ceny mají nejvýše tři desetinná místa. Materiál se určuje kódem, umístění číselným ID z kompletního exportu, partner jménem a typem. U příjemek, výdejek a převodek na listu Pohyby slouží `number` ke seskupení řádků; aplikace přidělí vlastní schválené číslo. Typ je P/V/T, u T je `target` cílové ID. Rok inventury se zadává v listu Inventura.

Limit souboru je 5 MB a 10 000 řádků/list; rozbalený obsah nejvýše 100 MB. Vzorce, nesprávné hlavičky, duplicity, neznámé reference a záporná historie se odmítnou. Náhled simuluje celý import v savepointu a nic neuloží. Po kontrole potvrďte Uložit; znovu se validuje a celý import proběhne v jediné transakci. Při chybě je protokol na obrazovce. Kompletní export obsahuje historii, fyzické zásoby, hodnoty skladů, vrstvy a audit FIFO, minima a inventurní soupisy. Exportní listy se do provozní databáze automaticky znovu nenačítají.

## Data a odinstalování

Zabalená macOS aplikace ukládá CLEAN do `~/Library/Application Support/SKLAD`, DEMO do `~/Library/Application Support/SKLAD-DEMO`. Windows používá `%LOCALAPPDATA%/SKLAD-data` a `SKLAD-DEMO-data`. Instalace obsahuje program, nikoli provozní data. Odstranění programu data nemaže. Vývojový projekt používá vlastní `data/sklad.db`; nepřepisujte jej demo souborem. Pro test lze nastavit SKLAD_DATA_DIR na samostatnou složku.

Konečný RC vyžaduje všechna kritéria QA včetně externích platforem, nezávislého penetračního auditu a vlastnické akceptace. Vývojové balíčky tímto nejsou automaticky schváleny pro ostrý provoz.

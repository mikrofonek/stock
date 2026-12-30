# SKLAD – přehled projektu a návrh oprav

Stav k 30. 12. 2026 · pracovní složka a sestavení 0.9.2 CLEAN pro Windows x64

**Hlavní závěr.** Běžná práce skladu má dobré pokrytí automatickými testy. Největší riziko pro pokračování vývoje představují soubory mimo evidenci Gitu. Pro provoz je důležité ověřit obnovu na cílovém počítači, ochranu souborů a rozsah práv skladníka. Samotné sestavení instalátoru ještě nedokládá bezpečný přechod ze staré instalace.

## 1. K čemu aplikace slouží

Podle [zadání](handoff/REQUIREMENTS.md) a [hlavní aplikace](../app.py) jde o českou evidenci náhradních dílů pro jeden sdílený počítač. Pracuje offline, počítá s více jmenovitými uživateli, několika sklady, regály a policemi. Ceny vede v Kč bez DPH. Provoz v místní síti z více počítačů není doložen. Kontrola při šířce telefonu znamená emulaci v prohlížeči na počítači.

- **Skladník** hledá díly, eviduje dodávky a spotřebu, například několik dílů na opravu stroje. Převádí zboží, počítá zásoby, prohlíží historii, ceny a statistiky. Může vystavit běžnou příjemku.
- **Administrátor** navíc spravuje přístupy, katalog, objednávky a jejich příjem, potvrzuje inventury, stornuje doklady, uzavírá roky a zajišťuje přenos dat.
- **Ocenění FIFO** znamená, že výdej čerpá nejstarší dostupné nákupy daného dílu ve skladu. Police určuje fyzické množství. Průměrná cena v přehledu není příslibem ceny příštího výdeje. Podrobnosti jsou v [pravidlech FIFO](FIFO_SPECIFICATION.md).

## 2. Jak číst výsledky

Přehled vychází z prohlídky zdrojů, webových souborů, databázového schématu, instalátoru, sestavení, CI, testů a dokumentace. Využívá [protokol 0.9.2](../release/0.9.2/PROTOKOL.md), místní výpis `tmp/reg41b.log` se 106 úspěšnými testy a [matici pokrytí](COVERAGE.md). Při psaní tohoto dokumentu jsem testy znovu nespouštěl. Neprováděl jsem penetrační test, instalaci ani kontrolu osobních údajů v živé databázi. Generované kopie, knihovny dodavatelů a staré binární verze jsem samostatně neauditoval.

| Stav | Význam |
|---|---|
| funguje | Existuje implementace i kladný výsledek uvedeného scénáře. Nevztahuje se automaticky na jiné verze a zařízení. |
| nefunguje | Existuje konkrétní překážka nebo chybějící krok v popsané cestě. |
| nedokončená | Část je dostupná, ale chybí důležitá část očekávaného výsledku. |
| neověřeno | Výsledek pro danou verzi, prostředí či skutečný pracovní postup není doložen. |

### Sklad, doklady a ceny

| Funkce | Stav | Co je doloženo a kde |
|---|---|---|
| Přehled a rychlé akce | funguje | Dlaždice, stav, hledání a nízké zásoby. `ui.py`, `warehouse_tools.py`, `test_search.py` |
| Horní menu a osobní zkratky | funguje | Střídání účtů, připnutí a odebrání. Výběr je v konkrétním prohlížeči a adrese. `static/desk.js`, `test_user_admin.py` |
| Skladové karty a detail | funguje | Kód, název, jednotka, editace, deaktivace, pohyby. Po prvním pohybu je jednotka chráněná. `app.py`, `test_features.py` |
| Katalog a osobní výběr | funguje | Kategorie, fotografie, alternativy, poznámky, oblíbené a poslední položky. `catalog.py`, `test_next.py` |
| Sklady, regály, police, dodavatelé a odběratelé | funguje | Vytvoření a výběr v dokladech, práce s umístěním a partnery. `app.py`, `workbooks.py`, `test_features.py` |
| Hledání a řazení | funguje | Čísla kódů v přirozeném pořadí, název, množství, hodnota, hledání části názvu. `stock_view.py`, `test_search.py` |
| Čtečka čárového kódu a QR | neověřeno | Vyhledávací pole přijímá text. Skutečná čtečka, její nastavení a konkrétní formát QR vyžadují provozní zkoušku. |
| Víceřádková příjemka | funguje | Skladník i správce, nepovinná reference, ověřeno 50 položek, chyba posledního řádku nezapíše předchozí. `test_user_admin.py` |
| Výdejka a údržba | funguje | Více řádků, dostupné množství, reference opravy, náhled FIFO a oprava chybných vstupů. `app.py`, `static/rows.js`, `test_search.py` |
| Kopie dokladu a rychlý výběr | funguje | Převzetí řádků do nového dokladu. `warehouse_tools.py`, `test_next.py` |
| Převodky | funguje | Přesun mezi místy a sklady, kontrola stejného cíle, původ vrstev a storno. `ledger.py`, `test_fifo04.py`, `test_ledger.py` |
| Ocenění a zpětné zápisy | funguje | Kontrola historie, zákaz záporné zásoby, přepočet vrstev, přesnost na tisíciny. `fifo.py`, `test_fifo.py`, `test_numbers.py` |
| Stav k datu | funguje | Sedm sloupců jako u příjemky, součet množství, umístění a vážená cena. Při výběru police je hodnota za sklad oddělená. [Kontrola](qa/stock-40/README.md) |
| Historie, opravy a storna | funguje | Kombinované filtry, důvod, navázaná oprava a kontrola přípustnosti storna. `history_view.py`, `test_ledger.py` |
| PDF dokladů a protokolů | funguje | Český text, stránkování A4 a výpočty. `reports.py`, `test_reports.py` |
| Minima, maxima a návrhy nákupu | funguje | Limity po skladech, výpočet doplnění a zohlednění objednávek. `purchases.py`, `test_next.py` |
| Objednávky a dílčí dodávky | funguje | Přístup správce, příjem více řádků a návaznost storna. Ručně zapsané číslo PO samo nepáruje objednávku. `purchases.py`, `test_next.py` |
| Sdílená inventura | funguje | Uložení soupisu, kontrola změn, tisk, přepočítání a potvrzení za sklad. `counting.py`, `test_next.py` |
| Inventurní rozdíly a roční uzávěrka | funguje | Ocenění přebytku a manka, úplnost všech skladů, uzamčení období. `ledger.py`, `test_ledger.py` |

### Přehledy, účty a přenos dat

| Funkce | Stav | Co je doloženo a kde |
|---|---|---|
| Statistika a grafy | funguje | Pohyby, spotřeba, ocenění k datu, partneři, ceny, ABC, ležáky a exporty. `analytics.py`, `analytics_web.py`, `test_analytics.py`, [matice](COVERAGE.md) |
| Export filtrovaného skladu | funguje | Excel a PDF respektují výběr. Formát rozlišuje součty, místa a hodnoty za sklad. `stock_export.py`, `test_features.py` |
| Šablony, import a export Excel | funguje | Náhled, chyby, potvrzení, karty, počáteční zásoby, doklady, inventury a export historie. `excel_web.py`, `workbooks.py`, `test_features.py` |
| Okamžitá záloha po potvrzení Excelu | nefunguje | Větev pro Excel v `app.py` se při samostatné obsluze `POST /excel` nepoužije. `excel_web.py` po zápisu přesměruje bez volání zálohy. Závěr z kódu, nikoli výsledek testu souborů. Hodinový plán funguje samostatně. |
| Opakovaný přímý import sestavy WinFAS PDF | neověřeno | Nenašel jsem uživatelský postup v aplikaci pro tento formát. Předchozí jednorázový převod dat neprokazuje obecnou podporu PDF. |
| První spuštění, přihlášení a odhlášení | funguje | Založení prvního správce, kontrola hesla a účtu, odhlášení. `app.py`, `test_quality.py` |
| Hodinová nečinnost v provozu | neověřeno | Časovač je v `static/desk.js` a kontrola relace v `app.py`. Nedoložena celá hodina s více kartami a uspáním PC. |
| Správa uživatelů | funguje | Tabulka A, hledání, role, změny hesel, vynucení změny, deaktivace, obnova a poslední správce. `accounts.py`, `test_user_admin.py` |
| Audit změn | funguje | Záznamy důležitých operací a výpis správci. Neprokazuje nezměnitelnost při přímém přístupu k souboru. `ledger.py`, `app.py` |
| Nápověda podle role | funguje | Skladník dostane PDF, správce HTML příručky i PDF. `app.py`, `ui.py`, `test_features.py` |
| Ruční, hodinová a místní záloha | funguje | Kontrola integrity, hlášení chyby, místní retence 30 dní. Automatika vyžaduje běžící aplikaci. `backups.py`, `test_recovery.py` |
| Šifrovaný export a obnova | funguje | Soubor `.sklad`, chybné heslo, poškození, obnova do prázdné instalace a návrat při selhání. `backup_web.py`, `test_backups.py` |
| Obnova do 5 GB v 0.9.2 | neověřeno | Starší [měření](qa/large-backup.json) dokládá 4 999 999 548 B. Opakování s tímto sestavením není doloženo. |
| Rotace deseti USB souborů | funguje | Ověřeno na simulovaném svazku. Místní zálohy mají jiné pravidlo. `usb_backup.py`, `test_next.py` |
| Skutečný USB disk a obnova na jiném PC | neověřeno | Ověřit zápis, odpojení, rotaci a obnovu s heslem mimo původní účet Windows. |
| Migrace databázového schématu | funguje | Kopie před změnou, starší databáze a kontrola výsledku. `schema_updates.py`, `test_next.py`, `test_recovery.py` |
| Spuštění balíčku Windows 0.9.2 | funguje | Program odpověděl na localhostu. Kopie odpovídala zdroji včetně 208 karet, 208 dokladů a FIFO. [Protokol](../release/0.9.2/PROTOKOL.md) |
| Průvodce instalací 0.9.2, převzetí i odmítnutí dat | neověřeno | Obě cesty jsou v `installer.iss` a `runtime.py`. Program byl spuštěn přímo, průvodce této verze nebyl otestován. |
| macOS a CI pro 0.9.2 | neověřeno | Existují starší výsledky a `.github/workflows/qa.yml`. Chybí důkaz pro přesně toto sestavení. |
| Opakovatelné vydání ze samotného Gitu | nedokončená | V pracovní složce jsou důležité nesledované soubory. Čistý klon nebyl vyzkoušen. |
| Převzetí do ostrého provozu | nedokončená | Chybí doložené uživatelské převzetí a nezávislý bezpečnostní audit podle [akceptace](handoff/ACCEPTANCE.md). |

## 3. Duplicity, nepoužívané části a rozpory

| Nález | Dopad a doporučení |
|---|---|
| Git nesleduje mimo jiné `catalog.py`, `counting.py`, `extra_web.py`, `history_view.py`, `purchases.py`, `stock_view.py`, `stock_export.py`, `usb_backup.py`, `warehouse_tools.py`, `static/desk.js`, několik testů a `docs/SKLAD-Uzivatel.pdf`. | Samotný commit změněného `app.py` by tyto soubory nepřenesl. Před vydáním projít `git status --short`, vybrat související soubory a ověřit sestavení v odděleném čistém klonu. Nezahrnovat provozní data. |
| `extensions.import_excel` nemá nalezené volání v aplikačních ani testovacích souborech. `extensions.excel` a `extensions.pdf` používá starší test. | Běžný provoz používá `workbooks.py` a `reports.py`. Před odstraněním ověřit externí skripty. Celý modul ponechat, stále zajišťuje i doklady a kontroly data. |
| `migration.encrypt` se používá v testu starého formátu, `migration.restore` volá i produkční obnova. | Zachovat zpětnou kompatibilitu. Starší formát oddělit od aktuálního přenosu v `backups.py`. |
| `app.py` kombinuje obecný směrovač s konkrétními cestami Flasku. Kontrola hostitele a původu je na více místech. | Pravidla se mohou časem rozejít. Příkladem je vynechaná záloha po Excelu. Sjednotit obsluhu zápisů a doplnit testy před přesunem kódu. |
| `app.py`, `build_release.py` a `installer.iss` uvádějí 0.9.2, `ui.py` a `reports.py` zobrazují SKLAD 1.0, README a příručky obsahují starší označení. | Uživatel může při podpoře hlásit jiné číslo, než má instalátor. Rozlišit produktovou značku a verzi sestavení, číslo generovat z jednoho zdroje. |
| Původní zadání žádá denní i noční režim. Pozdější návrh žádal tmavý režim vynechat. V `static/theme.js` a testech přepínač stále je. | Rozhodnout, zda se omezení vztahovalo také na běžící aplikaci. |
| `docs/SKLAD-Administrator.html` je samostatná kopie. Web vytváří HTML z `ADMIN_MANUAL.md`. Skladník čte samostatné PDF. | Aktualizace jednoho textu se nemusí projevit v ostatních výstupech. Generovat a kontrolovat příručky při vydání. |
| `requirements-lock.txt` existuje, start a CI instalují podle volnějšího `requirements.txt`. | Další instalace může získat jiné verze knihoven. Ověřit připnuté závislosti v čistém prostředí. |

## 4. Bezpečnost a ochrana dat

Jde o pozorování z lokálního kódu. Nezjišťoval jsem, zda někdo skutečně získal cizí data. Zjištěná rizika nejsou důkazem incidentu.

| Oblast | Co je zavedeno | Co prověřit nebo změnit |
|---|---|---|
| Hesla ve zdrojích | Pevné ukázkové přihlašovací údaje obsahují `seed_demo.py`, demo dokumentace a testy. CLEAN si při prvním spuštění zakládá účet. V prohlédnuté přihlašovací cestě jsem nenašel pevné produkční heslo. | Demo účty nepoužívat v provozu. Ověřit konečné archivy, žádná hesla zde neopisuji. Historie Git a osobní soubory nebyly předmětem kontroly. |
| Ukládání hesel | Náhodná sůl pro účet, PBKDF2-HMAC-SHA256 s 600 000 iteracemi, minimum 8 znaků, dočasná hesla a rušení relací při změně. `app.py`, `accounts.py` | Ověřit postup předávání dočasného hesla. Heslo přenosné zálohy uložit odděleně od média. |
| Přihlášení | Limit pěti pokusů za minutu je společný pro celý proces. Úspěch jej vymaže. Relace jsou v paměti, po hodině nečinnosti je server zneplatní. | Chyby jednoho pracovníka mohou krátce blokovat ostatní. Ověřit střídání směn, více karet a jednoznačné odhlášení. |
| Web | Pouze localhost, kontrola hostitele a původu, tokeny CSRF, HttpOnly a SameSite, omezení skriptů a vypnutá mezipaměť odpovědí. | Ověřit oddělení souběžných instalací. Cookies pro stejný název hostitele nejsou oddělené pouze číslem portu. `app.py` a `runtime.py` rozlišují některé pojmenované instance. |
| Oprávnění | Objednávky, správa účtů, uzávěrka, potvrzení inventury a storna mají kontrolu správce. V `app.py` lze po přihlášení zakládat karty, umístění a partnery bez stejné kontroly. | Ověřit zamýšlená práva pro **zakládání** záznamů. Změny existujících karet mají odlišná pravidla. Samotné skrytí tlačítka práva neřeší. |
| Databáze a kopie | Místní SQLite a stažené `.db` nejsou šifrované aplikací. Přenosná `.sklad` šifrovaná je. `git ls-files` neukázal sledované soubory `.db`, `.sqlite`, `.sklad` ani obsah `import/`. | Kdo má oprávnění k souborům ve Windows, může číst data mimo webové role. Ověřit práva k datům, zálohám, Staženým souborům a exportům. Zvlášť důležité při sdíleném účtu Windows. |
| Distribuce | `build_release.py` používá při balení zdrojů seznam výjimek a pro dokumentaci prochází adresáře. Instalátor 0.9.2 není podepsaný. | Před distribucí kontrolovat seznam obsahu, zejména případné databáze, soubory s nastavením, výpisy a snímky. Kontrolní součet ověřuje shodu souboru, sám neprokazuje vydavatele. |
| Souběh a dostupnost | `app.py` zamyká téměř každý požadavek přes `DB_LOCK`. Existuje test 20 současných příjmů. | Při dlouhém exportu či obnově může čekat i čtení. Změřit dobu odezvy při reálném souběhu. Zámky neměnit bez testů konzistence. |

## 5. Technologie a spuštění

| Vrstva | Použité soubory a nástroje |
|---|---|
| Server | Python 3.11 nebo vyšší podle spouštěče, Flask a Waitress. `app.py`, `runtime.py` |
| Data | SQLite, schéma verze 5, celočíselné škálované hodnoty a Decimal. `schema.sql`, `schema_updates.py`, `fifo.py`, `ledger.py` |
| Web | HTML vytvářené Pythonem, CSS, JavaScript a místní Chart.js. `ui.py`, `static/` |
| Soubory a zálohy | openpyxl, ReportLab a cryptography. `workbooks.py`, `reports.py`, `backups.py` |
| Testy a sestavení | unittest, Playwright, GitHub Actions, PyInstaller a Inno Setup pro Windows. `tests/`, `.github/workflows/qa.yml`, `build_release.py`, `installer.iss` |

### Pro běžného uživatele ve Windows

1. Pokud přecházíte ze starší verze, nejdřív vytvořte šifrovanou zálohu a uschovejte heslo. Zkontrolujte, ze které instalace a složky dat přecházíte.
2. Otevřete [balíček 0.9.2](../release/0.9.2/SKLAD-Windows-10-x64.zip), rozbalte jej a postupujte podle [návodu](WINDOWS-CLEAN.txt). Balíčky v `release/` jsou místní výstupy a v čistém klonu nemusí být přítomné.
3. Při nabídce převzetí původních dat ověřte zdrojovou cestu. Volba Ano má převzít kopii dat i účtů. Volba Ne má založit samostatnou prázdnou instalaci a původní zachovat. Jde o navržené chování průvodce, které ještě vyžaduje zkoušku pro 0.9.2.
4. Spusťte zástupce SKLAD CLEAN. Porovnejte poslední doklady, počty, množství a ocenění. Do dvou oddělených kopií současně nezapisujte. Výchozí data první instalace jsou v `%LOCALAPPDATA%\SKLAD-data\sklad.db`. Skutečnou cestu ověřte ve Správě v Zálohách.

### Pro vývojáře na Windows

Pro samostatnou zkoušku ze zdrojů spusťte v PowerShellu v kořeni projektu následující příkazy. Nový adresář oddělí test od provozních dat. První příprava prostředí může vyžadovat internet pro knihovny.

```powershell
$env:SKLAD_DATA_DIR = Join-Path $PWD ("tmp\zkouska-" + [guid]::NewGuid().ToString())
$env:SKLAD_PORT = "18790"
.\START-WINDOWS.bat
```

Otevřete [místní adresu](http://127.0.0.1:18790/) pouze při spuštění s tímto portem. Při obsazeném portu vyberte jiný volný. V prázdné databázi vytvořte vlastního správce. Zastavte server v konzoli pomocí Ctrl+C. Bez nastavení cesty používají zdrojové soubory standardně `data/sklad.db`. Na macOS je připravený `start-macos.command`. Samotné zavření karty prohlížeče server nevypíná.

## 6. Doporučené pořadí oprav

1. **Zajistit obnovitelnost projektu.** Projít nesledované soubory a bezpečně uložit úplný zdroj bez skladových dat. Z čistého klonu ověřit start, PDF nápovědu, testy a sestavení. Tím se sníží riziko ztráty práce.
2. **Ověřit obnovitelnost dat.** Na kopii vyzkoušet obě volby instalátoru, přenos účtů, obnovení zálohy na druhém PC a skutečné USB. Doplnit a otestovat okamžitou zálohu po potvrzeném importu Excelu včetně jasného rozlišení úspěšného zápisu a selhání zálohy.
3. **Potvrdit přístupy.** Rozhodnout o zakládání číselníků, ověřit přístup k místním souborům a střídání účtů. Doplnit testy pro jednotlivé role, relace a přímé požadavky.
4. **Zkontrolovat vydání.** Omezit obsah archivů na potřebné soubory, sjednotit verze, nápovědu a závislosti. Ověřit původ instalátoru a vyřešit podpis před širší distribucí.
5. **Dokončit akceptaci.** Projít typickou směnu s vlastníkem, reálnou čtečkou a obnovou po chybě. Zajistit nezávislé bezpečnostní posouzení a zaznamenat přesnou verzi i prostředí.
6. **Zjednodušovat až po zajištění testů.** Sjednotit kontroly požadavků, přezkoumat staré exporty a měřit odezvu při souběhu. Neodstraňovat podporu starších záloh bez ověření.

## 7. Otázky pro vlastníka

1. Přihlašují se pracovníci do Windows jedním společným účtem, nebo má každý vlastní? Kdo má mít přístup k místním kopiím databáze?
2. Má skladník smět zakládat nové karty, partnery a skladová umístění, nebo má pouze vybírat ze záznamů založených správcem?
3. Je převod PDF z WinFAS jednorázový, nebo má jít o opakovanou funkci přímo v aplikaci?
4. Má být „SKLAD 1.0“ trvalá značka vedle skutečného čísla sestavení? Týká se odložení tmavého vzhledu i přepínače v současné aplikaci?
5. Proběhlo již mimo projekt ověření instalátoru 0.9.2 na Windows 10 nebo 11, obnova ze skutečného USB, zkouška čtečky či uživatelské převzetí? Pokud ano, kde jsou výsledky?

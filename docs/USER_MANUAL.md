# SKLAD – uživatelská příručka 0.9

## Rychlá práce ve verzi 0.9.1

V horním menu otevřete **Doklady** pro příjemky, výdejky a převodky. **Sklad** obsahuje skladové karty a inventury. Pod **Přehledy** najdete stav skladu k datu. Na telefonu nejdřív klepněte na **Menu**.

Špendlík vedle funkce přidá zkratku do rychlého přístupu vlevo. Dalším kliknutím ji odeberete. Na telefonu posouvejte řádek zkratek do stran. Výběr platí pro váš účet v tomto prohlížeči na stejné adrese. Pod svým jménem vpravo nahoře najdete **Moje heslo** a **Odhlásit se**.

### Tabulková příjemka

Vyplňte datum, dodavatele a případně číslo objednávky. Každý díl dodávky má vlastní řádek. Vyhledejte kód nebo název, ověřte umístění a zadejte množství a jednotkovou cenu bez DPH. Enter po množství přejde na cenu, po ceně na další řádek. Na konci tabulky se přidá prázdný řádek. Tlačítko **+ 10 řádků** připraví místo pro větší dodávku. Křížkem odeberete řádek z rozepsané příjemky.

Sloupec **Celkem Kč** ukazuje hodnotu řádku, pod tabulkou najdete součet celé dodávky. Před uložením zkontrolujte **Náhled příjemky**. Na telefonu jsou pole každého řádku uspořádaná pod sebou.

### Tabulková výdejka

Zvolte datum a partnera. Pro údržbu můžete doplnit číslo opravy nebo protokolu. V řádku vyberte díl, umístění a množství. Enter po množství přesune kurzor na další řádek. Na konci přidá nový. Stejně jako u příjemky můžete použít **Přidat položku**, **+ 10 řádků** nebo křížek pro odebrání řádku.

Sloupec **Dostupnost** ukazuje zásobu na místě i celkem. Při opakovaném výběru dílu ze stejného místa zohledňuje množství z předchozích řádků. Před uložením použijte **Náhled cen FIFO**. Prázdné řádky se neukládají.

- Příjemku vystaví skladník i správce. Objednávky spravuje administrátor. Po hodině nečinnosti se přihlaste znovu.
- U karty zvolte hvězdičku pro oblíbené. Na výdejce se nabízejí spolu s posledními díly. V poli čísla dílu funguje čtečka jako klávesnice. Jediné dostupné umístění se předvyplní. Před uložením ho zkontrolujte.
- V historii vyberte **Duplikovat**. Ověřte nové datum, množství a umístění. Nový doklad vznikne až po uložení. Na nové výdejce se použije aktuální FIFO.
- Klikněte na barevný stav na přehledu. Zobrazí se příslušné aktivní karty. Vyprodané karty mají nulovou celkovou zásobu. Upozornění Pod minimem sleduje jednotlivé sklady. Bez pohybu znamená kladnou zásobu bez pohybu alespoň 180 dní.
- V detailu karty najdete případnou fotografii, náhradní díly a historii změn. Pro další směnu můžete přidat poznámku.
- V inventuře vyberte regál nebo polici, vytiskněte soupis bez množství a zadejte počty. Sporné řádky označte **Přepočítat**. Po opravě označení zrušte. Před odchodem vyčkejte na hlášení **Uloženo**. Sdílený soupis nakonec zkontroluje a potvrdí správce.


Stav vydání: vývojová sestava při ověřování RC. Aktuální výsledky a blokace jsou v QA-REPORT.md. Pro skutečná data používejte CLEAN; DEMO má vlastní datový adresář.

Spusťte aplikaci SKLAD. Prohlížeč otevře místní adresu 127.0.0.1:8765. Aplikace běží offline, v češtině, částky jsou v CZK bez DPH. Okno serveru/aplikaci ponechte spuštěné. Denní/noční režim přepnete v záhlaví.

## První použití a přihlášení

CLEAN neobsahuje účty ani materiál. Zadejte jméno administrátora a vlastní heslo nejméně 8 znaků, potom se přihlaste. Alternativou je import šifrované zálohy původní instalace. DEMO obsahuje výhradně zkušební data Zetor; přístupy jsou v samostatném README-DEMO.md dodávaném s DEMO.

## Karty, sklady a partneři

Založte skladové karty s jednoznačným kódem a měrnou jednotkou. V sekci Sklady zadejte sklad, regál a polici. Partneři jsou dodavatelé nebo odběratelé. Detail materiálu otevřete z přehledu karet; obsahuje zásobu, pohyby a původ FIFO vrstev. Administrátor může nastavit minimum po materiálu a skladu. Deaktivovat lze jen kartu s nulovou zásobou; její historie zůstává.

## Příjem, výdej a převod

Jednu dodávku od jednoho dodavatele zapište na jednu příjemku. Datum, dodavatel a nepovinné číslo objednávky jsou společné. Tlačítkem **Přidat položku** nebo **+ 10 řádků** přidejte další druhy zboží. Pro každý řádek vyberte díl, umístění, množství a cenu za MJ bez DPH. Prázdné řádky se vynechají. V náhledu ověřte celou dodávku a klikněte na **Uložit**. Při chybě opravte označený řádek, žádná část dodávky se neuloží. Na výdejce a převodce hledání dílu funguje i v řádku přidaném tlačítkem Přidat položku. Do pole Číslo dílu napište část čísla nebo názvu. Například „lozisko“ najde i „Ložisko“. Ze zobrazených výsledků vyberte díl kliknutím nebo šipkami a klávesou Enter. Zkontrolujte název a umístění. Pokud nic nenajdete, zkuste kratší text a ověřte, že karta existuje a je aktivní. V prázdném skladu nejdříve založte kartu, umístění a partnera.

Číslo dílu je kód skladové karty. V příjemce a výdejce zadejte přesné číslo dílu nebo vyberte název ze seznamu. Druhý údaj se doplní automaticky. Tlačítka Náhled příjemky a Náhled cen FIFO nic neukládají. Výdej z více příjmů se v náhledu, historii i PDF rozepíše podle původních cen. Například 5 ks po 100 Kč a 5 ks po 120 Kč dá celkem 1 100 Kč bez DPH. Po kontrole klikněte na Uložit.

Vyberte datum a partnera. Do řádků zadejte materiál, umístění a množství. U příjmu doplňte pořizovací cenu za jednotku bez DPH; nula je přípustná. Používejte nejvýše tři desetinná místa, čárku nebo tečku. Na výdejce další řádky přidává tlačítko Přidat položku. Nepoužité řádky zůstanou prázdné.

Doklad se uloží celý, nebo vůbec. Výdej nesmí způsobit zápornou zásobu ani v historii. Cena výdeje se určuje FIFO za celý sklad, fyzické množství se kontroluje v konkrétním umístění. Převodka má vlastní číslo T a více řádků; zachovává původní data, ceny a oddělené vrstvy. Přesun mezi policemi nemění hodnotu skladu.

Potvrzené doklady nelze přímo přepisovat. Administrátor v historii vybere Stornovat, zvolí den a zadá povinný důvod. Vznikne opačný pohyb a samostatný protokol S. Po stornu lze v historii vytvořit opravný P/V doklad s vazbou na původní doklad a důvodem opravy. Storno příjmu nebo převodu neprojde, pokud potřebné původní vrstvy již byly spotřebovány. U storna výdeje se vrací původní vrstvy.

## Inventura

Vyberte sklad a termín, stiskněte Připravit soupis. Zadejte skutečná množství a u přebytků pořizovací cenu. Soupis zahrnuje všechny evidované zásoby skladu; další nalezený materiál doplňte do dalších řádků. Potvrďte úplnost soupisu. Potvrzení provádí administrátor. Manko se ocení FIFO. Inventura má číslo I a vlastní PDF. Po inventuře pokračuje běžný provoz. Zpětný pohyb před dokončenou inventurou je zakázán.

Běžnou inventuru lze provést kdykoli během roku. Pro roční inventuru se rok předvyplní podle termínu; mimo roční inventuru jej ponechte prázdný. Pro roční uzávěrku lze inventuru provést od září uzavíraného roku do konce února následujícího roku. Zadaný termín se zachová. U počítání po konci roku se rozdíl promítne k 31. prosinci a přepočtou se mezitímní pohyby. Pokud by vznikla záporná historie, potvrzení se odmítne.

## Historie a sestavy

Historie dokladů nabízí PDF A4, souhrnné protokoly T/I/S/U a starší stránky. Stav k datu ukazuje fyzická množství po umístění a hodnotu po skladu/materiálu. Hodnota jednotlivé police se nevykazuje. Sestavy se tisknou jako PDF.

Statistiky filtrují sklad, materiál a období, seskupují den/měsíc/rok. Obsahují TOP 10 množství, četnost a hodnotu, detail materiálu, historii hodnoty, nákupní ceny, ABC 80/95/100, ležáky a partnery. Doba ležáku je nastavitelná. Nákupní doporučení je informativní rozdíl minima a stavu. Interní převody a inventurní manka nejsou spotřebou. Grafy lze uložit do PNG, sestavy do Excelu/PDF. Peněžní výpočty probíhají celočíselně; převod na čísla grafu slouží pouze vykreslení.

## Uložení a chyby

Každý formulář ukládá vlastní operaci. Potvrzení o uložení se zobrazí po dokončení. Při chybě opravte údaje a odešlete znovu. Pokud zpráva říká, že doklad byl uložen, ale následná záloha selhala, doklad neopakujte a informujte administrátora. Vlastní heslo změňte v Moje heslo; po změně se znovu přihlaste.

## Jak zjistit množství stejného dílu

1. Otevřete **Stav skladu k datu**. Vyberte den a do pole **Číslo dílu nebo název** napište část kódu nebo názvu. Můžete psát bez diakritiky.
2. Podle potřeby vyberte sklad, regál a polici. Klikněte na **Zobrazit**.
3. V tabulce **Celkem podle dílu** má každý kód vlastní součet. Stejný název může mít více kódů. Množství celkem se sčítá zvlášť za každou měrnou jednotku.
4. V rozpisu najdete konkrétní umístění. Částka u vybraného dílu zahrnuje celý příslušný sklad, i když vyberete jen jednu polici.
5. **Zrušit filtr** zobrazí všechny zásoby ke zvolenému dni.

## Dostupnost, minima a historie

- Při výdeji vyberte díl a umístění. Uvidíte stav ke dni výdeje na místě i celkem. Další řádek se stejným dílem na stejném místě zohlední dříve vyplněné množství. Při uložení se zásoby ověří znovu.
- Detail materiálu ukazuje součet přes všechny sklady a pod ním jednotlivá umístění.
- Přehled v části **Pod minimem** zobrazuje zásobu, nastavené minimum a chybějící množství za sklad. Minimum může nastavit správce ve Skladových kartách.
- V **Historii dokladů** zkombinujte kód či název dílu, část čísla dokladu a dny Od a Do včetně. Otevře se celý odpovídající doklad.
- Ve **Stavu skladu k datu** potvrďte filtry tlačítkem **Zobrazit**. Vyberte **Export Excel** nebo **Export PDF**. Soubor obsahuje zobrazený výběr. Hodnota FIFO se počítá za celý sklad a vybraný díl.

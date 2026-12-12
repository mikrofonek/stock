# SKLAD – uživatelská příručka 0.9

Stav vydání: vývojová sestava při ověřování RC. Aktuální výsledky a blokace jsou v QA-REPORT.md. Pro skutečná data používejte CLEAN; DEMO má vlastní datový adresář.

Spusťte aplikaci SKLAD. Prohlížeč otevře místní adresu 127.0.0.1:8765. Aplikace běží offline, v češtině, částky jsou v CZK bez DPH. Okno serveru/aplikaci ponechte spuštěné. Denní/noční režim přepnete v záhlaví.

## První použití a přihlášení

CLEAN neobsahuje účty ani materiál. Zadejte jméno administrátora a vlastní heslo nejméně 8 znaků, potom se přihlaste. Alternativou je import šifrované zálohy původní instalace. DEMO obsahuje výhradně zkušební data Zetor; přístupy jsou v samostatném README-DEMO.md dodávaném s DEMO.

## Karty, sklady a partneři

Založte skladové karty s jednoznačným kódem a měrnou jednotkou. V sekci Sklady zadejte sklad, regál a polici. Partneři jsou dodavatelé nebo odběratelé. Detail materiálu otevřete z přehledu karet; obsahuje zásobu, pohyby a původ FIFO vrstev. Administrátor může nastavit minimum po materiálu a skladu. Deaktivovat lze jen kartu s nulovou zásobou; její historie zůstává.

## Příjem, výdej a převod

Vyberte datum a partnera. Do řádků zadejte materiál, umístění a množství. U příjmu doplňte pořizovací cenu za jednotku bez DPH; nula je přípustná. Používejte nejvýše tři desetinná místa, čárku nebo tečku. Další řádky přidává tlačítko Přidat položku. Nepoužité řádky zůstanou prázdné.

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

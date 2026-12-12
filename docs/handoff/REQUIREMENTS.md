# Schválené zadání a předání (12.12.2026)
Výchozí stav: 0.9-dev DEMO, nikoli RC. Cíl: kompletní 0.9 RC před 1.0. Jeden sdílený PC, více jmenovitých skladníků a administrátor, 100–1000 karet náhradních dílů, více skladů, regály/police, čeština, CZK bez DPH, offline. Zachovat schválené dlaždice, SVG logo a ikony, denní/noční režim, velké ovládání pro seniora. Testovací data Zetor.

## Rozhodnutí Q-01 až Q-26
01 Přebytek: skladník zadá pořizovací cenu.
02 Manko: FIFO.
03 Zpětný pohyb před dokončenou inventurou zakázán.
04 Uzavřený rok nelze znovu otevřít.
05 Před uzávěrkou povinná inventura všech skladů.
06 Povinný důvod storna.
07 Storno pouze administrátor.
08 Potvrzení inventury pouze administrátor.
09 Uzávěrka pouze administrátor.
10 Deaktivace karty s nulovou zásobou ano, historie zachována.
11 Deaktivace karty s nenulovou zásobou ne.
12 Storno výdejky obnoví původní FIFO vrstvu s kontrolou navazujících pohybů.
13 Storno má vlastní číselnou řadu.
14 Flask + Waitress.
15 SQLite.
16 Lokální Chart.js.
17 Automatické databázové migrace.
18 Import zálohy do 5 GB (nikoli 1 GB).
19 Produkční data mimo instalační adresář.
20 Data zachovat při odinstalování.
21 DEMO a CLEAN samostatně.
22 Windows 10 a 11.
23 macOS Apple Silicon.
24 macOS Intel.
25 Instalace bez samostatného Pythonu.
26 GitHub Actions schváleny.
Číslování: P/V/T/I/S/U-2027-00001, samostatné roční řady od 00001.

## FIFO-01 až FIFO-13
01 původní datum příjmu; 02 původní cena; 03 samostatné vrstvy při převodu; 04 FIFO za sklad; 05 nikoli za polici; 06 přepočet následných pohybů v otevřeném období; 07 zákaz záporné historické zásoby; 08 zachování vrstev při uzávěrce; 09 uzamčení období; 10 dohledatelnost původní příjemky; 11 potvrzené doklady neupravovat přímo, pouze řízené storno/oprava; 12 přecenění následných výdejek v otevřeném období; 13 množství po umístění, hodnota pouze sklad/materiál (nikoli police). Tím je stará otevřená otázka v FIFO_SPECIFICATION vyřešena.

## Matice rozsahu (výchozí stav: ověřit jednotlivě, neprohlašovat za hotové)

| ID | Požadavek | Stav | Důkaz |
|---|---|---|---|
| REQ-01 | FIFO všech 13 pravidel | Ověřit | — |
| REQ-02 | Příjemky bez pevného limitu řádků | Ověřit | — |
| REQ-03 | Výdejky bez pevného limitu řádků | Ověřit | — |
| REQ-04 | Samostatné číslované vícepoložkové převodky | Ověřit | — |
| REQ-05 | Hromadné inventury | Ověřit | — |
| REQ-06 | Inventurní PDF protokoly | Ověřit | — |
| REQ-07 | Vypořádání inventurních rozdílů | Ověřit | — |
| REQ-08 | Roční uzávěrky | Ověřit | — |
| REQ-09 | Závěrečné sestavy | Ověřit | — |
| REQ-10 | Povinná inventura před uzávěrkou | Ověřit | — |
| REQ-11 | Storna a opravné doklady | Ověřit | — |
| REQ-12 | Dohledatelnost původních dokladů | Ověřit | — |
| REQ-13 | Excel import karet | Ověřit | — |
| REQ-14 | Excel import počátečních zásob | Ověřit | — |
| REQ-15 | Excel import příjemek a výdejek | Ověřit | — |
| REQ-16 | Excel náhled a validace | Ověřit | — |
| REQ-17 | Kompletní Excel export | Ověřit | — |
| REQ-18 | Samostatné A4 PDF doklady | Ověřit | — |
| REQ-19 | Logo a jednotné sestavy | Ověřit | — |
| REQ-20 | Správa uživatelů | Ověřit | — |
| REQ-21 | Aktivace a deaktivace účtů | Ověřit | — |
| REQ-22 | Role a hesla | Ověřit | — |
| REQ-23 | Vynucená změna hesla | Ověřit | — |
| REQ-24 | Auditní přehled | Ověřit | — |
| REQ-25 | Ruční a automatické zálohy | Ověřit | — |
| REQ-26 | Retence záloh | Ověřit | — |
| REQ-27 | Integrita záloh | Ověřit | — |
| REQ-28 | Obnova do čisté instalace | Ověřit | — |
| REQ-29 | Šifrované přenosné zálohy | Ověřit | — |
| REQ-30 | Import záloh do 5 GB | Ověřit | — |
| REQ-31 | Migrace kompatibilních starších databází | Ověřit | — |
| REQ-32 | Průvodce prvním spuštěním | Ověřit | — |
| REQ-33 | Prázdná nebo demo databáze | Ověřit | — |
| REQ-34 | Grafy příjmů a výdejů | Ověřit | — |
| REQ-35 | TOP 10 materiálů | Ověřit | — |
| REQ-36 | Historická hodnota zásob | Ověřit | — |
| REQ-37 | Detail materiálu a pohybů | Ověřit | — |
| REQ-38 | Vývoj nákupních cen | Ověřit | — |
| REQ-39 | Nepohyblivé zásoby | Ověřit | — |
| REQ-40 | ABC analýza | Ověřit | — |
| REQ-41 | Minimální zásoby | Ověřit | — |
| REQ-42 | Doporučení k nákupu | Ověřit | — |
| REQ-43 | Statistiky dodavatelů a odběratelů | Ověřit | — |
| REQ-44 | Export grafů a statistik | Ověřit | — |
| REQ-45 | Uživatelská příručka | Ověřit | — |
| REQ-46 | Administrátorská příručka | Ověřit | — |
| REQ-47 | Technická dokumentace | Ověřit | — |
| REQ-48 | Databázový model | Ověřit | — |
| REQ-49 | Dokumentace v aplikaci | Ověřit | — |
| REQ-50 | PyCharm projekt | Ověřit | — |
| REQ-51 | Windows instalátor | Ověřit | — |
| REQ-52 | macOS spuštění | Ověřit | — |
| REQ-53 | Modularizace služeb | Ověřit | — |
| REQ-54 | Migrace schématu | Ověřit | — |
| REQ-55 | Produkční webový server | Ověřit | — |
| REQ-56 | Bezpečnostní revize | Ověřit | — |

## Doplňující akceptační detaily
- Doklady: dynamické řádky, hledání kódu/názvu, historie, PDF, atomické uložení a storno, historické stavy k datu.
- Inventura celého skladu: soupis, skutečné množství, rozdíly, cena přebytku, schválení, uzamčení, Excel/PDF.
- Uzávěrka: kontrola všech inventur, integrity, bezpečnostní záloha, konečné množství/hodnota, PDF.
- Účty: vlastní změna hesla, reset, minimum 8 znaků, dočasné heslo s vynucenou změnou, deaktivace místo mazání, audit, potvrzení uložení. Staré README uvádí 10 znaků; novější schválené minimum je 8.
- Excel: šablony, náhled, validace, atomický import a chybový protokol. Import/export karet, počátečních zásob, P/V/T, partnerů, skladů/umístění, inventurních soupisů. Export historie, FIFO vrstev, statistik.
- Statistiky: filtry sklad/materiál/období, den/měsíc/rok, TOP 10 množství/četnost/hodnota, drilldown, ABC 80/95/100, ležáky, minimum po materiálu/skladu, informativní nákupní doporučení, ceny a partneři, Excel/PDF. Spotřeba bez interních převodů a inventurních mank, hodnoty FIFO.
- Zálohy: hodinové, retence 30 dní, ruční/USB, integrita, šifrovaný přenos všech dat a účtů, kompatibilní migrace, obnova adminem a v čisté instalaci, před obnovou záloha, rollback při chybě. 5 GB zpracovávat po částech, kontrolovat místo a zobrazovat průběh; nepoužívat celosouborové načtení do RAM.

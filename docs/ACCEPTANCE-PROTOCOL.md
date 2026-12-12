# Vlastnický akceptační protokol SKLAD 0.9

Stav: **NOT RUN – čeká na vlastníka**. Tento dokument je připravený scénář; neprohlašuje uživatelskou akceptaci za provedenou. Automatizované výsledky jsou samostatně v QA-REPORT.md. Použijte samostatnou čistou testovací instalaci, nikoli provozní databázi.

Datum: __________  Vlastník: __________  Systém/verze: __________

Balíček a SHA-256 z release/manifest.json: __________

## Průchod aplikací

| Krok | Postup a očekávaný výsledek | PASS / FAIL, poznámka |
|---|---|---|
| 1 | Nainstalovat CLEAN bez samostatného Pythonu. Založit vlastní administrátorský účet. Nejsou přítomny demo karty ani výchozí heslo. | |
| 2 | Vyzkoušet denní a noční režim, navigaci, velikost ovládání, logo a ikony proti schválenému návrhu. | |
| 3 | Založit kartu UAT-001, MJ ks, sklady A/B, umístění A/01, A/02 a B/01, dodavatele a odběratele. | |
| 4 | V dosud otevřeném minulém roce přijmout 10 ks po 100 Kč do A/01 a následující den 10 ks po 200 Kč do A/02. Sklad A: 20 ks / 3 000 Kč. | |
| 5 | Další den vydat 5 ks z A/02. Náklad výdeje je 500 Kč podle společného FIFO skladu; fyzicky A/01 = 10 ks, A/02 = 5 ks. Zásoba A: 15 ks / 2 500 Kč. | |
| 6 | Další den převést 3 ks z A/01 do B/01. Vlastní doklad T, A: 12 ks / 2 200 Kč, B: 3 ks / 300 Kč. Dohledat původní příjemku a cenu 100 Kč. | |
| 7 | Jako administrátor stornovat výdej z kroku 5 k následujícímu dni s důvodem. Vlastní doklad S, původní výdej zůstává dohledatelný. A: 17 ks / 2 700 Kč; B zůstává 3 ks / 300 Kč. | |
| 8 | Stanovit prosincový termín inventury stejného minulého roku. A/01 spočítat 6 ks a A/02 10 ks. Potvrdit manko 1 ks; A: 16 ks / 2 600 Kč. Potvrdit také inventuru B s 3 ks. Zkontrolovat soupis, rozdíly a PDF. | |
| 9 | Uzavřít tento minulý rok. Konečný stav všech skladů: 19 ks / 2 900 Kč. Zkontrolovat U, PDF a původ FIFO. Pokus o pohyb do uzavřeného roku musí být odmítnut. | |
| 10 | Založit skladníka, vynutit změnu hesla a zkontrolovat omezení administrátorských operací. Deaktivovat jej a ověřit odmítnuté přihlášení i zachovanou historii. | |
| 11 | Stáhnout šablony Excelu, zobrazit náhled importu bez uložení a potvrdit správný soubor. Chybný poslední řádek musí odmítnout celý import. Otevřít kompletní export a PDF. | |
| 12 | Vyzkoušet statistiky, filtry, drilldown karty, grafy a PNG/Excel/PDF exporty. Převody ani inventurní manka se nepočítají do spotřeby. | |
| 13 | Exportovat šifrovanou zálohu. V jiné čisté testovací instalaci ověřit odmítnutí špatného hesla a úspěšnou obnovu správným heslem včetně účtů a historie. | |
| 14 | Ukončit a odinstalovat program. Nainstalovat stejnou variantu znovu: testovací data a účty zůstaly zachované. | |
| 15 | Samostatně spustit DEMO: oddělené úložiště, 102 demonstračních karet. Změny v DEMO neovlivní CLEAN. | |

## Rozhodnutí vlastníka

Přijato / vráceno k opravě: __________

Zjištěné vady a jejich závažnost: __________

Podpis / výslovné potvrzení: __________

Windows 10 a Windows 11 vyžadují vlastní skutečný provozní protokol na každém systému. Tento formulář ani úspěšný Windows Server CI je nenahrazují. Nezávislý penetrační audit se dokládá samostatným protokolem auditora. Konečné RC lze schválit až po splnění celého docs/handoff/ACCEPTANCE.md.

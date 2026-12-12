# Backlog SKLAD 0.9 – stav po implementaci 12. 12. 2026

Implementační důkazy a výsledky jsou v docs/COVERAGE.md a docs/QA-REPORT.md. Historické otevřené otázky se neobnovují; platí handoff a upřesnění vlastníka v DECISION_LOG.md.

## Implementováno, průběžně ověřováno

- FIFO za sklad, fyzická množství po umístění, zachování původu a cen při převodu i stornu; přepočet otevřených výdejů a blokace záporné historie.
- Samostatné vícepoložkové T, celé skladové I, vypořádání rozdílů, uzávěrky U s povinnými inventurami a zachováním vrstev.
- Dynamické P/V/T řádky, hledání materiálu, PDF A4, historie, S s důvodem, propojené opravné P/V a audit.
- Šablony a náhled Excelu, validace ZIP a vzorců, atomický import karet/partnerů/umístění/počátků/PVT/inventur; export historie, vrstev, statistik a soupisů.
- Ruční a hodinové ověřené zálohy, retence 30 dní, šifrovaný přenos do 5 GB, kontrola místa/průběh, předobnovovací kopie, rollback a recovery žurnál.
- Účty, role, reset a vynucená změna hesla, deaktivace bez mazání historie, ochrana posledního administrátora.
- Lokální Chart.js, grafy a analýzy, minima a informativní nákupní doporučení, ležáky, ABC, ceny, partneři, Excel/PDF/PNG.
- Flask/Waitress, modularizace služeb, migrace, dokumentace v aplikaci, uživatelská/admin/technická příručka a databázový model.
- Skutečné DEMO/CLEAN PyCharm ZIP a macOS ARM64 aplikace/DMG, zdroje a CI pro Windows/Intel, dokumentační a QA archivy.

## Povinné otevřené akceptační položky

- Spustit GitHub Actions po připojení účtu k poskytnutému repozitáři mikrofonek/stock; do té doby CI není PASS.
- Skutečně sestavit a ověřit Windows Setup EXE a macOS Intel DMG na nativních runnerech. Místní ARM sestavení je nenahrazuje.
- Nativní provozní test Windows 10 a Windows 11; vlastník zatím nemá tyto systémy k dispozici. Windows Server CI není náhradou.
- Úspěšné GUI testy Firefoxu; lokální browser selhává při inicializaci sandboxu. Chromium/WebKit mají samostatný protokol.
- Nezávislý penetrační audit. Vlastní bezpečnostní regrese je provedena, nezávislý audit nikoli.
- Vlastnická uživatelská akceptace a závěrečné schválení všech 56 požadavků podle Definition of Done.

Dokud tyto položky nejsou doložené, projekt se neoznačuje jako hotové RC. Tato část backlogu se nesmí odškrtnout bez skutečného výsledku.

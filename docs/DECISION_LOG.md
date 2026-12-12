# Schválená rozhodnutí

Závazná rozhodnutí Q-01 až Q-26 a FIFO-01 až FIFO-13 jsou v `handoff/REQUIREMENTS.md`; tento soubor je nemění. Přednost má předání z 12. 12. 2026 před historickými specifikacemi.

Vlastník v tomto vývojovém chatu 12. 12. 2026 upřesnil:

- Storno vytváří opačný pohyb ke zvolenému dni storna, zachovává původní FIFO vrstvy a kontroluje navazující pohyby. Potvrzený původní doklad se nepřepisuje.
- Inventura má zadaný termín a provoz po ní pokračuje. Nemusí proběhnout 31. prosince a následné pohyby ji nezneplatňují.
- Pro roční inventuru schválil zákonné okno čtyři měsíce před / dva měsíce po rozvahovém dni a přepočet mezitímních pohybů k uzávěrce. UI zůstává jednoduché: termín inventury a příslušný rok.

Zdroj časového okna: zákon č. 563/1991 Sb., § 30 odst. 4 a 6, aktuální informativní znění e-Sbírky ověřené 12. 12. 2026: https://e-sbirka.gov.cz/sb/1991/563?zalozka=text . Inventurní rozdíl z počítání po konci roku se promítá k 31. 12. kontrolovaného roku; skutečný termín počítání je zachován v protokolu. Při záporné historické zásobě potvrzení neprojde.

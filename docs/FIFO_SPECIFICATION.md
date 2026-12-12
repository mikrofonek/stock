# FIFO – závazná pravidla a implementace

Přednost má schválení 12. 12. 2026 v handoff/REQUIREMENTS.md. Dřívější otázka hodnoty polic je vyřešena FIFO-13: hodnota se ukazuje pouze za materiál/sklad, nikdy za polici. Vnitřní alokace hodnoty na umístění ve výsledku replay slouží pouze sestavení celkové hodnoty; není identitou fyzické vrstvy.

| Pravidlo | Implementace / kontrola |
|---|---|
| FIFO-01 původní datum | Origin tuple (day, doc, line), předává se i při převodu/stornu |
| FIFO-02 původní cena | Integer price zůstává ve všech původních částech |
| FIFO-03 samostatné vrstvy | Převod nese seznam jednotlivých původních částí |
| FIFO-04 FIFO za sklad | Pool podle item + warehouse |
| FIFO-05 nikoli za polici | Fyzický stav samostatný; finanční pool společný |
| FIFO-06 přepočet následných pohybů | Chronologický replay celé historie při potvrzení |
| FIFO-07 zákaz záporné historie | Každý výdej kontroluje fyzický stav k danému okamžiku |
| FIFO-08 vrstvy při uzávěrce | closing_layers + zachování veškerých zdrojových dokladů |
| FIFO-09 uzamčení období | check_day proti closures; není funkce pro znovuotevření |
| FIFO-10 dohledatelnost příjemky | Origin doc/line v auditu, detail materiálu, Excel |
| FIFO-11 jen řízené opravy | Potvrzený ledger se nepřepisuje, S a navazující corrections |
| FIFO-12 přecenění otevřených výdejů | Náklady se vždy odvozují z aktuální platné historie |
| FIFO-13 množství police / hodnota skladu | Stav a export mají oddělené fyzické a finanční tabulky |

Regrese: tests/test_fifo.py, test_fifo04.py, test_ledger.py, test_features.py, test_analytics.py a souběh test_concurrency.py. Uzávěrka a inventura po konci roku mají vlastní testy. Nové upřesnění storna k vybranému dni a běžného termínu inventury je zaznamenané v DECISION_LOG.md.

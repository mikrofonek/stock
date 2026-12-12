# Databázový model SKLAD

SQLite, cizí klíče zapnuté pro každé spojení, PRAGMA user_version=3. Základní předaný ledger zůstal zachován; nové schválené funkce mají aditivní vazební tabulky.

| Tabulka | Klíč a význam |
|---|---|
| users | id; jedinečné jméno, sůl, hash PBKDF2, admin/worker |
| user_state | user → users; active, must_change |
| items | id; jedinečný code, name, unit |
| item_state | item → items; aktivace bez mazání historie |
| locations | id; unikátní warehouse/rack/shelf |
| partners | id; unikátní jméno + D/O |
| docs | id; unikátní num, P/V, day, partner, autor |
| lines | id; doc, item, location, qty > 0, price ≥ 0 |
| transfers | out_line → lines, in_line → lines, jedinečný pár |
| operations | id; unikátní číslo T/I/S/U, den, autor, sklad/rok/důvod |
| operation_docs | operation → operations, doc → docs; interní neměnné řádky protokolu |
| inventories | historické i aktuální potvrzené inventurní řádky a cutoff |
| counts | operation/item/location; fyzický soupis, evidence, skutečnost, cena přebytku |
| cancellations | operation → S, source_doc → původní doklad, jedinečné storno |
| returned_issues | příjmový řádek storna → původní výdejový řádek |
| returned_receipts | výdejový řádek storna → původní příjmový řádek / vrstva převodu |
| corrections | původní stornovaný doklad → nový opravný P/V, důvod |
| closures | year; nezrušitelná uzávěrka, datum a autor |
| closing_stock | operation/item/warehouse; konečné množství a hodnota |
| closing_layers | operation, item/warehouse, původní den/doklad/řádek, zbytek a cena |
| minimums | item/warehouse; minimální množství |
| admin_audit | id; actor, action, created |

Množství a cena jsou INT v tisícinách, hodnota v miliontinách Kč. Rozdíly a součty se počítají celočíselně; cizí klíče chrání historii. Umístění neobsahuje pořizovací hodnotu: finanční FIFO je společné za sklad a materiál, množství po umístění je samostatné.

```mermaid
erDiagram
    users ||--o{ docs : author
    users ||--o| user_state : status
    docs ||--|{ lines : rows
    items ||--o{ lines : material
    locations ||--o{ lines : physical
    partners ||--o{ docs : partner
    operations ||--o{ operation_docs : ledger
    docs ||--o| operation_docs : protocol
    operations ||--o{ counts : inventory
    operations ||--o{ cancellations : reversal
    docs ||--o| corrections : correction
    operations ||--o{ closing_stock : closing
    operations ||--o{ closing_layers : origins
    items ||--o{ minimums : minimum
```

Indexy: docs(day,id), lines(doc,id), lines(item,doc), lines(location,doc), inventories(doc), operations(day,id). Unikátní klíče a primární klíče přidávají další indexy.

Zůstatky se standardně neukládají jako měnitelné číslo v kartě. Odvozují se chronologickým replay všech potvrzených pohybů; uzávěrka uchovává navíc auditovatelný snímek. Tím zpětný pohyb přepočítá následné otevřené výdeje a současně ověří každý historický fyzický stav.

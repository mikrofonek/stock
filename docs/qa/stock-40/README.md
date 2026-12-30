# Stav skladu k datu · 30. 12. 2026

V [přehledu na počítači](admin-1440-lines.png) se množství, jednotková cena a celková hodnota čtou na jednom řádku. Zobrazení je určeno pro kontrolu stavu. Úpravy dokladů se zde neprovádějí.

| Oblast | Body z 5 | Pozorování |
|---|---:|---|
| Rozložení | 5 | Stejných sedm sloupců jako u příjmu |
| Čitelnost | 5 | Čísla jsou zarovnána doprava, celková cena zvýrazněná |
| Orientace | 4 | Více umístění prodlouží řádek, každé má vlastní množství |
| Ceny | 4 | Průměr je na tři místa, hodnota FIFO na dvě. Po výběru police je dostupná samostatná hodnota celého skladu |
| Mobilní rozložení | 3 | Mezi [kódem](skladnik-390-lines.png) a [cenami](skladnik-390-prices.png) je nutné posouvat tabulku |

Průměr 4,2 z 5. Na telefonu při posunu k cenám zmizí kód. Při dalším ověření lze v static/style.css vyzkoušet ukotvení kódu a porovnat prostor pro částky na 390 px.

V Chromiu obě role při 1440 × 900 a 390 × 844. [24 snímků](data.json) bez chyby konzole. Ověřeno pořadí sloupců, přístup k cenám a rozbalení hodnoty za sklad. Fyzický telefon nebyl testován.

Regrese 106 ze 106 testů prošla. Samostatně znovu prošel rozšířený test vážené ceny dvou různých příjmů ke dvěma datům, filtrování police a zachování rozsahu FIFO. Formáty exportů zůstaly beze změny.

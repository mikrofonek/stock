# Pokyny pro Codex
Nejdříve přečti README, docs/SPECIFIKACE.md a BACKLOG.md. Zachovej české UI, offline provoz a jednoduchost. Nepoužívej float pro peníze ani množství. Každý skladový doklad musí být atomický; nikdy nepovol zápornou zásobu ani v historii. Před změnou FIFO přidej regresní testy. Neměň schéma bez migrace a zálohy. Neoznačuj neimplementované funkce za hotové. Nepřidávej výchozí heslo. Server nesmí být dostupný mimo localhost. Před produkcí ověř všechny P0 položky.

Závazně: neměnit business pravidla, architekturu, datový model ani schválený design bez explicitního souhlasu vlastníka. Nejasnosti evidovat a předložit ke schválení. FIFO-01 až FIFO-12 a rozsah 0.4 schváleny 11.12.2026; viz docs/FIFO_SPECIFICATION.md. Testy vykazovat podle skutečného výsledku.

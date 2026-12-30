---
name: design-audit
description: Používej při návrhu, tvorbě, úpravě a kontrole uživatelského rozhraní SKLAD. Hodnoť UX, přístupnost a práci v prohlížeči na desktopu i mobilu.
---

# UX/UI audit SKLAD

Odpovídej česky. SKLAD je offline evidence zásob pro skladníka a administrátora. Python a Flask generují HTML, CSS a JavaScript jsou v adresáři static. SQLite uchovává účetní doklady a zásoby oceněné FIFO.

## Bezpečný postup

1. Přečti AGENTS.md a schválené požadavky. Použij také webapp-testing, zjisti výchozí stav a poslední audit. Kód aplikace měň až po výslovném schválení vlastníka. Nepřepisuj existující důkazy.
2. Prohlížej skutečné rozhraní v prohlížeči. Pokud prohlížeč není dostupný, řekni to, požádej o screenshoty desktopu i mobilu a odlož vizuální hodnocení. Ze statického kódu nevyvozuj výsledky interakcí.
3. Použij nové izolované SKLAD_DATA_DIR, testovací data a tests/support.py LocalServer(app.web) pouze na localhostu. Prohlížeč i vlastní server po testu zavři. Nepoužívej provozní data, hesla ani živé relace.
4. V Playwrightu projdi obě role na desktopu a mobilu, například 1440 × 900 a 390 × 844. Rozliš emulaci a fyzické zařízení. Ověř přihlášení, navigaci, hledání dílu, stav k datu, výdej více dílů, příjem správcem, historii, inventuru a správu účtů. Respektuj omezení rolí. Vyzkoušej chybné vstupy, prázdné výsledky a klávesnici.
5. Ulož snímky první obrazovky i stavů při práci, ověř posouvání, čitelnost cen a jednotek, viditelnost akcí, zaměření klávesnicí, dotyková tlačítka a chyby konzole. Odděl prototyp od běžící aplikace.

## Výstup

Použij profil saas-dashboard a references/rubric.md. Uveď stručný verdikt, 5 až 7 oblastí hodnocených celými body od 1 do 5 a aritmetický průměr na jedno desetinné místo. Pět znamená výbornou použitelnost, jedna zásadní překážku. Zveřejni jen doložené výsledky a omezení kontroly.

Seřaď návrhy podle dopadu na práci. U každého popiš problém, scénář, důkaz, řešení, dotčený soubor a postup ověření. Začni nejvýše třemi prioritami. Při další kontrole opakuj stejné scénáře a rozměry. Porovnej skóre jen při shodné metodě, označ vyřešené, zlepšené, otevřené a zhoršené nálezy.

Projektová úprava původního [design-audit](https://github.com/Kappaemme-git/codex-design-audit-skill/tree/e930352db79d377c0d47ecea4c4b520c5ae0d0ff/design-audit). Licence MIT je v LICENSE.
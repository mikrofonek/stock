---
name: webapp-testing
description: Testování místních webových aplikací pomocí Pythonu a Playwrightu. Použij pro E2E, regresi rozhraní, scénáře rolí, snímky obrazovky, chyby konzole a mobilní zobrazení.
license: Complete terms in LICENSE.txt
---

# Testování webových aplikací

Projektová úprava SKLAD ze dne 28. 12. 2026. Zdroj [Anthropic webapp-testing](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/webapp-testing). Licence Apache 2.0 je v LICENSE.txt. Upraven popis a postup pro místní testování.

## Postup pro každý projekt

1. Odpovídej česky. Zkontroluj pokyny projektu, technologii, role a existující testy. Zaznamenej výchozí stav. Pro samotný audit neupravuj aplikaci bez souhlasu.
2. Použij izolovanou databázi, syntetické účty a server pouze na localhostu. Nikdy nezapisuj do živé instance. Upřednostni testovací server projektu. Přiložený with_server.py přijímá příkaz pro shell, používej jen předem zkontrolované místní příkazy. Příklady obsahují zástupné URL a cesty.
3. V Playwrightu otevři skutečné stránky, ověř jejich načtení a vybírej prvky podle vykreslených rolí, popisků a formulářů. Vyzkoušej desktop a mobilní šířku, oprávnění, běžné operace, neplatná data a výsledek po obnovení. Zaznamenej chyby konzole a snímky bez tajných nebo osobních údajů. Zavři vlastní prohlížeč a testovací server.
4. Výsledky řaď podle dopadu. U každé chyby uveď roli, prohlížeč, šířku, kroky, očekávání, skutečnost, soubor a návrh opravy. Rozliš PASS, FAIL, BLOCKED a NOT RUN. Chybí-li prohlížeč, požádej o snímky a vizuální test označ za neprovedený. Automatizace nenahrazuje převzetí vlastníkem.

## SKLAD

Z kořene projektu ve Windows nastav SKLAD_DATA_DIR na novou složku pod tmp a spusť .venv\Scripts\python.exe -m unittest discover -s tests -v. Pro jiný projekt vyhledej jeho vlastní příkaz. Pro SKLAD použij tests/support.py a LocalServer s náhodným portem. Projdi tests/test_gui.py, tests/test_next_gui.py, tests/test_search.py a tests/test_user_admin.py. Ověř příjem správcem, výdej, FIFO, stav skladu, inventuru, historii a oprávnění skladníka. Zálohu a migraci ověřuj na kopii. Odděluj prototypy od aplikace a emulaci od testu na fyzickém zařízení.


To test local web applications, write native Python Playwright scripts.

**Helper Scripts Available**:
- `scripts/with_server.py` - Manages server lifecycle (supports multiple servers)

Review helper scripts before running them. Check --help before using a reviewed command-line helper.

## Decision Tree: Choosing Your Approach

```
User task → Is it static HTML?
    ├─ Yes → Read HTML file directly to identify selectors
    │         ├─ Success → Write Playwright script using selectors
    │         └─ Fails/Incomplete → Treat as dynamic (below)
    │
    └─ No (dynamic webapp) → Is the server already running?
        ├─ No → Run: python scripts/with_server.py --help
        │        Then use the helper + write simplified Playwright script
        │
        └─ Yes → Reconnaissance-then-action:
            1. Navigate and wait for networkidle
            2. Take screenshot or inspect DOM
            3. Identify selectors from rendered state
            4. Execute actions with discovered selectors
```

## Example: Using with_server.py

To start a server, run `--help` first, then use the helper:

**Single server:**
```bash
python scripts/with_server.py --server "npm run dev" --port 5173 -- python your_automation.py
```

**Multiple servers (e.g., backend + frontend):**
```bash
python scripts/with_server.py \
  --server "cd backend && python server.py" --port 3000 \
  --server "cd frontend && npm run dev" --port 5173 \
  -- python your_automation.py
```

To create an automation script, include only Playwright logic (servers are managed automatically):
```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True) # Always launch chromium in headless mode
    page = browser.new_page()
    page.goto('http://localhost:5173') # Server already running and ready
    page.wait_for_load_state('networkidle') # CRITICAL: Wait for JS to execute
    # ... your automation logic
    browser.close()
```

## Reconnaissance-Then-Action Pattern

1. **Inspect rendered DOM**:
   ```python
   page.screenshot(path='/tmp/inspect.png', full_page=True)
   content = page.content()
   page.locator('button').all()
   ```

2. **Identify selectors** from inspection results

3. **Execute actions** using discovered selectors

## Common Pitfall

❌ **Don't** inspect the DOM before waiting for `networkidle` on dynamic apps
✅ **Do** wait for `page.wait_for_load_state('networkidle')` before inspection

## Best Practices

- **Prefer reviewed project helpers** - To accomplish a task, consider whether one of the scripts available in `scripts/` can help. These scripts handle common, complex workflows reliably without cluttering the context window. Use `--help` to see usage, then invoke directly. 
- Use `sync_playwright()` for synchronous scripts
- Always close the browser when done
- Use descriptive selectors: `text=`, `role=`, CSS selectors, or IDs
- Add appropriate waits: `page.wait_for_selector()` or `page.wait_for_timeout()`

## Reference Files

- **examples/** - Examples showing common patterns:
  - `element_discovery.py` - Discovering buttons, links, and inputs on a page
  - `static_html_automation.py` - Using file:// URLs for local HTML
  - `console_logging.py` - Capturing console logs during automation
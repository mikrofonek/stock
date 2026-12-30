# SKLAD 0.9.1 CLEAN · 30. 12. 2026

Tabulka A a osobní navigace jsou připravené k uživatelské zkoušce. Hodnocení podle profilu saas-dashboard při stejných scénářích jako v [předchozí kontrole](../menu-37/README.md) stouplo z 2,6 na 4,2 z 5.

| Oblast | Body | Ověření |
|---|---:|---|
| Navigace | 4 | [Horní nabídka skladníka](skladnik-1440-menu.png) a zkratky oddělené podle účtu |
| Mobilní rozložení | 4 | [Přístup k akcím bez rozbalování řádku](admin-390-users.png), zkratky se posouvají vodorovně |
| Vyhledání účtu | 5 | [České řazení](admin-1440-users.png), hledání bez diakritiky a filtry podle stavu |
| Akce a zpětná vazba | 4 | [Dialog s konkrétním jménem](admin-390-password.png), po uložení obecné potvrzení |
| Čitelnost | 4 | Stav i role mají textové označení |

1. Vyřešeno v ui.py a static/desk.js. Dlouhou nabídku nahradily skupiny a špendlíky. Test personal_shortcuts střídá správce a skladníka ve stejném prohlížeči a ověřuje připnutí i odebrání.
2. Vyřešeno v app.py, ui.py a static/desk.js. Nový účet se zadává v dialogu. Kontrola hledání „cerna“, pořadí Horák před Chalupa, přejmenování, zákazu a obnovení účtu prošla.
3. Vyřešeno v static/style.css. U stavu skladu při 390 px přesahovala stránka o 47 px. Posouvá se jen tabulka. [Opakované měření](data.json) v Chromiu při 390 × 844 a 1440 × 900 zaznamenalo u všech 48 snímků nulový přesah stránky. Čtyři chyby konzole při opakování odpovídají HTTP 400 pro záměrně neplatný výdej na /issue-preview.

Regrese prošla ve 106 ze 106 testů včetně Chromium, Firefox a WebKit. FIFO pro 100 000 pohybů trvalo 0,5888 s bez přípravy. Sestavená aplikace Windows x64 na localhostu vrátila HTTP 200. Kopie odpovídala zdroji včetně 208 karet, 208 dokladů, účtů a výsledku FIFO. Nebyla provedena instalace na cílovém počítači, fyzický mobil ani vlastnická akceptace.

Instalátor v release/menu-39 má shodný SHA-256 samostatně i v ZIPu.

`C86CE3971900F69FE15208FB45CDEB607910A13DA32BC528658F6F066C4BCDA4`

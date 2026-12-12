# Rozsah přenosu do veřejného repozitáře

První zveřejnění obsahuje prověřené textové zdroje, příručky a syntetické testovací generátory. Původní databáze, archivy, fotografie návrhu, lokální screenshoty a binární testovací výstupy zůstávají v původním pracovním adresáři; jejich veřejný přenos čeká na výslovné schválení vlastníka po zamítnutí automatickou kontrolou.

Schválené dlaždice, SVG značka, ikony a CSS jsou zachované přímo v ui.py a static/style.css. Originální schválený obrázek je nadále dostupný v lokálním předání docs/handoff/approved-design.png. Chybějící kopie obrázku v GitHubu není schválením nového designu.

CI spuštěné pushem vytváří testovací databáze výhradně z generátorů seed_demo.py a tests/fixture_utils.py. Nahrávání artefaktů je při pushi vypnuté. Ruční volba publish_artifacts je určena až pro explicitně schválené zveřejnění vygenerovaných syntetických artefaktů.

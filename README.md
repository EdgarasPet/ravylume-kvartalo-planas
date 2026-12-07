# RAVYLUME Map Engine

[Atidaryti žemėlapį](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/)

Paprasta peržiūra Edgarui ir tikslaus braižymo darbo sistema asistentui. Žemėlapis priartinamas ir pastumiamas; paskelbti pakeitimai atsinaujina išlaikant kamerą.

**Map Engine 1.0: 10/10 darbo eigos kriterijų įvykdyti — 100 %.** 2026-12-07 patikrinti 111 Python testų, peržiūros būsenų testai, GitHub publikavimas ir gyvas Chrome priartinimas bei kameros išsaugojimas. Engine parengtas nepakeitus nė vieno dabartinio brėžinio baito. [Priėmimo įrodymai](map_engine/work.json) · [Sėkmingas publikavimas](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/47922863966).

## Pradėti darbą

```bash
python -m map_engine.cli status
python -m map_engine.cli find "mažasis kiemas" --limit 5
python -m map_engine.cli context --zone small-courtyard --limit 15
```

[Darbo eiga ir visos komandos](map_engine/WORKFLOW.md) · [Dizaino taisyklės](map_engine/DESIGN-DNA.md) · [Darbo checkpoint](map_engine/work.json) · [Asistento taisyklės](AGENTS.md)

## Vienas geometrijos originalas

`planas/map.svg` yra vienintelis tolesnio braižymo originalas. `map_engine/registry.json` padeda rasti objektus pagal vardus, zonas ir šaltinius, bet nelaiko antros geometrijos kopijos. `public/` generuojamas automatiškai ir neredaguojamas.

Engine turi SVG geometrijos ir transformacijų skaičiavimą, ribotą paiešką, medžiagų katalogą, tikslių figūrų pasiūlymus, draft/diff/check, aiškų pritarimą, atominius pataisymus, audituotą atšaukimą ir darbų atmintį. Paieškos ribos bei šaltinių tikrumas pateikiami atskirai nuo realaus pasaulio patvirtinimo.

## Patikros ir publikavimas

```bash
python -m unittest discover -s tests -p 'test_map_*.py' -v
node tests/map-viewer.test.cjs
python -m map_engine.cli validate
python scripts/build_pages.py
```

GitHub Actions vykdo šias naujo engine patikras prieš publikavimą. Python daliai nereikia papildomų bibliotekų. Naršyklės peržiūra neturi trečiųjų šalių vykdymo priklausomybių.

Geometrijos eiga: draft → diff → patikros → aiškus vartotojo pritarimas → apply → paskelbimas. Rollback atkuria tiksliai patikrintą ankstesnę būseną ir neperrašo vėlesnių neatitinkančių pataisų. Patvirtinimo nuoroda yra operatoriaus liudijimas; tai nėra automatinis vartotojo autentifikavimas.

## Istoriniai šaltiniai

Senas šakninis `index.html`, `pakopos-ir-iejimai-25-etapas.focus.js`, `PARKING-DNA.md`, `MAP-WORK-QUEUE.md`, ankstesni testai ir vietinis atlasas palikti šaltinių auditui bei Git istorijai. Jie nebėra antras redaguojamas ar publikuojamas žemėlapio originalas. Senas svetainės pradžios adresas nukreipia į tą pačią naują peržiūrą.

Engine 1.0 parengtis ir paties kvartalo tikslinimo pažanga yra atskiri dalykai. Engine parengimo metu dabartinė geometrija nekeičiama.

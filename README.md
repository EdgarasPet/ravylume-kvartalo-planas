# RAVYLUME Map Engine

[Atidaryti žemėlapį](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/)

Paprasta peržiūra Edgarui ir tikslaus braižymo darbo sistema asistentui. Žemėlapis priartinamas ir pastumiamas; paskelbti pakeitimai atsinaujina išlaikant kamerą.

## Darbas zonomis

[Atidaryti mažojo kiemo zoną](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#zone=KL-Z001)

Peržiūroje pasirinkite **Zonos → Mažojo kiemo aikštelė**. Galima priartinti
vietą ir parodyti jos tikslų darbo kontūrą. KL-Z001 turi pastovų kodą,
išsaugomas pastatų/gatvės atramas, penkias jungtis, DNR profilį bei atskirai
pažymėtus nepatikrintus projektavimo reikalavimus. Kitos devynios sritys kol
kas yra paieškos langai. [Zonų sutartis ir ribos](map_engine/ZONES.md).

Darbo kontūras paimtas iš dabartinio projektinio piešinio. Jis nėra
kadastrinės ribos ar statybos normų atitikties patvirtinimas. Nauja zonų
sistema pati neperprojektuoja matomos aikštelės.

**Istorinis Map Engine 1.0 priėmimas: 10/10 darbo eigos kriterijų — 100 %.** 2026-12-07 patikrinti 111 Python testų, peržiūros būsenų testai, GitHub publikavimas ir gyvas Chrome priartinimas bei kameros išsaugojimas. Pradinė engine darbo eiga parengta nepakeitus brėžinio; vėliau žemėlapio darbai registruojami atskirai. [Dabartinis checkpoint ir patikros](map_engine/work.json).

## Pradėti darbą

```bash
python -m map_engine.cli status
python -m map_engine.cli find "mažasis kiemas" --limit 5
python -m map_engine.cli zones KL-Z001 --check
python -m map_engine.cli context --zone KL-Z001 --limit 15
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
python -m map_engine.cli zones --check
python scripts/build_pages.py
```

GitHub Actions vykdo šias naujo engine patikras prieš publikavimą. Python daliai nereikia papildomų bibliotekų. Naršyklės peržiūra neturi trečiųjų šalių vykdymo priklausomybių.

Geometrijos eiga: draft → diff → patikros → aiškus vartotojo pritarimas → apply → paskelbimas. Rollback atkuria tiksliai patikrintą ankstesnę būseną ir neperrašo vėlesnių neatitinkančių pataisų. Patvirtinimo nuoroda yra operatoriaus liudijimas; tai nėra automatinis vartotojo autentifikavimas.

## Istoriniai šaltiniai

Senas šakninis `index.html`, `pakopos-ir-iejimai-25-etapas.focus.js`, `PARKING-DNA.md`, `MAP-WORK-QUEUE.md`, ankstesni testai ir vietinis atlasas palikti šaltinių auditui bei Git istorijai. Jie nebėra antras redaguojamas ar publikuojamas žemėlapio originalas. Senas svetainės pradžios adresas nukreipia į tą pačią naują peržiūrą.

Engine darbo eigos parengtis, zonų sistemos etapas ir paties kvartalo tikslinimo pažanga vertinami atskirai.

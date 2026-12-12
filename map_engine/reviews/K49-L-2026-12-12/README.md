# Liepojos kvartalas · K49–K57 ir L

2026-12-12. Vertinimas **9/10 už šio 2D kvartalo vaizdą**. Bendrame vaizde aiškios eismo ir pėsčiųjų juostos. Priartinus matyti vienodas trinkelių ritmas, įspėjamosios juostos abipus dviračių tako ir vejos faktūra vietoje išplaukusio fono. Toliau tikslinčiau slenksčius, paviljono aplinką ir bortų aukščius pagal gatvės lygio nuotraukas. Planas skirtas žaidimo aplinkai.

Galutinio SVG SHA-256 `1f88556093cd02dea86f1bd12498b199b7220a3909a28b2073a6a39d6aec86ab`. Paskelbimo sąlyga yra sėkminga [leidimo patikra](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/workflows/pages.yml), o priėmimo sąlyga – viešo SVG ir šaltinio sutapimas. Originalas lieka vienas, `planas/map.svg`.

[Stotelė](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=54,120,40,25) · [Paskutinė vieta ir pandusas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=2,233,27,15) · [Visas kvartalas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-51,114,208,208&full=1)

## Kas pasikeitė

| Etapas | Patikrinamas rezultatas |
| --- | --- |
| [K49](STOP-PARKING.md) | 13,92 m pėsčiųjų jungtis. Pirmąjį kandidatą atmetėme, nes viena įspėjamoji juosta liko po danga. Pataisius „Chrome“ matomi 49 iš 49 abiejų juostų mėginių kiekvienoje pusėje. 1,50 m kirtimas ir taktiliniai paviršiai yra projektiniai. |
| [K50](VIEW.md) | 208 naršyklėje atpažintos sandūros, 259 borto poros. Pašalinta 27,2 mm siūlė. Nepratęsiame bortų per įvažas. |
| [K51](STOP-PARKING.md) | 15 eilių ir rezervų. Pašalinus iki 14 mm pločio grindinio trikampį vietinių manevrų rezultatas pagerėjo nuo 163 iki 164 iš 164. Tai modelio bandymų skaičius. |
| [K52](BUILDINGS.md) | 10 pastatų, 71 stogo detalė, 12 prijungtų sluoksnių, 2 stogeliai. Pakartotinė galutinio SVG patikra apima 10 pagrindinių ir 8 alternatyvias trasas. |
| [K53–K54](VIEW.md) | Pakeistas vejų, šešėlių ir trinkelių atvaizdavimas. Registras sutikrintas su abiem stogo raštais, įskaitant jų 1,2 × 6 m kartojimą, 4,8° kampą bei spalvas. |
| [K55](../../CITY-RULES.md) | 2 170 sutampančių atkarpų tarp 157 objektų. Pakeitimo bandyme judėjo tako ir vejos kontūrai bei abi borto linijos. Vietiniam tikrinimui atrinktos 72 iš 498 indeksuotų figūrų. Visas projektas toliau tikrinamas prieš paskelbimą. |
| [K56](VIEW.md) | Vienoje naršyklėje su ta pačia kamera slinkimo kadro mediana sumažėjo nuo 50,0 iki 16,7 ms. Tai vietinis palyginimas. |
| K57 | [24 kamerų koordinatės](poses.json), [palyginimas](before-after.jpg), [apžvalga](district.jpg). „Chrome“ 1330 ir 390 px pločio languose išbandyta dešimt pagrindinių trasų bei jų valdikliai. |
| [L](PILOT.md) | Du 40 m moduliai susijungia per visą gatvės ir tako plotį. Įvaža išbandyta 838 automobilio padėtimis. Patikrinta kintamo pločio, krypties bei vietų skaičiaus generacija. Bandomosios atkarpos lieka atskiros nuo realaus plano. |

## Ribos ir pakartojimas

Dvi ankstesnės vietos pakartotinai apžiūrėtos kameromis `lankas` ir `danga`. Trumpą posūkį bei dangų sandūrą palikome pagal [užfiksuotą vertinimą](../../quality_reviews.json). Atskiros patikros stabdo naujus panašius neperžiūrėtus atvejus. Bendrų kraštinių grafas praleidžia 138 kreivus ar sudėtinius ir 2 kitokios geometrijos elementus. Vienas pėsčiųjų kelias baigiasi kieme, o trijų įėjimų kelias be laiptų nepatvirtintas. Naujų perėjų, nuolydžių ar eismo pirmumo nepriskyrėme.

```sh
python -m unittest discover -s tests -p "test_map_*.py" -v
node tests/map-viewer.test.cjs
python -m map_engine.cli validate
python -m map_engine.cli zones --check
python scripts/build_pages.py
python scripts/audit_rendered_edges.py
python scripts/audit_district.py
python map_engine/reviews/K49-L-2026-12-12/stop_parking.py --all-turns
```

[Ankstesnis K48 vertinimas](../K48-2026-12-12/README.md) ir [visas etapų planas](../../KVARTALO-PLANAS.md).

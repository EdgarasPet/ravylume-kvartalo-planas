# K58 · Visas Liepojos kvartalas

[Šiaurė](NORTH.md) · [Centras](CENTRE.md) · [Pietūs](SOUTH.md) · [Palyginimas](palyginimas.jpg) · [Laiptai ir plano riba](laiptai-ir-riba.jpg)

2026-12-12 peržiūrėtas planas nuo `15cedd0`. Geometrijos šaltinis yra `planas/map.svg`. [Prieš ir po matavimai](grid.json) nurodo abiejų SVG ir žiūryklės versijų kontrolines sumas. [Kameros](views.json) atkuria stambius planus metrais. Pirminis 2024 m. ortofotografinis pagrindas, topografinio žemėlapio nuorodos ir įverčiai aprašyti atskirų dalių apžvalgose.

## Ką parodė priartinimas

169 langai sudaro 13 × 13 tinklelį. Kiekvienas apima 18 × 18 m, gretimi vaizdai persidengia 2 m. Įtraukti kampai už apskritimo. Prieš ir po patikros prašytos ir tikrosios kameros sutapo. Greta bendro vaizdo lygintos 23 papildomos vietos ir smulkios jungtys.

| Patikra | Iki | Po |
| --- | ---: | ---: |
| Kadrai su fono spalva apskritimo viduje | 14 | 1 |
| Fono spalvos pikseliai, atmetus persidengimą | 349 336 | 72 |
| Dvigubos linijos tarpai | 35,3 ir 66,6 cm | 0 cm |
| Mažiausias tarpas tarp EV simbolių ir linijų | 0 cm | 23 cm |
| Tikrinami gatvės brūkšniai ir tarpai | 35 ir 31 | 44 ir 40 |

Dviem geometrinėms pastaboms paliktos peržiūrėtos išvados. Ties (90,46, 294,586) skersinis bortas kirstų pėsčiųjų taką. Ties (69,842, 272,323) po vientisa trinkelių danga persidengia apatiniai sluoksniai. Vertinant vien poligonų užpildą išlieka 45 kandidatai, kurių dauguma yra ties apvadais. Naršyklėje matomi ir apvadai, todėl kiekvieną įtarimą reikia tikrinti pagal faktinį vaizdą.

Vienintelis likęs fono signalas yra [ties rytinių stogų kontūrais](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=130.45,155.8,5.5,5.5) kadre `r02c11`. 72 pikseliai atitinka apie 0,029 m² šiuo masteliu. Abu kontūrai aiškūs, užpildžius tarpą būtų spėjimu sujungti stogai. Išpjova palikta iki papildomo rakurso. Tarpas prie laiptų užsidarė patikrinus abi aikšteles.

## Kaip pakartoti

Iš saugyklos šaknies naudokite atskirą Python aplinką su Chrome. Pirmąjį kadrų rinkinį išsaugokite prieš keisdami planą.

```powershell
python -m pip install -r requirements.txt -r scripts/requirements-visual.txt
python scripts/build_pages.py
python scripts/audit_visual_grid.py --out iki
```

Po patikrinto pakeitimo iš naujo sukurkite puslapį ir palyginkite to paties mastelio kadrus.

```powershell
python scripts/build_pages.py
python scripts/audit_rendered_edges.py
python scripts/audit_visual_grid.py --out po --compare iki --max-background 240
python map_engine/reviews/K58-2026-12-12/k58_south_gaps.py --svg planas/map.svg --limit 0
```

Kataloge `.map-work/po` liks apžvalga, 169 kadrai, kameros ir `report.json`. Pirmiausia tikrinkite `gaps` koordinates ir didžiausius `changed_pixels` skirtumus. Palyginimas atrenka vaizdus, kuriuose bent vieno kanalo pokytis viršija 24 iš 255. JPEG naudojamas peržiūrai ir palyginimo prioritetams. Tuščio fono paieška naudoja nesuspaustus pikselius prieš JPEG kodavimą. Atskirai įvertinamas kiekvienas 16 × 16 m centras, paliekant dviejų pikselių atsargą nuo išorinės apskritimo briaunos.

Prieš skelbimą GitHub Actions atkuria visas kameras. Sustojama, jeigu nepavyksta nustatyti kameros, kyla puslapio klaida arba fono signalas viršija 240 pikselių per visą planą. Tai apie 0,097 m² esant 896 px raiškai, su atsarga skirtingam kraštų glotninimui. Mažesni įtarimai lieka žurnale. Atskirai tikrinamos laiptų, įvažos, dangų ir šešėlių jungtys. Pakitus sklypo formai ar masteliui reikia iš naujo įvertinti slenkstį. Fono testas neaptinka visų spalvų, formų ir vietos neatitikimų.

## Taisyklės, kurios kartosis

- Stotelės trumpų brūkšnių eilė vertinama atskirai nuo juostos linijų. Tikrinamas ilgis, plotis, žingsnis, dangos ribos ir trūkstami tarpiniai brūkšniai.
- Laiptų danga gali uždengti mažą siūlę tik sutapus abiejų aikštelių kraštams tame pačiame take. Visi keturi kampai turi turėti vienareikšmę atitiktį iki 6,5 cm. Laiptų kryptis, pakopos ir judėjimo grafas nesikeičia.
- Vakarinėje įvažoje asfalto intarpas naudoja tą pačią medžiagą kaip gatvė. Dviejų lankų bortelio vaizdas baigiasi ties bendru vejos ir įvažos kraštu tik esant ir istorinei nebefizinei linijai. Senas brėžinys išlieka SVG. [Vakarinės įvažos šaltinis](../F-source-2026-12-09/west-mouth-review.json).
- Lajų grafikai pritaikytos [kvadratinės SVG kreivės](https://www.w3.org/TR/SVG2/paths.html#PathDataQuadraticBezierCommands). Įvertintas ir [Chaikino glotninimas](https://postgis.net/docs/ST_ChaikinSmoothing.html). Kreivės formuojamos kartą įkeliant planą. 24 lajų sluoksniai turi savo vejos apkirpimą, peržiūrėti 48 ankstesni šešėlių ir pagrindo fragmentai. Išlaikyti vejų kontūrai, jų išpjovos ir esamos augalų vietos.
- [Playwright](https://playwright.dev/python/docs/screenshots) perjungia kameras viename bandymų puslapyje. Atidėtas ankstesnės kameros įrašymas nebegali perrašyti naujos nuorodos.

**Vizualiai vertinu 9/10.** Stotelės prieiga ir gatvės linija vientisos, aikštelėje simboliai išcentruoti, vakarinės įvažos asfaltas be svetimo intarpo. Likusi nežinomybė yra realios stogų ir dangų sandūros. Trys nusitrynę brūkšniai, apdaila tarp pietinių stogų ir veja po lajomis yra įverčiai. 164 manevrų bandymai patvirtina tikrinamus judesius modelyje. Dar reikia papildomo vaizdo trijų įėjimų slenksčiams, stotelės bortų aukščiams ir rytų stogų ribai patvirtinti.

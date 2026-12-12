# K62 · Liepojos gatvės vakarinė prieiga

2026-12-12. [Prieš ir po](comparison.jpg) · [16 vaizdų](detail.jpg) · [Kameros metrais](views.json) · [Šaltiniai ir orientyrai](evidence.md) · [Vakarinė dalis](west.jpg)

## Apimtis ir sprendimai

Už ankstesnio 100 m spindulio apskritimo atsirado apie 11 309 m² teritorijos. Išsaugotas pradinis kvartalas ir abiejų pusių jungtys. Komanda „Visas planas“ aprėpia ir vakarinę dalį. 2024 m. ortofotografija, dangų kontūrai ir kelių registras padeda atskirti tris kryptis.

- Kairė atšaka yra asfaltuota LM1795 įvaža į P. Lideikio g. 2. Pietiniame krašte yra šaligatvis. Prieš kertant įvažą abi dviračių tako pusės sueina su pervažos žymėjimu.
- Plati šiaurinė kryptis veda link Vasaros estrados. Pagal 445016 išlaikytas maždaug 11,3 m koridorius. Esamai asfalto dangai siūlomas dviejų atspalvių trinkelių variantas su 1,8 m šoninėmis juostomis. Alėjos aikštelių padėtį pagrindžia 404298 ir 404299. Suolų padėtys, trinkelių spalvos ir bordiūrų spinduliai yra projektiniai.
- Dviračių takas tęsiasi per mišką ir jungiasi su Liepojos gatvės pervaža. Registro ašies duomenys nurodo 2 m, dangų kontūras tiesiose dalyse apie 2,65 m. Plane išlaikytas 2,50 m kvartalo profilis, bendros kraštinės ir K29 žymenys. Tolimesnė trasa už naujo kadro ribų nemodeliuota.

37 atskirų medžių vietos atrinktos pagal savivaldybės duomenis ir K60 aukščio patikrą. Yra 20 pušų, 9 beržai, 6 juodalksniai ir 2 juodosios tuopos. Lajos stilizuotos, neaiškiems taškams atskiri kamienai nepriskirti.

## Patikra

| Įvažos pjūvis x, m | GIS plotis, m | Pirmasis variantas, m | Galutinis plotis, m |
| --- | ---: | ---: | ---: |
| −60 | 4,967 | 4,760 | 5,149 |
| −75 | 5,099 | 4,608 | 5,277 |
| −90 | 5,351 | 4,455 | 5,405 |

Didžiausias šių trijų pjūvių nuokrypis nuo 248649 kontūro sumažėjo nuo 0,896 iki 0,182 m. Tai palyginimas su sluoksniu, vietoje matavimų neatlikta.

- [Pagrindinis tinklas](grid.json) apima 169 kadrus. Ties r02c11 liko tie patys 72 fono pikseliai kaip K61. [Naujas vakarinis tinklas](west-grid.json) apima dar 100 kadrų su ankstesnės ribos sandūra. Vakaruose nerasta atviro fono pikselių. Kiekvienas tinklas tikrinamas atskirai.
- Ties senąja riba patikrintas 2,5 m pravažiavimas, žymėjimo kvadratai, abiejų pusių danga ir bortai. K49 manevrų patikra naudoja bendrą `court_bond_use` taisyklę, kad alėjos trinkelių raštą teisingai priskirtų pėsčiųjų dangai. Patikrinti 159 privažiavimo pjūviai prie 15 eilių ir 30 + 129 vietiniai manevrai. Tai nėra stovėjimo vietų skaičius ar visos kelionės patvirtinimas.
- Kvartalo patikra aptinka 10 iš 10 ankstesnių pėsčiųjų maršrutų ir 7 maršrutus be laiptų. Trijų likusių prieinamumas ir anksčiau peržiūrėti dangų klausimai išlieka atviri. Šis etapas apima vakarinės dalies vaizdą ir jungčių geometriją.

## Atkūrimas ir versijos

`map_engine.west_approach.request` ruošia pasiūlymą pagal K61 būseną iš fd81226 ir `map_engine.extension_trees` želdinius. Pakartotinis plėtros pridėjimas prie esamos K62 geometrijos blokuojamas. Abu kandidatai patikrinti ir pritaikyti per plano variklį pagal 2026-12-10 leidimą.

| Etapas | SVG SHA-256 |
| --- | --- |
| K61 | `21485d8202b50fcf53f48afb95273cccad7eee547782f296dc86fcaf75fc5822` |
| draft-20261212T130016Z-43ad1bfc6ea24478 | `7c060f44fc1a3509ee880974e3ea8c68f43ebd5c4cc90d4eda2c8597d6f739cb` |
| draft-20261212T130833Z-306b1cce04234e0d | `24f202f3d7a24224206c88ecdd1aa2ea15916ab08760cc35ac425348b77c214c` |

Vietiniam pakartojimui po `python scripts/build_pages.py` paleisti `python scripts/audit_rendered_edges.py`, `python scripts/audit_district.py`, `python map_engine/reviews/K49-L-2026-12-12/stop_parking.py --all-turns` ir `python scripts/audit_visual_grid.py --max-background 240`.

Vaizdą vertinu 9/10. Miško posūkis ir pervažos aiškiai jungiasi abiem masteliais, po medžiais prie buvusios ribos vietomis kinta žalumos tonas. Toliau verta pagal naujausią gatvės lygio vaizdą patikrinti abiejų pervažos galų nuleistus bortus.

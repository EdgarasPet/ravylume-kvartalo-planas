# C etapas — Maximos parkavimo ir prieigų dangų užbaigimas

**2026-12-08. Būsena: C etapas pritaikytas, paskelbtas ir patikrintas gyvame Chrome. Priėmimas — 5 iš 5 kriterijų, 100 % šio konkretaus etapo.**

Šis etapas užbaigia šiaurinės parkavimo eilės dangos galus ir suvienodina du matomus dangų faktūros pertrūkius. Papildomai apžiūrėtos penkios prieigų vietos; jų geometrijos taisymo poreikis nepatvirtintas.

## Tikslus kandidatas

| Įrašas | Reikšmė |
| --- | --- |
| Pradinis SVG SHA-256 | `bbc920f81975ced60fb9dace659cef1a88cdcac30b83201ce410b794c9a65444` |
| Kandidato SVG SHA-256 | `61051f659a7d9f1881d284ed330c91dde2967ed9a7fe1cf47bd02ab66c883bf7` |
| Draft | `draft-20261208T215257Z-86813afe2d1d42c5` |
| Apimtis | 3 esami objektai, 3 piešimo elementai ir jų kilmės metaduomenys; iš viso 6 operacijos |
| Nauji / pašalinti objektai | 0 / 0 |

### Šiaurinė eilė: du dangos galai

Objekto `row33-0` pirmojo `path` kontūras užpildo siaurą vakarinį tarpą ir laiptuotą rytinę kišenę iki esamų bortų. Išlieka ta pati `court-bond` medžiaga, jos fazė, objektų tvarka ir visas ankstesnis dangos plotas.

| Plotas | m² |
| --- | ---: |
| Vakarinis užpildas | 1,6210409487 |
| Rytinis užpildas | 7,3327408557 |
| Iš viso papildyta | **8,9537818044** |
| Ankstesnė / nauja eilės danga | 203,843161 / 212,7969428044 |
| Pašalinta ankstesnės dangos | **0** |

Papildomos dangos plotas už esamo kiemo kontūro lygus nuliui skaičiavimo tikslumu: likutinė paklaida apie `1,0 × 10⁻¹³ m²`. Originalus priekinis eilės segmentas nepakeistas; rytinis tęsinys kolinearus. Vakarinis užbaigimas jungiasi prie esamos įvažiavimo nosies galo. Visi 15 skiriamųjų linijų objektų išsaugoti: lieka **tos pačios 16 vietų**, papildomų vietų nežymima.

Importuoti bortai lieka tiksliai tokie patys. Danga siekia jų centro liniją žemesniame piešimo sluoksnyje, todėl sandūrą dengia esamas borto piešinys. Jo `non-scaling-stroke` nelaikomas naujai išmatuotu fiziniu pločiu.

### Pietinė ir krovos danga: tik du `fill` pakeitimai

| Objektas | Patvirtintas vaizdo trūkumas | Pakeitimas |
| --- | --- | --- |
| `1e35016f-1918-45bb-9f9d-36ba749f9208` | Pietiniame gatvės praplatėjime išsiskiriantis plokščias lopas | `rgb(88, 103, 113)` → `url(#site-finish-pavement-_2362717a)` |
| `service-yard-apron` | Lygi be faktūros įvaža ties krovos vartais, nors šaltinio pastaba numato tą pačią kiemo dangą | `rgb(98, 113, 122)` → ta pati esama medžiaga |

Abiejų objektų visi kontūrai ir koordinatės išsaugoti. Esamo naudotojo brėžinio bei istorinio šaltinio geometrijos pagrindas atskirtas nuo naujos apdailos: trijų keičiamų objektų metaduomenys naują pakeitimą aiškiai žymi kaip projektinį pasiūlymą.

## Penkios prieigos apžiūrėtos, geometrija išsaugota

| Vieta | Vaizde patikrinta išvada |
| --- | --- |
| Vakarinis dengtas įėjimas, pandusas ir pietinis takas | Danga jungiasi; turėklų galai ir rodyklės nėra dangos skylės. |
| Šiaurinis apytikslis įėjimas ir stogelis | Stogelio briauna yra pastato elementas; `door-7` lieka `needs-verification`. |
| Rytiniai laiptai tarp dviejų takų | Abu galai jungiasi su nupiešta danga; pakopos ir bortai išsaugoti. |
| Krovos darbuotojų laiptai, aikštelė ir slenkstis | Metalinės grotelės bei vartų slenkstis yra atskiri elementai; keičiasi tik minėtos transporto įvažos faktūra. |
| Pietinė stovėjimo eilė ir užapvalintas rytinis tako galas | Patvirtinto dangos tarpo nėra; esama eilė, ženklinimas ir posūkis paliekami. |

## Išsaugojimas ir patikrų būsena

Pakeitimų sritys nesikerta su A ir B darbo kontūrais. Abi privalomos zonos ir visos jų apsaugos išlieka aktyvios; nauja zona ar taisyklių išimtis nereikalinga. Išsaugoti bendri SVG aprašai (`definitions`), registras, visi kiti objektai, A etapo 13 vietų sistema ir B etapo 38 vietų aikštelė. Bendras `check` patvirtino 3 pakeistus piešimo elementus, be klaidų. Vieno elemento konservatyvaus apvalkalo įspėjimas nepanaikina PASS rezultato.

Vietinių prieš / po vaizdų peržiūra ir nepriklausomas auditas praėjo. Pritaikymo įvykis `event-20261208T215642Z-59e31d81c0024d4c` įrašytas į ledger; pagrindinio SVG baitai identiški peržiūrėtam kandidatui. Praėjo 153 Python testai, 15 viewer patikrų grupių, source bei dviejų zonų validavimas ir publikavimo build. Išsaugoti 882 kiti objektai, 1897 kitos piešimo figūros ir visi 30 bendrų aprašų. Viešo paskelbimo ir gyvo Chrome priėmimas taip pat patvirtintas; jo įrodymai pateikti žemiau.

## Audito paketas

Šio pritaikyto varianto audito failai:

- [Geometrija ir išsaugojimas](C-maxima-finishes-geometry-2026-12-08.json)
- [Darbo apimtis ir zonų apsaugos](C-maxima-finishes-scope-2026-12-08.json)
- [Vaizdo ir prieigų peržiūra](C-maxima-finishes-qa-2026-12-08.json)
- [Validavimas ir galutiniai patikrinimai](C-maxima-finishes-validation-2026-12-08.json)
- [Publikavimo ir gyvo Chrome patikra](C-maxima-finishes-publication-2026-12-08.json)

Tai konkrečių 2D dangų užbaigimo ir išsaugojimo peržiūra. Ji nesuteikia visam kvartalui bendro kokybės balo ir nepatvirtina faktinių įėjimų, prieinamumo, aukščių, nuolydžių ar krovos transporto trajektorijų.

## Publikavimo priėmimas

C etapas paskelbtas per [PR #5](https://github.com/EdgarasPet/ravylume-kvartalo-planas/pull/5), leidinys `161479b8401ada1751c23a3efc72629b04aa5320`. [GitHub Actions #61](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48171770332) baigėsi sėkmingai. Visi 1,155,067 paskelbto SVG baitai sutampa su patikrintu šaltiniu. Gyvame Chrome sutapo leidinio, žemėlapio ir viewer tapatybės, 885 objektų skaičius, šiaurinės eilės kontūras bei abi pataisytos dangų faktūros.

[Publikavimo įrodymai](C-maxima-finishes-publication-2026-12-08.json) apima [bendrą vaizdą](C-maxima-finishes-live-overview-2026-12-08.jpg) ir [šiaurinės eilės vaizdą](C-maxima-finishes-live-north-2026-12-08.jpg). Tai originalios paskelbto puslapio JPEG ekrano nuotraukos.

C priėmimas užbaigtas: **5/5, 100 % šio etapo**. Viso kvartalo procentas ir 9/10 priėmimas nenustatyti. Kitas darbas — **4 etapas (D), šiaurinis pastatas ir jo aikštelės**.

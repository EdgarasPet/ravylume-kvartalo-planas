# E etapo šaltinių peržiūra — Liepojos g. 2, 4 ir 6

Šis paketas saugo E etapo peržiūrai naudotus savivaldybės GIS įrašus, registruotą ortofotografiją ir tikrus 3D atlaso vaizdus. Tai nėra antras geometrijos originalas ar projekto pakeitimų priėmimas. Brėžinio originalas lieka `planas/map.svg`.

Šaltinių susiejimo pradinis SVG SHA-256: `80bd559cf462276cc3402921505b383116a1f14867b2a996d24175a5e1787313`; Git versija `94982144400fb4c882ed0291b4c4409f922ca2f0`.

## Registracija ir adresai

Vietinė pradžia LKS94: **E₀=319522.4235013104, N₀=6181425.058791141**. Transformacija: `x=E−E₀`, `z=N₀−N`.

| Adresas | Oficialus adreso OBJECTID | Vietinis x, z | TOPO pastatų poligonai |
| --- | --- | --- | --- |
| Liepojos g. 2 | 60174 | 5.61920, 279.84999 | 477773 |
| Liepojos g. 4 | 60173 | 33.72570, 289.59999 | 493089 ir jungiamasis 493087 |
| Liepojos g. 6 | 60171 | 37.30230, 323.74319 | 493090 |

Adresų pirminiai atsakymai yra [LKS94](gis-addresses-lks94.json) ir [WGS84](gis-addresses-wgs84.json) failuose. [SVG susiejimas](svg-building-associations.json) saugo pilnus objektų ID ir jų šaltinio vaidmenį `atlasRoof`. SVG stogo projekcija nėra automatiškai žemės lygyje esančių sienų ar laisvo praėjimo kontūras. Nr. 4 projekcija apima jungiamąjį korpusą; Nr. 6 SVG aprėptis mažesnė už visą oficialų pastato poligoną. Šaltinio iškarpa nesuteikia pagrindo plėsti plano aprėpties.

## Vaizdai ir jų datos

[Oficiali 2024 m. ortofoto iškarpa](ortho2024-e.png) iš [savivaldybės paslaugos](https://maps.klaipeda.lt/arcgis/rest/services/Ortofoto_2024_WM/MapServer) apima vietinį bbox **[-8,260,58,338]**. Vaizdas **1320×1560 px**, išvesties mastelis **20 px/m**: `px=(x+8)×20`, `py=(z−260)×20`. [Eksporto atsakymas](ortho2024-e-export.json) saugo tikslų grąžintą LKS94 extent. 20 px/m nėra patvirtinta natyvi nuotraukos raiška.

Tikri 3D atlaso kadrai: [iš pietų](atlas-south.jpg), [iš šiaurės](atlas-north.jpg), [iš šiaurės rytų](atlas-northeast.jpg) ir [Nr. 6 rytinės prieigos](atlas-six.jpg). Kiekvienam išsaugotas atitinkamas DOM tekstas su tikru UI URL; [kamerų manifeste](atlas-camera-views.json) tie URL ir jų `viewpoint` reikšmės išskleisti. Vaizdai nekirpti ir neperpiešti, teikėjų nuorodos paliktos.

**2026-12-09 yra ekrano vaizdų užfiksavimo šiame darbe data, ne 3D modelio fotografavimo data.** Svetainės „2026 ©“ užrašas taip pat nedatuoja modelio. Ortofoto paslaugos pavadinimas nurodo 2024 metus; tiksli fotografavimo diena nepateikta.

## Prieigos: kontūras, medžiaga ir aukščio lygis

| Vieta | Pirminiai objektai | Pagrįsta interpretacija ir ribos |
| --- | --- | --- |
| Nr. 2 rytinė prieiga | TOPO `/1/531809`, kodas 2654; `/3/493193`, `bet`, `pėsč` | Laiptų / aikštelės išorinė briauna ir betoninis paviršius. Tikslios durys, pakopų skaičius ir nuolydis iš šių įrašų nenustatomi. |
| Nr. 2 pietinė prieiga | `/1/517342`, kodas 2653; `/3/478907`, `met` | Išmatuota antžeminės rampos / terasos tipo konstrukcijos riba ir metalinė danga. Pietinis 3D kadras rodo atvirą pakeltą prieigos konstrukciją su išilgine atitvara. Aukštis, nuolydis, durų paskirtis ir prieinamumas nenumanomi. |
| Nr. 4 šiauriniai laiptai | `/1/531655`, `/1/532074`, kodas 2654; `/0/411640`–`/0/411643`, kodas 2683 | Dvi išorinės briaunos ir keturios pakopų linijos. Jos yra platesnio betoninių ir sienų / pamatų detalių mazgo dalis, aprašyta žemiau. |
| Nr. 6 rytinė aikštelė | `/1/531822`, kodas 2654; `/3/493192`, `bet`, `pėsč` | Išmatuota briauna ir betoninis paviršius. Nr. 6 3D kadre matoma siaura pakelta aikštelė išilgai fasado; šešėlis riboja smulkias detales. Dalis šaltinio išeina už dabartinės SVG aprėpties. |
| Nr. 6 vakarinio tako siūlė | `/3/493314`, `plyt`, `pėsč` | Plytelių paviršiaus šaltinis; didelis poligonas neįrodo praeinamos angos po stogu. |

[Oficialaus sluoksnio domenai](gis-classification.json) iššifruoja `bet` kaip betoną / blokus, `plyt` kaip plyteles, `trink` kaip trinkeles, `met` kaip metalą. `pėsč` apima pėsčiųjų arba dviračių taką / šaligatvį. Tai nėra laisvo ar viešo praėjimo patvirtinimas. [Kodų peržiūra](approach-codes-classification-review.json) pateikia oficialias 2653, 2654 ir 2683 reikšmes bei skirtumą nuo stogo / kabančios detalės 2656 kodo.

Prieigų `DATA` laukai tušti. GIS `created_date` yra įrašo sukūrimo laikas; jo negalima laikyti matavimo, fotografavimo ar statybos data.

## Nr. 4 šiaurinis betoninių detalių mazgas

Vien **493189** neapima viso mazgo. Greta yra betoniniai poligonai **493184–493188**; visų šešių bendras bbox yra **[31.2085,278.1038,37.2605,282.9773]**, apie **6,05×4,87 m**. Tai bendros ribos, ne naujas vienas paviršius.

**493185, 493187 ir 493188** atitinka linijas **531676, 532072 ir 532073**, kurių kodas **2707** žymi sienos / pamato kontūrą. Senajame oficialiame kodyno apraše tai betoninio fundamento ar mūrinės sienos riba; ji nereiškia turėklo. Todėl visų šešių betoninių poligonų negalima sulieti į vieną laisvai vaikščiojamą aikštelę. Linijos **531674 ir 531675** yra 2434 dangos ribos be borto.

Šiaurinis ir šiaurės rytų 3D kadrai pagrindžia pakeltą prieigos mazgą. Esamoje GIS užklausoje per ruožą **x18–45, z276–284** papildomos ilgos 2653 / 2654 platformos ribos negauta. Perspektyva pati nesuteikia tikslaus ilgesnės platformos kontūro; duomenų nebuvimas taip pat neįrodo, kad papildomos konstrukcijos fiziškai nėra. Tikslūs ID, bbox, kodai ir šaltinių URL pateikti [mazgo peržiūroje](liepojos4-north-platform-review.json).

## Žolė, grindinys ir šešėlis

Nr. 4 šiaurės vakarų **493131**, bbox `[19.0149,277.62279,31.3646,285.36729]`, turi **Kodas=2403 — natūrali pieva**, `DATA=null`. [Klasifikacijos peržiūra](grass-493131-classification-review.json) nurodo oficialų GKTR ir ankstesnį kodyną. Šaltinis pagrindžia žolinę dangą; šešėlis ir tuščia data riboja dabartinės tikslios ribos bei priežiūros būklės vertinimą. Greta esantys **493296** ir **493297** yra atskiri plytelių paviršiai; **493222** — mažas trinkelių fragmentas.

Nr. 2 šiaurėje natūrali pieva **493128** ir gretimos dangos vertinamos pagal teigiamus jų kontūrus. **493220** turi `Kodas=2424`, `Medziaga=trink`, **`Paskirtis=park`**, o **493299** — `Kodas=2425`, `Medziaga=plyt`, `Paskirtis=pėsč`. 493220 patvirtina trinkelių paviršių, bet ne atskirą pėsčiųjų taką. Vien žolės poligono nebuvimas neįrodo asfalto. Šis šaltinių paketas pats nesiūlo naujos užpildo geometrijos.

## Neuždaryti klausimai

Nr. 2–4 bei Nr. 4–6 praėjimai po jungiamaisiais korpusais lieka nepatvirtinti. [Takų ašys 33050, 12361 ir 12388](gis-selected-path-axes.json) yra tinklo atramos, bet ne angų, laisvo aukščio ar tikslaus pločio įrodymas. Nei grindinys abiejose korpuso pusėse, nei stogo projekcija nepatvirtina vientiso atviro maršruto.

[Nacionalinis ORT_recent katalogas](https://www.geoportal.lt/arcgis/rest/services/NZT/ORT_recent/MapServer) turi 2026 m. sluoksnį, tačiau šio tyrimo paslaugos ir viešo alternatyvaus endpoint užklausos grąžino HTTP 403. Naujas nacionalinis rastras neatsisiųstas; ankstesnėje projekto istorijoje minima konkreti 2026-04-20 data iš naujo nepatikrinta. Savivaldybės 2024 m. vaizdas nevadinamas naujausiu. 2025 m. aikštelių rekonstrukcija yra priežastis atskirai vertinti vėlesnę fizinę būklę.

## Duomenų atranka ir kilmė

[Atrankos įrašas](source-selection.json) saugo pirminių užklausų URL, gavimo laiką ir pilnų atsakymų SHA-256. Atrinktų objektų originalūs atributai bei LKS94 geometrija nepakeisti. Išsaugoti 22 paviršių / pastatų poligonai, 14 prieigų / ribų linijų, keturios pakopų linijos ir trys takų ašys. [Vietinis indeksas](gis-selected-local-index.json) yra išvestinė paieškos pagalba, ne redaguojamas originalas. Tapatybę sudaro **paslauga + sluoksnis + OBJECTID**.

Diagnostinė neteisingo sluoksnio ID užklausa, dubliuotas `/2` atsakymas, nereikalingi kelių poligonai, pilni simbolių aprašai ir preliminari kameros interpoliuota koordinatė neįtraukti. [source-manifest.json](source-manifest.json) saugo registraciją ir kontrolines sumas; [source-review.json](source-review.json) — pagrindines išvadas bei jų ribas.

**Šaltinių teikėjas:** Klaipėdos miesto savivaldybės GIS ir [3D atlasas](https://3d.klaipeda.lt/). 3D kadruose išsaugotos teikėjų nuorodos. Ortofoto paslaugos `copyrightText` tuščias, todėl bendra platinimo licencija iš to nenustatoma. Nacionalinis katalogas autorystę nurodo NŽT ir VšĮ SSVA; jo rastras šiame pakete nepateiktas. Šaltinių paketas nesuteikia E kokybės balo, priėmimo ar publikavimo statuso.

# F etapo pirminiai šaltiniai: automobilių judėjimas ir aptarnavimas

Peržiūra atlikta 2026-12-09. Paketas skirtas tikroms važiuojamoms dangoms, įvažoms ir fizinėms kliūtims atskirti nuo pėsčiųjų paviršių bei projekto prielaidų. Jis savaime nepatvirtina transporto priemonės pravažiavimo, eismo krypties, tonažo, savivaldybės leidimo ar F etapo kokybės.

## Registracija ir datų ribos

Visos vietinės koordinatės pateiktos metrais, SVG kryptimis `x` į rytus, `z` į pietus. LKS94/EPSG3346 transformacija: `E = 319522.4235013104 + x`, `N = 6181425.058791141 − z`.

Šaltinių teikėjas — [Klaipėdos miesto savivaldybės GIS](https://maps.klaipeda.lt/arcgis/rest/services/) ir [viešas 3D atlasas](https://3d.klaipeda.lt/). Originalūs atsakymų URL, gavimo UTC laikas, kontrolinės sumos ir užklausų apimtis saugomi [source-selection.json](source-selection.json). Tušti paslaugų `copyrightText` ar `LICENCIJA` laukai nelaikomi bendru leidimu pernaudoti duomenis be teikėjo atribucijos.

Ortofoto paslaugos pavadinimas `Ortofoto_2024_WM` nurodo 2024 metų šaltinį. Tiksli fotografavimo diena ir natyvus pikselio dydis čia nepatvirtinti. 2026-12-09 yra parsisiuntimo / peržiūros data. TOPO `DATA` dažniausiai yra `null`; įrašo sukūrimo ar redagavimo data nėra matavimo data. Atlaso vaizdų fotografavimo data nežinoma.

| Ortofoto failas | Vietinis bbox `[xmin,zmin,xmax,zmax]` | Išvesties dydis | Išvesties mėginių tankis |
|---|---|---|---|
| [Bendras kvartalas](ortho2024-f.jpg) | `[-55,120,155,330]` | 2520 × 2520 | 12 px/m |
| [Vakarinė įvažos burna](ortho2024-west-mouth.png) | `[-46,212,-22,236]` | 480 × 480 | 20 px/m |
| [Maxima vakarinės aikštelės pietinis kraštas](ortho2024-west-crossing.png) | `[0,232,31,255]` | 620 × 460 | 20 px/m |
| [Krovos kiemas](ortho2024-loading.png) | `[49,222,73,257]` | 480 × 700 | 20 px/m |
| [Gyventojų konteinerių platforma](ortho2024-containers.png) | `[52,272,74,297]` | 440 × 500 | 20 px/m |

Visi rasteriai gauti tiesiai iš oficialios eksporto paslaugos; kiekvienam išsaugotas grąžintas LKS94 extent. Nurodytas išvesties tankis nereiškia tokio paties pirminės fotografijos tikslumo. Bendras JPG yra atskiras oficialus eksportas; 10 MB PNG dubliavimo atsisakyta.

## Kas pagrįsta šaltiniais

**Gatvės ir vietinės dangos.** TOPO /3 poligonas `472846` pažymėtas asfaltuota gatve (`gt0`, `kelias`). Šiaurinė / vakarinė trinkelių danga `248595` turi įvažų ir kiemų klasę `pp1`, tačiau jos paskirties laukas tuščias. Vietiniai asfaltiniai keliai `493180`, `493181`, `493191` turi `kelias`; parkavimo plotai turi atskirą `park` reikšmę. Tai paviršių klasės, o ne kadastrinės nuosavybės ar šiandieninės eismo teisės įrodymas. Pilnos atrinktų objektų geometrijos yra [gis-selected-surfaces.json](gis-selected-surfaces.json), vietinis indeksas — [gis-local-index.json](gis-local-index.json).

**Įvažos per dviračių taką ir zebrus.** [Šiaurinis](atlas-north-entry.jpg) ir [pietinis](atlas-south-entry.jpg) atlaso kadrai rodo atviras automobilių angas. Skersinio pakelto borto per visą angą nematyti; tikslūs aukščiai nematuoti. Šiauriniame kadre pagrindinės gatvės centrinis ženklinimas tęsiasi per įvažos vietą, todėl vien geometrinis pasukimas nepatvirtina teisėto kairiojo posūkio. Automobilių tinklo kirtimas galimas tik faktinėje įvažos angoje; visas dviračių takas ir šaligatvis dėl to netampa važiuojama danga.

**Vakarinės įvažos burna ties `(-34,223)`.** Registruotas ortofoto rodo atvirą asfaltinę jungtį su baltu punktyriniu ženklinimu, o mėginiai patenka į `472846`. SVG briaunos `88505005…` negalima laikyti pakeltu bortu vien dėl jos pavadinimo. Gretima TOPO `456718` (`2436`) yra interpretuota, nefizinė riba, bet ji nėra visa sutampanti SVG briauna: jos galas sutampa su maždaug 1.68 m SVG galo zona. `456744` yra kita, į šoną atitraukta riba. Žr. [west-mouth-review.json](west-mouth-review.json).

**Vakarinės vidinės Maxima aikštelės pietinis galas nėra pagrįsta auto jungtis.** Ten yra `404156` šaligatvio / tako trinkelės ir `336058` taktilinė danga. TOPO pakopos `319294–319296` yra `x≈3.40–5.79, z≈243.48–244.45`; centrinėje `x≈13–21, z≈243.6–247.2` zonoje yra sienelių / pamatų kontūrai `392484/392485` ir turėklų šešėliai. Centrinio mazgo tiksli rampos, terasos ar laiptų funkcija iš ortofoto nenustatyta. Šios vietos nepaversti ištisiniu automobilių pravažiavimu.

**Rytinės ilgos aikštelės pietinis galas.** `493257` yra parkavimui skirta trinkelių danga, pietuose besiribojanti su asfaltiniu keliu `493191`. Pietinio mazgo `532050–532054` priskirti nužemintų bortų klasei `2440`. Tai pagrindžia realų pietinį paviršių mazgą, bet ne naują šiaurinį pravažiavimą per pėsčiųjų kiemą.

**Krovos kiemas.** Asfalto plotas `336144`, betoninis pietinis perėjimas `336068` ir kelias `493180` sudaro dangų seką. Jų riba `392435` turi `2432` — važiuojamosios dangos kraštas be bordiūro, ne automatiškai fizinė kliūtis. [Ortofoto](ortho2024-loading.png) ir [3D](atlas-loading.jpg) rodo **du** atvirus konteinerius rytinėje kiemo pusėje. Pradinio SVG `service-yard-container-1` apima tik pietinį; `service-yard-container-inside-1` yra jo vidaus dekoras. Šiaurinis konteineris atskiro objekto neturi. Abu turi būti vertinami kaip kliūtys; apytikrės projekcijos ribos ir paklaidos paaiškintos [loading-containers-review.json](loading-containers-review.json). Jos nėra geodeziniai pamatų ar dabartinių konteinerių gabaritų matavimai. Krovos privažiavimas vertinamas iki vartų, ne kaip važiavimas pastato viduje.

**Gyventojų atliekų platforma.** Inventoriaus `45580` tipas `12` yra požeminių / pusiau požeminių komunalinių atliekų konteinerių aikštelė, priskirta Liepojos g. 2, 4, 6, 8 ir Kretingos g. 51. Pastaboje išvardyti 2 mišrių, 3 pakuočių ir 1 maisto atliekų moduliai. Tai nėra šeši ratiniai konteineriai. TOPO atskirai aprašo **penkis** požeminių rezervuarų poligonus `493075–493079` ir pėsčiųjų trinkelių platformą `493279`. TOPO matavimo data nežinoma; penki poligonai ir šeši inventoriaus moduliai neįrodo tikslių šešių dangčių centrų ar jų įrengimo sekos. Šiaurinis `82934` yra atskiras aliejaus konteinerio taškas. [Atlasas](atlas-containers.jpg) ir ortofoto rodo kelią vakaruose, parkavimą rytuose. Vakarinės gatvės sustojimo scenarijus pagrįstas geometrija, tačiau šaltiniai nepatvirtina faktinės vežėjo sustojimo vietos, krano pusės ar strėlės darbo gabarito.

## Paskirties ir teisinių išvadų ribos

`478899` D kiemo plytelės ir `493299` E pėsčiųjų tinklas turi `pėsč` paskirtį. Stogai, pakeltos prieigos, žolė ir konteinerių platforma netampa automobiline danga dėl grafinės spalvos ar tariamos jungties. Ankstesnė D2 stogo korekcija išlieka aprašyta [D2 pakete](../D2-source-2026-12-09/README.md).

[Klasių apžvalga](topographic-codes-review.json) skiria bortą, ribą be borto, interpretuotą ribą ir nužemintą bortą. Vien kodas `2431` ar `2433` nenustato dabartinio borto aukščio. Senųjų ženklų GIS įrašai prie nagrinėjamų įvažų daugiausia fiksuoti 2016 m.; jie nėra šiandieninės organizavimo schemos patvirtinimas. [Savivaldybės 2026-10-21 atsakyme](https://www.klaipeda.lt/lt/e.miestas/praneskite-apie-problema-mieste/8999/view9646) pritarta būsimiems krovinių masės ribojimams prie įvažų, bet nenurodytas tonažas ar faktinio įrengimo patvirtinimas. [2026-09-30 atsakyme](https://www.klaipeda.lt/lt/e.miestas/praneskite-apie-problema-mieste/8999/view9647) nurodyta, kad konteinerių vežėjas įspėtas aptarnauti ne anksčiau kaip 07:00; aptarnavimo pusė nenurodyta.

Keturi atlaso kadrai išsaugoti su tikrais po navigacijos UI bendrinimo URL ir kameros metaduomenimis [atlas-camera-views.json](atlas-camera-views.json). Galutinis konteinerių kadras išsaugotas tik nusistovėjus vaizdo geometrijai. Projektinių pasiūlymų sluoksnio jungiklis liko mišrios būsenos; neskelbiama, kad visi papildomi sluoksniai buvo išjungti. Planinės koordinatės remiamos registruotu ortofoto / GIS, ne 3D vaizdo perspektyva.

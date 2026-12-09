# D2 šaltinių peržiūra: Liepojos g. 12

Šis paketas saugo tikro 3D atlaso, 2024 m. ortofoto paslaugos ir savivaldybės GIS įrodymus, kuriais tikslinama šiaurinio D pastato aplinka. Jis nėra antras geometrijos originalas. Pagrindinis brėžinys lieka `planas/map.svg`.

## Esminė pataisa ankstesnei interpretacijai

**U formos pastato vidinėje pietinėje dalyje esanti horizontali juosta yra žemesnis stogas / dengta konstrukcija. Ankstesnis `north-recess-walk-d-20261209` pavadinimas nepatvirtina pėsčiųjų tako.**

[Įstrižame 3D kadre](atlas-oblique.jpg) matyti pakelta priekinė briauna ir konstrukcijos po ja. [Bendras 3D kadras](atlas-overview.jpg) parodo santykį su pagrindiniu pastatu. [Registruota ortofoto iškarpa](ortho2024-north-d.png) leidžia tą pačią juostą susieti su vietinėmis koordinatėmis. Žemesnio uždengimo ir pagrindinio stogo negalima suplakti su žemės paviršiumi vien dėl tuščios vietos senajame SVG.

Topografinis objektas **478899** žymi plytelių dangą su `Paskirtis=pėsč`. Tai žemės paviršiaus duomenys, kurie gali tęstis po uždengimu. Jie neįrodo atviro tako virš stogo, durų, viešo priėjimo ar praeinamo maršruto po konstrukcija. Ankstesnė D juosta su šiuo paviršiumi persidengia 52,843627 m², o su oficialiu pastato kontūru **49807** – 9,982011 m². Šis neatitikimas yra priežastis atskirti aukščio lygius ir šaltinių kontūrus, ne projektuoti jungtį per stogą.

## Kiemo danga ir L formos atitvara

Atviroje įdubos dalyje ir rytinėje prieigoje ortofoto matomos stambių plokščių siūlės; automobilių buvimas matomas atskirai nuo dangos medžiagos. Visas ankstesnis `north-recess-court-d-20261209` plotas, 125,455782 m², patenka į 478899 plytelių dangą. Ankstesnis vientiso asfalto užpildas nebuvo šio šaltinio patvirtinta medžiaga.

`fe5b0cc2-29f7-45df-9b29-52661e3d91e4` ir `c9f2abea-516b-4eb0-a8c6-6caf3b3101ec` atitinka ortofoto ir 3D matomą **L formos sienos / atitvaros** vietą. Jų negalima panaikinti kaip bereikšmės ribos tarp vienodų dangų. Aukštis, konstrukcija ir sklypo paskirtis iš šių kadrų nematuojami. Atskira `7c774564-b521-45ca-9dd7-6cd4a6b76409` linija kerta matomą grįstą dalį; jos tęstinumas nėra tos L formos sienos įrodymas. Plokščių siūlė savaime nėra bortas.

## Žolinė juosta: patvirtinta klasė, ribota aprėptis

GIS objekto **40888** istorinis `GKODAS=ms9` reiškia **žolinę augaliją**: [oficiali InGIS II redakcija, A.6.1 lentelė, 26 psl.](https://www.geoportal.lt/geoportal/documents/10182/18112/Integruotos%2Bgeoinformacin%C4%97s%2Bsistemos%2B%28InGIS%29%2Bgeoduomen%C5%B3%2Bspecifikacija.%2BII%2Bredakcija/c8d60db2-06c4-4be5-8b33-b66c7e1725c0?version=1.0). Įrašo data – 2006-04-10. Tai nėra dabartinės vejos inventorizacija.

Jo vietinis bbox yra `[119.656599, 142.788691, 124.356499, 154.448691]`; pietinė briauna eina nuo `[123.086599,154.448691]` iki `[119.656599,154.228691]`. **Istorinis želdynas baigiasi maždaug 4 m prieš L sieną ties z≈158,4. Jis nepagrindžia žalios juostos pratęsimo per visą šešėlį iki sienos.** 2024 m. ortofoto tiesiogiai matoma žalia dalis ir istorinis kontūras nėra laikomi visiškai sutampančiais. Tikslūs taškai ir klasifikacija pateikti [atskiroje peržiūroje](grass-40888-classification-review.json).

## Violetinių projekcijų neapibrėžtumas

Senojo brėžinio violetinė spalva ir objektų pavadinimai savaime neįrodo balkonų, laiptų, durų ar praeinamų angų. Šis šaltinių paketas nepatvirtina visų tokių projekcijų klasifikacijos. Kiekvieną keičiamą projekciją reikia sieti su konkrečia matoma konstrukcija; likusias palikti nepatvirtintas, o ne pervadinti pagal spalvą.

## Registracija ir tolesnis naudojimas

- Oficialus adresų įrašas **60145**: Liepojos g. 12; WGS84 `55.73226170336245, 21.12782972322828`.
- Vietinė pradžia LKS-94: `E=319522.4235013104`, `N=6181425.058791141`; `x=E−E₀`, `z=N₀−N`.
- Ortofoto bbox `[68,133,138,188]`, išvestis **1400×1100 px**; `px=(x−68)×20`, `py=(z−133)×20`. 20 px/m yra eksportavimo mastelis, ne patvirtinta natyvi nuotraukos raiška.
- [Kameros nuoroda](atlas-camera.txt) yra tikrai užfiksuotas atlaso URL. Atskirų dviejų kadrų ir šio vieno URL tikslus vienas su vienu susiejimas papildomai neužregistruotas.
- [source-manifest.json](source-manifest.json) saugo užklausas, registraciją ir šaltinių kontrolines sumas. [source-review.json](source-review.json) saugo išvadas, tikrumo ribas ir visų paketo įrodymų kontrolines sumas.
- [gis-selected-features.json](gis-selected-features.json) išlaiko originalius 40888, 49807 ir 478899 atributus bei LKS-94 žiedus. Nesusiję dideli GIS poligonai ir visa scenos konfigūracija neįtraukti.

**Šaltinių teikėjas:** Klaipėdos miesto savivaldybės GIS ir [3D atlasas](https://3d.klaipeda.lt/), su pačiuose 3D kadruose išsaugotomis teikėjų nuorodomis. Ortofoto paslauga vadinama `Ortofoto_2024_WM`; atsisiuntimo data nėra fotografavimo data. Paslaugos `copyrightText` tuščias, todėl šiame pakete nepriskiriama iš šaltinio nenustatyta bendra platinimo licencija. InGIS klasifikacija pateikiama su oficialaus dokumento nuoroda.

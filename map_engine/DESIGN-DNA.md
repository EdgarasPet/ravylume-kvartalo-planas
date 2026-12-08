# RAVYLUME Map Engine — galiojantis dizaino registras

## Vienas geometrijos šaltinis

**Dabartinį brėžinį apibrėžia tik [`planas/map.svg`](../planas/map.svg).**
[`registry.json`](registry.json) suteikia objektams vardus, paieškos sinonimus,
šaltinių pastabas, medžiagų vaidmenis ir darbo zonas. Registras nekopijuoja
poligonų, linijų, kreivių, parkavimo vietų arba pastatų kontūrų.

Pradinio importo metu registre užfiksuoti 881 `data-object-id` objekto
metaduomenys, šešios papildomos vardinės SVG detalės ir viso brėžinio sluoksnis.
Tai pradžios inventorius, o ne būsimo objektų skaičiaus apribojimas.
Ankstesnio `index.html` pradinio rinkinio panaudoti tik pavadinimai, tipai,
pastabos, šaltinių žymos ir vaidmenys. Jo geometrija nėra atsarginis šaltinis.

SVG koordinatės išreikštos metrais vietiniame plane. EPSG:3346 atskaitos pradžia
įrašyta registro `source.origin`; `x = easting − origin[0]`,
`y = origin[1] − northing`. Todėl SVG `y` didėja į pietus. Ši koordinatinė
atskaita pati savaime nepatvirtina kiekvieno nupiešto objekto tikslumo vietoje.

## Vardai, statusai ir objektų gyvavimo eiga

Esamo objekto metaduomenų pirmenybė: jo SVG `data-name`, `data-kind`,
`data-source-status`, `data-source`; tuomet registro įrašas tuo pačiu ID.
Naujam objektui įrašomi aiškūs SVG metaduomenys. Geometrija visais atvejais
skaitoma iš dabartinio SVG. Istorinis registro įrašas be gyvo SVG objekto
nereiškia, kad objektą reikia sukurti iš naujo.

| Statusas | Reikšmė |
| --- | --- |
| `historical-source` | Metaduomenys ar piešinio žyma siejami su ankstesniu planu, atlasu, ortofotografija ar įvardytu šaltiniu. Dabartinė būklė nepatvirtinama. |
| `user-drawing` | Naudotojo piešinys arba jo pasirinktas grafinis stilius. |
| `proposal` | Projektinis sprendimas, pavyzdžiui, siūlomas ženklinimas. Tai nėra faktinės būklės ar normų atitikties patvirtinimas. |
| `needs-verification` | Šaltinis arba detalė apytikslė, scheminė, nematuota ar nepakankamai aiški. |

Registras nenaudoja `verified` statuso. Pastabos iš ankstesnio rinkinio išsaugotos
kaip istorinis kontekstas, o ne naujas geometrijos matavimas. Bendrinius objektų
vardus skiria stabilus trumpas identifikatorius; neįrodytų adresų jiems
nepriskiriame. Papildomos esamos SVG detalės turi raktus `svg:<elemento-id>`.
`svg:map-drawing` yra sluoksnis, todėl neturi būti siūlomas kaip atskiras
fizinis objektas įprastoje paieškoje.

Pašalinus objektą, jo metaduomenys gali likti istoriniame registre. Įprastas
katalogas grąžina tik esamus SVG objektus. Atkūrimas, naujo objekto sukūrimas
ir pašalinimas yra atskiri peržiūrimi pakeitimai.

## Bendros medžiagos

Medžiagos siejamos su esamų SVG `pattern` aprašų ID. Pradiniame brėžinyje jų
yra 13. Tai esamo stiliaus inventorius: jis nekeičia nei spalvų, nei dangų
ribų. Registro `properties` fiksuoja faktinius SVG pasikartojimo dydžius,
pasukimą ir spalvas; šie dydžiai nėra statybos specifikacija.

| Vaidmuo | SVG aprašas | Taikymas |
| --- | --- | --- |
| Pėsčiųjų trinkelės | `walkway-bond` | Bendras takų ir pėsčiųjų prieigų raštas; pagrindas `#c8bfaa`, siūlės `#9a9485`. |
| Stovėjimo eilių trinkelės | `court-bond` | Stovėjimo paviršių raštas; atskiro objekto esamas atspalvis ir filtras išlieka. |
| Pravažiavimo trinkelės | `court-weave` | Bendras pravažiavimo raštas. |
| Rausva tako danga | `site-finish-pavement-_23df846c` | Esama rausva dviračių tako faktūra. |
| Tamsi kiemo danga | `site-finish-pavement-_234c5c64` | Esamas tamsios dangos variantas. |
| Krovos kiemo danga | `site-finish-pavement-_2362717a` | Esamas krovos kiemo paviršius. |
| Pagrindinė veja | `site-finish-lawn-_23819a78` | Bendras vejos smulkus raštas. |
| Veja su augalijos piešiniu | `surveyed-turf-819a78` | Esamas augalijos sluoksnis, naudojantis pagrindinės vejos raštą. |
| Vejos variantas | `site-finish-lawn-_23859c76` | Išlaikytas vejos atspalvis. |
| Vejos variantas | `site-finish-lawn-_23859d77` | Išlaikytas kitas vejos atspalvis. |
| Maximos stogas | `maxima-seams` | Esamos stogo plokštumos siūlės. |
| Papildomo stogo faktūra | `grain-roof-ce1-finish` | Esama stogo paviršiaus faktūra. |
| Rytinė stogo faktūra | `grain-roof-ce1-east` | Esamas tos faktūros variantas. |

Gretimi pėsčiųjų paviršiai naudoja bendrą `walkway-bond` aprašą pasaulio
koordinatėse. Taip išlaikomas vienodas rašto mastelis ir kryptis. Esamas SVG
pasikartojimas yra 0,20 × 0,20 m, pasukimas 4,5°. Stovėjimo ir pravažiavimo
raštų pasikartojimas yra 0,80 × 0,80 m; jų pasukimai atitinkamai 3,625° ir
48,625°. Šių reikšmių negalima automatiškai prilyginti konkrečios vietos
parkavimo eilių ašiai.

Ženklinimo, bortelių ir pavienių detalių spalvos, kurios SVG įrašytos tiesiogiai,
lieka atitinkamų objektų savybėmis. Vien dėl bendro medžiagos pavadinimo
neperrašome individualių spalvų ir nepaverčiame visų dangų viena medžiaga.
Keičiant bendrą `pattern`, pakeitimo peržiūroje turi matytis jo naudotojai:
toks pakeitimas gali paveikti daugiau negu vieną darbo zoną.

## Mažojo kiemo projektiniai parametrai

2026-12-08 Edgaro „Go all in“ pavedimu pasirinktas **11 vietų pasiūlymas:
4 įprastos vakaruose, 6 rytuose ir viena A tipo vieta vakaruose**.
Tai pakeičia 2026-12-07 5 + 5 variantą. Visi matmenys yra projektiniai;
realių sąlygų ir visos teisės aktų atitikties jie nepatvirtina.

Vienas vietinis projektavimo rėmas: pradžia `[62.759, 271.847]`, ašies
posūkis 4,3°. U didėja į rytus, V į pietus. Visos įprastos vietos
po 2,50 × 5,00 m; centrinis pravažiavimas tarp jų 6,20 m, ties A vieta 6,00 m.
A automobilio dalis 3,50 × 5,20 m, šoninis išlipimas 1,50 m, galinis 3,00 m.
Bendras rezervas 5,00 × 8,20 m, automobilis statomas galu į vakarus.
Autoritetinis tikslios geometrijos šaltinis visada yra dabartinis SVG.

A galinis išlipimas naudoja esamą bendrą taką ir konteinerių prieigos dangą.
Ilga galinė rampa gali laikinai užimti tako plotį. Tai sąlyginis pasiūlymas,
kurio nuolydžiai, aukščiai, realus maršrutas iki reikalingo įėjimo ir
naudojimo suderinimas dar tikrintini. A vietoje nėra ratų ribotuvo ar
pakelto borto galiniame išlipime. Privažiavimas patikrintas vienu konkrečiu
transporto modeliu, ne visomis transporto priemonėmis.

Šiaurės rytuose vienas 20,68 m² žemas želdynas pakeičia išskaidytas galų
saleles. Palyginamų vidinių želdynų plotas mažėja nuo 25,82 m²; išorinės
vejos ir keturi projektiniai medžiai nesikeičia. Pietiniuose eilių galuose
paliekamos 0,70 m lygios išlipimo dangos be krūmų ir borto, rytinės eilės
šiaurėje — 0,60 m laisvas pakraštys. Konteinerių platforma derinama prie
bendros trinkelių paletės, išsaugant šešis konteinerius ir jų 24 figūras.

Darbo kontūras, 22 saugomos atramos ir penkios jungtys nekinta. Perėja
išlieka ankstesnė; papildoma nekuriama. Dabartinis kontūras apima ankstesnį
pietinės ribos pastūmimą, kuris tebėra nepatvirtintas pagal realius sklypus.
Šio etapo ribos neplečiamos.

Sprendimo variantai, matavimų ribos ir teisiniai šaltiniai saugomi
[KL-Z001 peržiūroje](reviews/KL-Z001-2026-12-08.md).
[`PARKING-DNA.md`](../PARKING-DNA.md) yra ankstesnių bandymų istorija;
jo 24 × 24 m, 6 + 6 V70 schema nėra galiojantis generavimo šablonas.
Kitos zonos projektuojamos pagal savo kontūrus ir sąlygas, nekopijuojant
šio kiemo absoliučių koordinačių ar vietų skaičiaus.

## Darbo zonos ir priklausomybės

`zones[].bbox` yra **paieškos ir kameros aprėptis**. Tikslią projektavimo
ribą turinti zona naudoja `boundary_ref` į `planas/map.svg` aprašų kontūrą;
jos bbox apskaičiuojamas iš šio kontūro. Registre koordinatės nekopijuojamos.
Senos sritys be `boundary_ref` lieka paieškos langais. Jų stačiakampiai
nesukuria dangos ar teisės ją keisti.

2026-12-08 įvedamas pirmasis pilotas **KL-Z001 — Mažojo kiemo aikštelė**.
Darbo kontūras paimtas iš jau paskelbto aikštelės pasiūlymo išorinės ribos;
jis apima ankstesnę pietinio krašto pertvarką ir jos neįteisina realioje vietoje.
Ribos santykis su realia teritorija ir kadastru lieka `needs-verification`.
Zonų sistemos įvedimas pats geometrijos nekeitė; vėlesnis 11 vietų pasiūlymas
aprašytas aukščiau ir įgyvendinamas atskiru audituotu pakeitimu.

Zona paveldi profilį `ravylume-klaipeda-courtyard`: bendros pėsčiųjų
trinkelės `walkway-pavers`, parkavimo trinkelės `parking-pavers`, pravažiavimo
danga `drive-pavers`, veja `lawn-main`. Vietų skaičius, takų ir pravažiavimo
matmenys parenkami konkrečiam kontūrui; dabartiniai 4 + 6 ir A vieta nėra universalus
generavimo šablonas. Šablonų šeima saugo projektavimo principą ir jo taikymo
sąlygas. Jos būsimas pritaikymas turi savą peržiūrą ir patikras.

Privalomi kontūro/atramos apribojimai ir nepatikrinti teisiniai klausimai
laikomi atskirai. Kiekvienas taikytinas teisinis patikrinimas turi konkretų
šaltinį, redakciją, taikomumą ir įrodymą. Kol to nėra, rezultatas žymimas
`unchecked`; numatytasis braižymo matmuo nepervadinamas teisės norma.
Zonų sutartis, jungtys ir tolesnė eiga aprašyta [ZONES.md](ZONES.md).

Pradiniai `constraints` įrašai fiksuoja tik SVG nuorodų faktus: kuris objektas
naudojo konkretų aprašą ir kuris aprašas priklausė nuo kito. Šie įrašai turi
`type: dependency` ir `enforcement: report-only`, taip pat pradinio SVG
kontrolinę sumą. Jie padeda parodyti pakeitimo poveikį. Jie nereikalauja
judinti visų susietų objektų kartu, neįrodo bendros fizinės kraštinės ir
nepakeičia dabartinio SVG nuorodų analizės.

Pradiniame importuotame registre nėra išgalvotų bendrų kraštinių, susikirtimų, minimalaus
takų pločio, atstumų iki pastato ar automatiškai užrakintų objektų taisyklių.
Privaloma geometrijos priklausomybė pridedama tik turint konkrečią atramą ir
aiškų pakeitimo tikslą.

## Naujų objektų užklausų kūrimas

`map_engine.drawing.make_request(repo, spec)` iš aiškios JSON specifikacijos
sukuria vieną `add_object` pakeitimo užklausą. Funkcija **nekeičia SVG ar
registro**. Užklausa toliau eina į bendrą pakeitimų peržiūros eigą.

Bendri laukai: `type`, naujas `id`, `name`, `kind` ir netuščias `source`.
`status` galima nurodyti aiškiai; praleidus naudojamas `proposal`.
`parking-row` visada lieka `proposal`, o jo numatytasis `kind` yra `parking`.
Koordinatės pateikiamos vietinėje SVG sistemoje metrais; nacionalinės
koordinatės automatiškai nekonvertuojamos.

| Tipas | Geometrijos laukai | Apdaila |
| --- | --- | --- |
| `polygon` | `points`: bent trys paprasto poligono viršūnės | Privalomas esamas `material_id`; numatytoji kraštinė nematoma. |
| `polyline` | `points`: bent du skirtingi gretimi taškai | `stroke`, `stroke_width`; numatytasis dažų plotis 0,12 m. |
| `rectangle` | `center`, teigiami `width`, `depth`; pasirinktinai `angle` | Privalomas esamas `material_id`; numatytoji kraštinė nematoma. |
| `parking-row` | `center`, sveikas `count`, privalomas paprastas `footprint`; pasirinktinai `width`, `depth`, `line_width`, `angle` | Numatytoji medžiaga `parking-pavers`; baltas ženklinimas. |

`angle` matuojamas laipsniais pagal laikrodžio rodyklę SVG sistemoje, kurioje
`y` didėja žemyn. Be pasukimo eilė auga išilgai `x`, vietų gylis eina išilgai
`y`; atvira stovėjimo eilės pusė yra teigiamos vietinės `y` kryptimi.
`width` reiškia vienai vietai skirtą žingsnį, o ne tarpą be dažų.
Eilės ilgis yra `count × width`.

Pavyzdys, sukuriantis tik peržiūrimą trijų vietų projektinę užklausą:

```json
{
  "type": "parking-row",
  "id": "proposal-row-a",
  "name": "Projektinė eilė A",
  "source": "Aiškiai pateiktas projektinis darbo kontūras",
  "status": "proposal",
  "center": [75, 283],
  "count": 3,
  "width": 2.5,
  "depth": 5,
  "line_width": 0.12,
  "angle": 0,
  "material_id": "parking-pavers",
  "footprint": [[71.25, 280.5], [78.75, 280.5], [78.75, 285.5], [71.25, 285.5]]
}
```

Parkavimo numatytosios reikšmės: 2,50 m žingsnis, 5,00 m gylis ir 0,12 m
dažai. Naudotos reikšmės užfiksuojamos naujo SVG objekto `data-proposal-*`
metaduomenyse ir užklausos paaiškinime. Tai vienos eilės projektinis įrankis,
kuris savaime nekuria dviejų eilių, pravažiavimo ar manevravimo trajektorijos.

Eilės paviršius ir viso pločio ženklinimas turi tilpti pateiktame `footprint`.
Tikrinami ne tik kampai ar apimantis stačiakampis, bet ir kraštinių tarpai,
todėl įgaubto kontūro išpjova negali būti ignoruojama. Netelpanti eilė
atmetama: vietų skaičius, plotis, gylis ir aplinkiniai kontūrai automatiškai
nekeičiami. Šis patikrinimas nevertina įvažos, manevrų, kitų objektų
užėmimo, nuolydžio ar normų atitikties; tie klausimai sprendžiami konkretaus
pakeitimo peržiūroje.

Ženklinimo spalva `#faf4df`, įprastos bortelio linijos `#bcb9ae`. Bendram
`polyline` naudojami apvalūs linijos galai ir sujungimai; `stroke_width`
lieka metrinis, nepriklausomai nuo peržiūros priartinimo. Parkavimo dažai
braižomi užpildytomis juostomis eilės viduje, kad jų storis neišsikištų už
patikrintos ribos. Pasaulio koordinačių medžiagų raštai išlieka bendri,
nes pasukami taškai, o ne visa medžiagos koordinačių sistema.

V1 priima iki 2 000 vieno kontūro viršūnių ir iki 250 vienos eilės vietų.
Koordinatės bei skaitinės reikšmės turi būti baigtinės, ne didesnės kaip
10⁹ absoliučiąja verte. Tai skaičiavimo ribos, ne vietos projektavimo normos.
Susikertantys, pasikartojantys ar išsigimę poligonai, neigiami matmenys,
nežinomos medžiagos ir pasikartojantys objektų ID atmetami.

## Registro patikra

```bash
python -m unittest discover -s tests -p 'test_map_registry.py'
python -m unittest discover -s tests -p 'test_map_drawing.py'
```

Patikra apima pradinio 881 metaduomenų rinkinio pilnumą, gyvų SVG objektų
metaduomenis, papildomų ID kilmę, statusus, darbo zonų formatą, medžiagų
aprašų nuorodas ir priklausomybių vientisumą. Ji neapriboja būsimo SVG iki
881 objekto. Nauji objektai su savo SVG metaduomenimis ir sąmoningai
pašalinti objektai yra leidžiama katalogo gyvavimo dalis.

Registro testas nėra vizualios kokybės ar faktinės vietos būklės patvirtinimas.
Pakeitus geometriją arba bendrą stilių, tikrinamas dabartinis SVG ir konkretaus
pakeitimo vaizdas.

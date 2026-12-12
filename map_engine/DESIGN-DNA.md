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

2026-12-08 pagal Edgaro patvirtintą koncepciją pagrindiniame SVG pritaikyta
**13 vietų schema: 4 įprastos vakaruose, 8 rytuose ir viena A tipo rezervacija**.
Šiaurinės lygiagrečios vietos pašalintos. Šio varianto faktai ir ribos pateikiami
[13 vietų peržiūroje](reviews/KL-Z001-concept13-2026-12-08.md),
[aprėpties audite](reviews/KL-Z001-concept13-scope-2026-12-08.json) ir
[išsaugojimo patikroje](reviews/KL-Z001-concept13-preservation-2026-12-08.json).
Tai projektinis 2D sprendinys, ne faktinės būklės ar statybos atitikties patvirtinimas.

Vienas vietinis projektavimo rėmas: pradžia `[62.759, 271.847]`, ašies
posūkis 4,3°. U didėja į rytus, V į pietus. Visos 12 įprastų vietų yra
2,50 × 5,10 m. Vakarinė eilė užima U8,00–13,10 ir V10,05–20,05;
rytinė – U19,10–24,20 ir V0,05–20,05. Tarp jų lieka 6,00 m centrinis
pravažiavimas. Šie dydžiai yra šio piloto parametrai, ne universalios
kitų kiemų geometrijos ar teisės normos.

A automobilio dalis U7,90–13,10, V6,60–10,00 yra 3,40 × 5,20 m.
Bendras rezervas U4,90–13,10, V5,10–10,00 yra 4,90 × 8,20 m;
šoninei prieigai palikta 1,50 m, galinei – 3,00 m. Galinė prieiga bendra
su pėsčiųjų maršrutu; tie patys plotai nesumuojami kaip atskiros
nesikertančios juostos. A rezervacijos poreikis visame objekte, tinkama
vieta prie aptarnaujamo įėjimo ir visas prieinamas maršrutas dar nepatvirtinti.

Galiniai bortai dedami už automobilių stačiakampių: vakaruose U7,85–8,00,
rytuose U24,20–24,35. Naujų baltų galinių linijų ir ratų ribotuvų nėra;
vietas skiria 0,12 m pločio ženklinimas. Pietinė automobilių vietų briauna
yra V20,05, už jos 0,15 m bortas iki V20,20. Toliau išlieka veja su
konkrečiomis pėsčiųjų jungtimis; centrinė manevravimo kišenė į pietinę veją
nepratęsta.

Vakarinis 1,80 m projektinio pločio takas jungia saugomą šiaurinę prieigą,
A galinį rezervą, keturių vietų eilę ir seną pietinį įstrižą taką.
Ties vakarine įvaža jo danga tęstinė; vien ši danga nereiškia pėsčiųjų
prioriteto, pakeltos perėjos ar patvirtintų aukščių. Už įprastos vakarinės
eilės laisvas tako ruožas yra U6,05–7,85. Nuo aikštelės kampo iki
pietinio tako išėjimo abu bortai eina tiesiai ir lygiagrečiai.
K48 perkėlė angą palei tą pačią V23 ribą. Angos ilgis palei ribą
yra 2,220 m, statmenai matuojamas tarpas tarp bortų ašių 1,453 m,
o tarp vidinių kraštų apie 1,303 m. Išėjimo galai išsaugoti.
Tai brėžinio matmenys. Prieinamumas vietoje nepatvirtintas.

Rytinis takas U24,35–26,15 tęsiasi nuo V0,00 iki V20,20 ir turi 1,80 m
dangos plotį už galinio borto, įskaitant visą paskutinės vietos galą.
Atkurtas jo tęstinumas su saugomomis šiaurės rytų ir vidurine rytine
jungtimis; maršrutas neina per užimtų parkavimo vietų plotą. Apatinė
jungtis pasuka į rytus iki U29,65 ir prisitaiko prie tikro saugomo e851
borto šiaurinio dažo krašto bei matomo išorinio tako. Nauja danga tik savo
konkrečiame plote uždengia ankstesnio želdyno ir jo nereikalingų bortų
fragmentus; likusios išorinės geometrijos neperprojektuoja.

Šeši konteineriai ir jų platforma, pastatai, pagrindinė gatvė, keturi
projektiniai medžiai, visos 24 saugomos atramos ir penkių deklaruotų
jungčių geometrija išsaugomi. Konteinerių naudojimo pusė lieka vakaruose,
nuo pagrindinės gatvės; realus laisvas plotis ir aptarnavimo sąlygos
vertinami atskirai nuo centrinio pravažiavimo pločio.

Dabartinis redagavimo apvalkalas
`zone-kl-z001-13-space-walk-envelope-20261208` apima 597,022184427 m².
Palyginti su ankstesniu darbo apvalkalu, pridedama tik 9,191101600 m²
konkretaus rytinio pėsčiųjų tako dažo. Pirminė `zone-kl-z001-boundary`,
ankstesnis `zone-kl-z001-kerb-edit-envelope-20261208` ir deklaruotas
fizinės aikštelės kontūras išlieka. Tai darbo aprėptis, ne kadastrinės
arba parkavimo teritorijos plėtra. Nematomas parengimo įvykis –
`event-20261208T181219Z-d8af27ce76364719`; pagrindinio išdėstymo apply –
`event-20261208T181925Z-52d44edba2d8487a`. Šešios privalomos politikos ir
`required` enforcement nepakeisti. Šie įvykiai savaime nepatvirtina viešo paskelbimo.

Atskiroje šios koncepcijos analizėje patikrinti 26 atvykimo ir išvykimo
maršrutai vienam 4,5 × 1,8 m kėbului su 0,10 m rezervu, laikant kitas
vietas užimtomis. Kai kuriems atvykimams reikia trijų krypties pakeitimų.
Tikslūs parkavimo stačiakampiai perkelti į pagrindinį variantą; jo galutinės
geometrijos ir išsaugojimo patikros įrodymai registruojami atskirai.
Modelio pradžia yra aikštelės viduje: posūkis iš pačios gatvės,
mikroautobusas ir aptarnavimo transportas šiuo modeliu nepatikrinti.
Ši analizė nepatvirtina viso objekto prieinamumo ar teisės aktų atitikties.

[COURTYARD-DNA siūlomas standartas](benchmarks/COURTYARD-DNA.md) saugo darbo
principus, o `planas/map.svg` išlieka tikslios geometrijos šaltinis.
Ankstesnių variantų trajektorijos, plotai ir vizualiniai balai automatiškai
neperkeliami šiam išdėstymui. Kompozicijos balas nėra teisinės ar realios
įrengimo parengties patvirtinimas.

Istorija išsaugota: [12 vietų dangų kontūro variantas](reviews/KL-Z001-user-contour-2026-12-08.md),
[jo aprėpties auditas](reviews/KL-Z001-user-contour-scope-2026-12-08.json),
[ankstesnis 12 vietų etalono pasiūlymas](reviews/KL-Z001-benchmark-2026-12-08.md),
[ankstesnis 13 įprastų vietų variantas](reviews/KL-Z001-clean-edges-2026-12-08.md),
[14 vietų variantas](reviews/KL-Z001-capacity-2026-12-08.md) ir
[11 vietų variantas](reviews/KL-Z001-2026-12-08.md).
Ankstesni 55,6897 m² fizinio kontūro sumažinimo ir 3,24458 m² senų bortų
redagavimo apvalkalo dydžiai priklauso tų etapų istorijai, ne dabartiniam
13 vietų pakeitimui. `PARKING-DNA.md` ir jo 24 × 24 m schema nėra galiojantis
šablonas. Kitos zonos projektuojamos pagal savo kontūrus ir sąlygas,
nekopijuojant šio kiemo absoliučių koordinačių ar vietų skaičiaus.

## Darbo zonos ir priklausomybės

`zones[].bbox` yra **paieškos ir kameros aprėptis**. Tikslią projektavimo
ribą turinti zona naudoja `boundary_ref` į `planas/map.svg` aprašų kontūrą;
jos bbox apskaičiuojamas iš šio kontūro. Registre koordinatės nekopijuojamos.
Senos sritys be `boundary_ref` lieka paieškos langais. Jų stačiakampiai
nesukuria dangos ar teisės ją keisti.

2026-12-08 įvedamas pirmasis pilotas **KL-Z001 — Mažojo kiemo aikštelė**.
Pradinis darbo kontūras paimtas iš paskelbto aikštelės pasiūlymo išorinės ribos;
jis apima ankstesnę pietinio krašto pertvarką ir jos neįteisina realioje vietoje.
Ribos santykis su realia teritorija ir kadastru lieka `needs-verification`.
Zonų sistemos įvedimas pats geometrijos nekeitė. Vėlesni aikštelės variantai
įgyvendinami atskirais audituotais pakeitimais pagal naujus pavedimus.

Zona paveldi profilį `ravylume-klaipeda-courtyard`: bendros pėsčiųjų
trinkelės `walkway-pavers`, parkavimo trinkelės `parking-pavers`, pravažiavimo
danga `drive-pavers`, veja `lawn-main`. Vietų skaičius, takų ir pravažiavimo
matmenys parenkami konkrečiam kontūrui; dabartinis 4 + 8 + A išdėstymas nėra universalus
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
| `wall-threshold` | `kind="door"`, `building`, `wall_start`, `wall_end`, `offset`, `width` | Abu galai turi sutapti su vienos tiesios pastato sienos viršūnėmis. Atstumas iki durų vidurio matuojamas nuo pirmo galo. Slenkstis glaudžiamas iš lauko pusės. |
| `parking-row` | `center`, sveikas `count`, privalomas paprastas `footprint`; pasirinktinai `width`, `depth`, `line_width`, `angle` | Numatytoji medžiaga `parking-pavers`; baltas ženklinimas. |

Dabartiniame plane kiekvienos fizinės angos staktos galai apibrėžti metrine `data-door-axis` ašimi. Bendras 2D simbolis braižomas ties ant tos ašies nurodytais galais. `wall-threshold` šią ašį apskaičiuoja iš pastato sienos, angos pločio ir atstumo nuo kampo. Pasirinktinis `opening_type` nurodo paprastą angą (`plain`), slankiąsias duris (`sliding`), po stogu rodomas duris (`covered`) arba krovos vartus (`loading`). Numatytoji paprasta anga tinka ir kai varstymas nežinomas. Stogelių ir rampos pusę žyminčios slinkimo rodyklės lieka lygiagrečios fasadui. Istorinė geometrija, aprašas ir šaltinio statusas saugomi SVG. Peržiūroje visus keturis variantus sukuria viena funkcija, įkeliant planą arba jam atsinaujinus.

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

## KL-Z001 A etapas — platesnė kiemo aplinka

2026-12-08 į pagrindinį SVG pritaikyta peržiūrėto vektorinio etalono
aplinka: keturi šiauriniai želdynai ir trys papildomi projektiniai medžiai.
Naudojami esami vejos, takų bei bortų medžiagų aprašai ir esamo kiemo
medžių piešinys. 4 + 8 + A parkavimo schema, pastatai, gatvė, konteineriai,
keturi ankstesni medžiai ir penkios jungtys išlieka.

Vieno fizinio borto naujos dalys yra 0,15 m pločio ir telpa želdyno
viduje. Pirmų dviejų želdynų tarpas lieka 1,80 m. Ketvirtas šiaurinis
želdynas išlaiko 2,40 m projektinį tarpą nuo gatvės. Techninio pastato
rytinis dangų plyšys uždarytas tiksliu atlaisvintos ankstesnės dangos
užpildu; naujas lygiagretus bortas nepridėtas. Durų prieigai naudojama
esama tako danga.

D140 pirmos šakos geometrija nepakitusi; antros šakos galas sutrumpintas
iki U14,45. Po audituoto pritaikymo atkurta viso objekto apsauga ir
palikti du papildomi pirmos šakos ID. Dabartinės 26 saugomos atramos,
du pastatų footprint, šešios privalomos politikos ir penkios jungtys
aprašyti [aprėpties audite](reviews/KL-Z001-stage-a-scope-2026-12-08.json).

Dabartinis `zone-kl-z001-stage-a-edit-envelope-20261208` apima
765,151347 m². Papildomi 168,129163 m² ir keturi deklaruoti 0,02 m
techniniai koridoriai yra redagavimo aprėptis; jie nekuria fizinių takų
ir neplečia parkavimo ar kadastrinės teritorijos. Ankstesnės trys ribų
definitions paliktos. Geometrijos, vaizdo ir paskelbimo būsena pateikiama
[A etapo peržiūroje](reviews/KL-Z001-stage-a-surroundings-2026-12-08.md).

## KL-Z002 B etapas — rytinės aikštelės šiaurinis galas

2026-12-08 pritaikytas ilgos „Maximos“ rytinės aikštelės B pasiūlymas:
**19 + 19 vietų**, esama 4,989952 m pravažiavimo juosta, šiaurėje nauja
6,00 m laisvo gylio ir 14,641913 m laisvo pločio manevravimo galva.
Pritaikymo ir paskelbimo būsena registruojama
[B etapo peržiūroje](reviews/KL-Z002-stage-b-north-end-2026-12-08.md);
paskelbimas užbaigtas, vieši SVG baitai ir gyvas Chrome vaizdas patikrinti.

Esamos vietų dangos, 36 skyrikliai ir 49,390833 m eilių ilgis išsaugomi.
Vietos gylis 4,975980 m, žingsnis apie 2,60 m. Šie konkretaus brėžinio
matmenys nėra bendroji naujų aikštelių norma. Galvos 0,15 m bortas telpa
jos išorinės dangos viduje; išorinis šiaurinis kampas R1,00, vidinis R0,85.
Esamas `court-concrete-north` naudojamas naujam viengubam galvos perimetrui,
jo kojos susiejamos su esamais šoniniais bortais.

1,80 m pėsčiųjų jungtis eina už manevravimo galvos ir per tokio pat pločio
angą pasiekia jos kraštą. Ji jungiasi su esamu įstrižu taku. Galvos danga
naudoja esamą `court-weave`, tako danga — esamą pėsčiųjų medžiagą;
bendri definitions nekeičiami. Importuotas istorinis jungties bortas
paliekamas tikslus, o projektinė danga vietiškai uždengia jungties pėdsaką.
Šio vaizdavimo negalima aprašyti kaip istorinio SVG borto iškirpimo.
Durų žymekliai ir jų tikrintinas statusas išsaugomi.

[Ribotas manevrų modelis](reviews/KL-Z002-stage-b-maneuver-2026-12-08.json)
patvirtino vieną apsisukimo ir keturias pirmų vakarų bei rytų vietų
atvykimo/išvykimo trasas tikroje kandidato laisvoje geometrijoje. Vienas
4,50 × 1,80 m kėbulas, 2,70 m ratų bazė ir 4,20 m galinės ašies spindulys;
likusios vietos užimtos. Nepriklausomoje 8 460 padėčių patikroje išlaikytas
0,10 m rezervas ir papildomas 0,011 m tarpinių padėčių apgaubimas.
38 nupieštos vietos nereiškia 38 atskirai patikrintų manevrų. Modelis
nevertina gatvės posūkio, didesnio transporto, durų atidarymo ir nuolydžių.

[Modelio failai](reviews/KL-Z002-stage-b-model-2026-12-08/),
[aprėpties auditas](reviews/KL-Z002-stage-b-scope-2026-12-08.json) ir
[išsaugojimo auditas](reviews/KL-Z002-stage-b-preservation-2026-12-08.json)
saugo prielaidas bei atkuriamus įrodymus. B darbo apvalkalas apima
423,815923 m², turi 720 taškų ir neturi techninių jungiamųjų koridorių.
Saugoma 12 atramų, vienas konkretus SVG „Maximos“ pastato kontūras, dvi jungtys
ir šešios politikos. KL-Z001 A geometrija išlieka.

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

## C etapas — šiaurinės eilės galai ir vietinės dangų faktūros

2026-12-08 pagrindiniame SVG pritaikyti trys tikslūs „Maximos“ aplinkos
pataisymai: `row33-0` galai iki esamų bortų ir dviejų dangų `fill` į
esamą `site-finish-pavement-_2362717a` raštą. Šiaurinė eilė išlaiko
16 vietų, 15 skyriklių, tą patį `court-bond` ir jo fazę; papildyta tik
8,9537818044 m² galų danga. Bortų piešinys ir visi ankstesni dangos plotai
išsaugoti. Pietinis praplatėjimas bei krovos įvaža išlaiko tikslius kontūrus.

Bendrų medžiagų aprašų nekeista: vientisumas atkurtas priskiriant esamą
pasaulio koordinatėse veikiantį raštą konkretiems objektams. Įėjimų,
laiptų ir kitų istorinių detalių tikrumas naujai nepatvirtinamas.
[C etapo peržiūra](reviews/C-maxima-finishes-2026-12-08.md) saugo pritaikymo
ir užbaigto publikavimo įrodymus; vieši SVG baitai ir gyvas Chrome patikrinti.

## D etapas — šiaurinis pastatas ir aikštelės

2026-12-09 pritaikytos 17 + 7 projektinės 2,50 × 5,10 m vietos su
26 skyrikliais, esamomis `court-bond` trinkelėmis ir 0,12 m ženklinimu.
Priekyje patikrintos 5,25 ir 6,00 m statinės laisvos juostos; atėmus
visus faktinius eilių dangų poligonus lieka vientisas 1 348,3413 m² plotas.
Ši geometrijos patikra yra atskira nuo automobilių posūkių modelio.

Trys užpildai užbaigia 273,5439285 m² kiemo ir pėsčiųjų dangų esamose
briaunose. Naudojami esami raštai; pastatų kontūrai ir šaltinio išorinė
aprėptis išsaugoti. `door-turgus` lieka `needs-verification` redakcine
anotacija su išsaugota vidine geometrija, galutiniame vaizde paslėpta.

[D peržiūra](reviews/D-north-building-2026-12-09.md) saugo pritaikymo,
geometrijos, išsaugojimo ir vietinių patikrų įrodymus.
D publikavimo priėmimas užbaigtas: vieši SVG baitai ir gyvas Chrome sutampa su patikrintu D šaltiniu.

## Dviračių tako atšakos

Ortofotografija ir atlasas padeda nustatyti gatvės angą, kliūtis ir važiavimo kryptis. Tikslią projektuojamo posūkio formą apskaičiuojame pagal tako plotį ir gretimų trasų kryptis. Prie pervažos ašis statmena angai, o įsiliejimo gale jos liestinė sutampa su pagrindinio tako važiavimo kryptimi. Abiejų kraštų posūkyje reikia tiek vietos, kad jie nesusikirstų. Ties gatvės briauna matuojamas plotis statmenai judėjimui. Jei vietos trūksta, generatorius pažymi konfliktą peržiūrai. [Vakarinės atšakos pavyzdys](reviews/K38-2026-12-11/README.md).

## K63 · Dviračių takas ir šaligatvis pagal vieną ašį

`make` priima `cycle-corridor` pasiūlymą. Žemiau pateikti bandymo taškai metrais.

```json
{
  "type": "cycle-corridor",
  "id": "auto-track",
  "name": "Bandymas",
  "source": "Bandymas",
  "points": [[0, 0], [20, 0], [20, 20], [40, 20]],
  "cycle_width": 2.5,
  "walk_width": 2.0,
  "walk_side": "right",
  "radius": 6.0
}
```

- Ašies kryptį nustato taškų tvarka. SVG koordinačių sistemoje Y didėja žemyn. `right` reiškia dešinę judant ašimi, `left` reiškia kairę. `placement` numatytai yra `district`, o naujai teritorijai už pradinio kontūro naudojama `extension`. Jungtis tarp abiejų sluoksnių reikia patikrinti atskirai.
- Tiesės ir liestiniai lankai lemia abi dangas, tris bortų ašis bei ženklinimo ritmą. Bendras kraštas turi sutapti. Galai lieka atviri. Pilnų 0,8 m brūkšnių žingsnis yra 4 m. Per ankštas spindulys ar susikirtimas atmetamas. Tai projekto parametrai.
- `cycle-corridor-v1` saugo ašį, matmenis ir sugeneruoto objekto kontrolinį kodą. Galima atkurti trūkstamą numeruotą brūkšnį ir mažą iki 75 mm tos pačios struktūros taškų nuokrypį. Nauja anga, pakitusi struktūra, rankinis stilius ar saugomas sluoksnis reikalauja peržiūros. Istorinių takų geometrija vertinama jų esamomis taisyklėmis.
- Stovėjimo ženklinimą generuok iš to paties `parking-row-v1` profilio, kurį naudoja brėžinio patikra. Vien tik laisvas plotas negali pagrįsti naujos vietos. K63 iš jau nubraižytų eilių gali automatiškai atkurti dvi mažojo kiemo eiles su atskirai sunumeruotais langeliais.

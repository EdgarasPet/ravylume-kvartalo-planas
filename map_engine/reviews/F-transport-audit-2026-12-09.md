# F — bendras automobilių judėjimas ir aptarnavimas

Data: 2026-12-09. **Būsena: šaltinių pataisos pritaikytos; visas F manevrų auditas vyksta. F dar nepriimtas 9/10.**

Pradinė versija: `f35f49152bfcd51844b21d3dd1c176a03efc0ea0`, SVG
`ebc810d1217f27d06023dad09c126316a421dad882a774f9b5ed62bfd6f75779`.
Dabartinis pataisytas SVG:
`c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0`.

## Iš anksto apibrėžta apimtis

Vertinamas visas esamas automobilinis tinklas originalaus kvartalo apskritimo ribose: abi Liepojos įvažos, vakarinė įvaža, šiaurinis / D kiemas, išorinė įstrižoji juosta, vidinė vakarinė aikštelė, pietinė gatvė, A ir B jungtys, krovos prieiga bei gyventojų konteinerių gatvės pusė. Šaltinio aprėpties krašte kelio tęsinys laikomas išėjimo portalu, o ne išgalvotu akligatviu. Pradinis apimties ir tikros naršyklės būklės įrašas yra [F-scope-and-baseline-2026-12-09.json](F-scope-and-baseline-2026-12-09.json).

Parkavimo vietos laikomos užimtomis. Konkretaus A parkavimo manevro metu vienintelė išimtis yra tikrinama vieta. Tikrinamas visas transporto apvalkalas, galinės ašies kreivumas ir tarpinis judesys. Vien trajektorijos centro linija arba paieškos žodis „rasta“ nėra priėmimas. Netikrinamas kiekvienos senos kvartalo parkavimo vietos individualus įparkavimas; jų užimti plotai lieka kliūtimis.

## Pataisyti du konkretūs šaltinių neatitikimai

### Du krovos kiemo konteineriai

[Oficialus 2024 ortofoto](F-source-2026-12-09/ortho2024-loading.png) ir [tikras 3D atlaso kadras](F-source-2026-12-09/atlas-loading.jpg) rodo du atskirus atvirus konteinerius. Ankstesnis SVG turėjo tik vieną per trumpą pietinį objektą. Patikslintas pietinio objekto ir jo vidaus kontūras; pridėtas šiaurinis. Išlaikyti esami prislopinti žali dažai ir senų objektų ID.

Kontūrai atitinka matomas istorinio vaizdo projekcijas, o ne geodeziškai išmatuotus grunto pėdsakus. Manevrų jautrumo scenarijuje naudojamas kiekvieną kontūrą apimantis stačiakampis su papildoma 0,25 m juosta. Ši juosta yra aiški projekto prielaida, ne fotografijos tikslumo garantija. [Projekcijų duomenys](F-container-projections-2026-12-09.json) ir [nepriklausomas auditas](F-container-independent-review-2026-12-09.json) išsaugo tikslias ribas.

### Atvira vakarinės įvažos burna

[Registruotas ortofoto](F-source-2026-12-09/ortho2024-west-mouth.png) ir TOPO asfaltinės gatvės `472846` plotas nepatvirtina ankstesnės ištisinės skersinio borto grafikos. Tiesioginio seno ekrano pikselių storio brūkšnio slėpimo draft zonų patikra nepriėmė. Tas draft nepritaikytas; [atmetimo įrodymas](F-west-curb-guard-blocker-2026-12-09.json) išsaugotas.

Pritaikytas kitas, baigtine metrine geometrija patikrinamas sprendimas: **127,1034 m² esamos asfalto dangos ir tikslaus balto ženklinimo atkūrimas** siaurame įvažos fragmente. Naujo ploto už esamų dviejų dangų sąjungos yra **0 m²**. Naudojami tie patys dažai ir tas pats pasaulio koordinatėse išdėstytas asfalto raštas. Keturi originalūs balti kontūrai pakartoti tiksliai, o jų apkirpimas turi 0,02 m persidengimą ant tokio paties seno balto dažo, kad neliktų antialias siūlės.

Senos NSS linijos keliai, dažai ir matomumo atributai nepakeisti; patikslinti tik jos šaltinio metaduomenys. Naujas dangos fragmentas uždengia klaidingą grafiką peržiūrėtose kamerose. Tikras šiaurės rytų borto tęsinys ir pietvakarių lenktas bortas išliko. Tai nėra seno brūkšnio matematinis ištrynimas visais teoriškai galimais ekrano masteliais: labai mažas drobės dydis prie maksimalaus atitolinimo turi aiškiai užrašytą ribą. [Geometrijos auditas](F-west-restoration-geometry-2026-12-09.json) ir [nepriklausomas patikrinimas](F-west-restoration-independent-review-2026-12-09.json) pateikia šias sąlygas.

Originalios zonų apsaugos praėjo be išimčių. Neigiamas bandymas perkelti fragmentą į A zoną buvo atmestas. Engine, registro apsaugos ir dizaino taisyklės šiai pataisai nekeistos.

## Tiksliai atskirtos jungtys

**Vidinės vakarinės aikštelės** pietiniame gale ties `x≈3–21, y≈243–247` yra pėsčiųjų danga, pakopos bei sienelių / pamatų kontūrai. Ten naujas automobilinis kelias nebraižomas.

**Išorinė įstrižoji pravaža** yra kita jungtis. Ties antrąja pietinės įvažos zebra ji susijungia su pietine gatve. Oficialios trinkelės `248595` ir asfaltinis kelias `493181` turi bendrą 4,84548 m briauną, jų tarpas lygus 0 m. Tai patvirtina tikrą dangų sandūrą; briaunos ilgis savaime nėra laisvas automobilio gabaritas. Ankstesnė tarpinė išvada apie bendrą šiaurinio ir pietinio tinklo atskyrimą buvo per plati ir atšaukta. Vidinio akligatvio negalima sutapatinti su išorine pravaža.

Šiaurinėje įvažoje automobiliai kerta konkrečią dviračių / pėsčiųjų juostos angą tarp bortų. Jos negalima užblokuoti vien todėl, kad atskiri SVG pagrindinės gatvės ir parkingo poligonai nesusiliečia, arba dėl to leisti važiuoti visu šaligatviu. Šis tikslus kirtimas tikrinamas atskirai su tikru atlaso vaizdu ir TOPO šaltiniais.

## Manevrų priėmimo būsena

Rengiama baigtinė CAR, LCV ir RIGID trasų aibė bei nepriklausomas pilno apvalkalo pakartojimas. A 13 vietų atvykimo / išvykimo poros, vartų jungtys ir aptarnavimo pozos turi sutapti be šuolių tarp dalių.

Pirmos rastos sekos turėjo nepriimtinai ilgą atbulinį judėjimą pagrindinėje gatvėje. Jos paliktos tik kaip atmesta diagnostika. Taisoma galutinės pavaros sąlyga, tikras konkrečių vartų kirtimas, vietinės manevravimo sritys ir išvažiavimas pirmyn. Negalima šių pradinių rezultatų vadinti praktišku F sprendimu ar perkelti jų PASS į naują tinklą.

Konteinerių gatvė tęsiasi į pietus, todėl išvykimas pirmyn į tikrą pietinį šaltinio aprėpties portalą yra atskiras aiškiai įvardytas scenarijus. Kelionė už turimo žemėlapio nepatvirtinama. Krovos sunkesniam transportui nagrinėjama prieigos poza su galu į šiaurinio portalo pusę; tikras dokavimas, aukščiai ir įrangos darbas nepatvirtinami vien planine trajektorija.

Gyventojų atliekų platforma yra požeminių / pusiau požeminių konteinerių vieta. F atskiria transporto sustojimą nuo krano, atramų ar kėlimo operacijos. Šių operacijų PASS nebus išvedamas iš važiavimo PASS.

## Įrodymai ir užbaigimas

[F šaltinių pakete](F-source-2026-12-09/README.md) yra 38 failai: registruoti ortofoto fragmentai, keturi tikri atlaso kadrai, oficialios dangos, briaunos ir konteinerių inventorius. Atskirai užrašytos fotografavimo / matavimo datų bei eismo ženklų duomenų ribos.

Konteinerių pataisai praėjo 153 Python testai, 15 peržiūros testų grupių, SVG / zonų patikros ir build. Po vakarinės įvažos pataisos visi tie patys privalomi vartai praėjo galutiniam SVG: 153 Python testai, 15 peržiūros testų grupių, validate, zones ir build; build SVG baitai identiški originalui. Vietinės patikros, GitHub publikavimas ir gyvos Chrome peržiūros priėmimas fiksuojami atskirai.

**F lieka atviras**, kol baigtinė tikrų vartų, parkavimo jungčių ir praktiškų aptarnavimo trasų aibė nepriklausomai patikrinta galutiniame modelyje ir peržiūrėtas tikras paskelbtas rezultatas. A–E priėmimas išlieka savo ankstesne apimtimi; vienos pataisos balas neperkeliamas visam kvartalui.

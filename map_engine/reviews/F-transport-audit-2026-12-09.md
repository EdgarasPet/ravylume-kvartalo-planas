# F — bendras automobilių judėjimas ir aptarnavimas

Data: 2026-12-09. **Būsena: F priimtas 9/10 sutarta 2D tinklo ir konkrečių transporto modelių apimtimi. Šaltinių pataisos paskelbtos, gyvas rezultatas peržiūrėtas.**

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

Šiaurinėje įvažoje automobiliai kerta konkrečią dviračių / pėsčiųjų juostos angą tarp bortų. Jos negalima užblokuoti vien todėl, kad atskiri SVG pagrindinės gatvės ir parkingo poligonai nesusiliečia, arba dėl to leisti važiuoti visu šaligatviu. Tikslus 16,7762 m² esamas kirtimas patikrintas su tikru atlaso vaizdu ir TOPO šaltiniais; į modelį įtrauktas tik šis angos plotas. [Topologijos papildymas](F-topology-correction-2026-12-09/README.md) išsaugo teigiamų jungčių ir ankstesnės per plačios išvados atšaukimo įrodymus.

## Galutinio manevrų rinkinio rezultatas

[Atkuriamame F modelio pakete](F-network-model-2026-12-09/README.md) susieti konkretus SVG, iš jo ir peržiūrėtų šaltinių išgauta geometrija, transporto gabaritai, scenarijai, valdymo sekos ir nepriklausomas tikrintuvas.

**64 iš 64 trasų / jų dalių ir visos 57 deklaruotos jungtys praėjo nepriklausomą patikrą.** Patikrintos 695 108 padėtys, ne daugiau kaip kas 0,01 m, su viso kėbulo poligonu, 0,10 m atsarga ir analitiniu tarpinio judesio apgaubimu. Nė vieno išėjimo už leistiną plotą ar atbulinės atkarpos už jos deklaruotos vietinės srities. Jungčių padėties paklaida mažesnė nei 8 × 10⁻¹² m; tai skaitinio sujungimo tikslumas, ne realios vietos matavimo tikslumas.

| Aprėptis | Rezultatas |
| --- | --- |
| Abi Liepojos įvažos, atitinkamos gatvės pusės ir tikri šiauriniai vartai | Atvykimo / išvykimo sekos patikrintos; šiaurinė jungtis nepakeista pietiniu apvažiavimu. |
| D kiemas, šiaurinis ir priekinis galai, vidinė vakarinė aikštelė | Pasiektos tikros galinės pozos ir patikrintas grįžimas esant užimtoms vietoms. |
| Išorinė įstrižoji pravaža ir pietinė gatvė | Tikra jungtis per antrąją zebrą išlaikyta; vidinės aikštelės pakopos lieka kliūtimi. |
| A aikštelė | 13 vietų, 26 atvykimo / išvykimo dalys, tiksliai sujungtos su gatvės trasomis. Tik tikrinama vieta laikoma laisva. |
| B aikštelė | Gatvės atvykimas ir išvykimas tiksliai sujungti su šiaurinės manevravimo galvos apsisukimu. |
| Krovos prieiga | CAR, LCV ir RIGID pozos; didesnis transportas įvažiuoja atbulomis, galu į šiaurę, ir išvyksta pirmyn. LCV / RIGID patikrinti abu realūs įvažiavimo variantai. |
| Gyventojų konteineriai | Sustojimas gatvėje ir išvykimas pirmyn į tikrą pietinį šaltinio aprėpties portalą; platforma lieka kliūtimi. |
| Vakarinė išorinė, vietinė pietinė ir rytinė tąsa | Patikrintos įvardytos įvažiavimo / išvažiavimo pozos. Aprėpties kraštas nepaverstas akligatviu. |

Modeliai: CAR 4,50 × 1,80 m, LCV 5,981 × 2,059 m kėbulas su 2,474 m veidrodžių apvalkalu, RIGID 8,13 × 2,44 m kėbulas su 2,80 m projektiniu veidrodžių apvalkalu. Ratų bazė, iškyšos ir galinės ašies spinduliai aprašyti pakete. CAR plotis yra ankstesnis modelis be atskiro veidrodžių priedo; LCV / RIGID dalis posūkio bei apvalkalo reikšmių yra aiškiai pažymėtos prielaidos.

Pradinės netinkamos trasos su ilgu važiavimu atbulomis pagrindinėje gatvėje liko atmestos. Galutinių išvažiavimų į pagrindinę gatvę pavara — pirmyn. Tiksli kelio pusė ir žinomas dvigubas ištisinis ženklinimas tikrinami scenarijų leistinos srities ribomis. Šis modelis nesprendžia judančio eismo ar pėsčiųjų praleidimo tvarkos.

Nepriklausomo tikrintuvo pirmas paleidimas 16 visiškai pirmyn važiuojančių trasų sustabdė dėl tuščios leistino atbulinio judėjimo srities. Semantika pataisyta tiksliai: tuščia sritis draudžia bet kokį atbulinį judėjimą ir netrukdo važiavimui pirmyn. Abu atvejai padengti regresiniais bandymais. Jau patikrintos 48 nepakitusios trasos pakartotinai neskaičiuotos; jų failų ir modelio kontrolinės sumos patikrintos, likusios 16 ir visos 57 jungtys įvertintos atskirai.

## Tikras vaizdas ir manevrų ribos

Pagrindinis vertintojas peržiūrėjo paskelbtą viso kvartalo Chrome vaizdą ir penkis priartinimus, vietinius tikrus SVG vaizdus prieš / po, bendrą trasų brėžinį ir septynis konkrečių manevrų brėžinius. [Publikavimo auditas](F-publication-2026-12-09.json) susieja šešis originalius JPEG kadrus su tikslia c09 versija. Viešo SVG baitai sutampa su kanoniniu originalu.

Pakeistos dangos išlaiko esamą medžiagą, rašto padėtį ir ženklinimą. Vakarinės įvažos grafika neberodo išgalvoto skersinio borto; tikri šoniniai galai išlieka. Krovos konteineriai atitinka du atskirus šaltinių objektus. Nepridėta naujų kelių per pastatus, veją, pakopas ar gyventojų konteinerių platformą. A–E geometrija ir bendras žemėlapio apkirpimas išlaikyti.

Ankšti galai nėra laisvo apsisukimo aikštės. Priekinės eilės rytinio galo grįžimas turi šešis krypties pakeitimus, vidinės vakarinės aikštelės — keturis. Bendra A W4 atvykimo atbulinė eiga sumažinta nuo 38,26 iki 23,30 m; ilgiausia dabartinė atbulinė atkarpa yra 21,98 m. CAR iš krovos kiemo atsitraukia 28,59 m į vietinę gatvę. RIGID atbulinio privažiavimo atkarpa — 25,70 m, LCV — 25,42 m. Tai peržiūrėti vietiniai manevrai, ne važiavimas atbulomis pagrindine Liepojos gatve.

Valdymo sekos yra geometrijos liudijimai. Jos nėra galutinės sklandaus NPC vairavimo kreivės: paieškos atkarpų kreivumo pokyčiuose aiškiai numatyti sustojimai, o keliai neoptimizuoti važiavimo laikui. Pati 2D tinklo jungtis ir tikras kliūčių plotas dėl to nesikeičia.

Atskirai lieka šios modelio ribos: istorinių nuotraukų projekcija nėra geodezinis matavimas; 0,25 m konteinerių jautrumo apvalkalas nėra šaltinio tikslumo garantija; nepatikrinti nuolydžiai, tikras dokavimas bei aukščiai, krano / atramų / kėlimo darbas ir faktinio atliekų vežėjo sunkvežimio konfigūracija. Šaltinio aprėpties portale baigiasi šio modelio išvada.

## Techniniai vartai ir kokybės sprendimas

Galutiniam SVG praėjo 153 Python testai, 15 peržiūros testų grupių, SVG ir zonų patikros bei build. Build failas identiškas originalui. GitHub publikavimo patikra ir faktinis Chrome vaizdas patvirtino tą patį žemėlapį; atskiri testų skaičiai savaime nebuvo laikomi kokybės balu.

**Galutinis subjektyvus F įvertinimas — 9/10.** [Kokybės sprendimas](F-final-quality-2026-12-09.json) pagrįstas konkrečiomis šaltinių pataisomis, tikru viso žemėlapio bei priartintų jungčių vaizdu ir peržiūrėtomis visos deklaruotos apimties transporto trasomis. Esminių neišspręstų F brėžinio ar modeliuotų jungčių trūkumų nenustatyta. Aukščiau išvardyti manevravimo ir šaltinių apribojimai lieka aiškūs. A–E ankstesni balai bei F balas neperkeliami visam kvartalui. Užbaigti 6 iš 12 plano etapų; kitas — G pėsčiųjų ir dviračių tinklas.

## Tęsinio patikra prieš išsaugant galutinį priėmimą

2026-12-09 tęsiant darbą rasti išlikę F rezultatai: geometrijos pataisos
jau paskelbtos su `de1970d`, o šis galutinis paketas dar nebuvo įkeltas.
Paketo baitų ryšiai ir 64 trasų / 57 jungčių įrodymai peržiūrėti iš naujo;
57 jungčių ir 27 įvažų pozų ryšiai perskaičiuoti. Tankus 695 108 padėčių
skaičiavimas nekartotas — išsaugota jo tikroji kilmė ir kontrolinės sumos.
Nepriklausomai peržiūrėti ankstesni šeši kadrai bei aštuonios manevrų
iliustracijos, o pagrindinis vertintojas naujoje Chrome sesijoje apžiūrėjo
gyvą viso kvartalo vaizdą ir penkis priartinimus. Visur rodytas tas pats
`c09b89fc…` žemėlapis. [Tęsinio patikros įrodymas](F-recovery-verification-2026-12-09.json).

Šiaurinio dviračių tako kirtimo dvigubų kontūrų grafinis patikslinimas
paliktas konkrečiu G etapo punktu. Tai dangų sandūros vaizdavimo klausimas,
ne šaltiniu patvirtintas pakeltas bortas. Šiame tęsinyje SVG geometrija,
trasų duomenys ir tikrintuvo kodas nepakeisti.

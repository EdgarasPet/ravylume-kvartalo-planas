# F — atkuriamas kvartalo transporto modelis

Šis paketas išsaugo **64 konkrečius geometrinio pravažiavimo liudijimus ir 57 tiksliai sujungtas jų jungtis** galutiniam 2026-12-09 F etapui. Nepriklausoma patikra priėmė visas 64 trasas ir 57 jungtis, iš naujo integravusi **695 108 transporto padėtis**. Rezultatas galioja čia aprašytoms transporto priemonėms, užimtų vietų scenarijams ir šaltinių riboms. Tai nėra visų įmanomų vairuotojo veiksmų ar realaus eismo saugumo sertifikatas.

Vienintelis redaguojamas projekto originalas lieka `planas/map.svg`. Archyve esantis to paties SVG egzempliorius yra nekintama patikros įvestis, susieta SHA, o ne kitas braižymo originalas.

## Tikslūs priėmimo ryšiai

| Įvestis | SHA-256 |
|---|---|
| Galutinis SVG | `c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0` |
| Išgauta SVG geometrija | `7fc0960326ad7f56de23477d975af0f4bd1409ffc2473ff9a5edf7b0cde80944` |
| Transporto tinklo modelis | `b55f16873d89aad152f5ab993229ee85307a282dc93d6cbaa9472d357401c47f` |
| Transporto priemonių modeliai | `158c2f7ae812c87aa4cf529bf2d82b6d1e94fd3d615453c13f38765deae173df` |
| Originalus galutinių reikalavimų manifestas | `301c6313700255d92ff5a2205028bef93aebbd978e16b15ebbdbc669e81bc353` |

Visų originalių failų keliai, dydžiai ir SHA pateikti [payload-index.json](payload-index.json). Archyvas [payload.tar.gz](payload.tar.gz) saugo originalius JSON ir SVG **nepakeistais baitais**. Vienodi duomenys, įskaitant pasikartojančią laisvą geometriją, saugomi tik vieną kartą pagal SHA. Priimtų trasų kompozicijų uždara priklausomybių aibė turi 109 trasų failus; 45 papildomi failai yra 64 priimtų trasų dalys, o ne papildomi priėmimo scenarijai.

Nepriklausoma patikra, jos programos kodas, regresiniai testai ir apribojimai saugomi [reviewer/](reviewer/). Galutinė F kokybės išvada ir tikro žemėlapio vizualus priėmimas yra atskira projekto peržiūra; šis paketas jų nepakeičia vien skaitiniu PASS.

## Baigtinė aprėptis

| Grupė | Trasų skaičius | Kas tikrinama |
|---|---:|---|
| Dabartinės A aikštelės 4W + 8E + A vietos | 26 | Kiekvienos iš 13 vietų atvykimas ir išvykimas; laisva tik tikslinė vieta |
| A ir B jungtys su pietine įvaža | 4 | Tikslus gatvės–aikštelės pozų sujungimas |
| B galvos apsisukimas | 1 | Tikras pasiektas galinis stovis, be idealizuoto tarpo iki jungties |
| D eilių galai, fasado ir vidinis vakarinis parkingas | 10 | Atvykimas ir grįžimas per privalomus tikrus šiaurinės įvažos stovius |
| Pietinė įvaža, krova ir požeminių konteinerių sustojimas | 12 | CAR, LCV ir RIGID atvykimas bei praktiškas išvykimas |
| Šiaurinė įvaža į abu aptarnavimo taškus | 4 | LCV ir RIGID per tikrą fasado juostos jungtį su pietine gatve |
| Pagrindinė gatvė, vakarinė išorinė įvaža ir vietinės gatvės ribos | 7 | Gatvės tęstinumas bei tikros šaltinio aprėpties įėjimo / išėjimo ribos |
| **Iš viso** | **64** | **57 privalomos tikslių pozų jungtys** |

Apskritimo apkirpimas nelaikomas fiziniu akligatviu. `LOCAL_S_OUT` yra tikra gatvės tęsinio riba esamo šaltinio viduje; važiavimo už brėžinio ribos maršrutas nepatvirtinamas. Konteinerių išvykimai vyksta pirmyn šio tęsinio link. RIGID krova taip pat turi pirmyn vedantį išvykimą į šią ribą. Nesudaromas dirbtinis reikalavimas visoms transporto priemonėms grįžti pro tą pačią įvažą.

## Transportas ir geometrinės atsargos

Koordinatės: SVG metrai, x į rytus, y į pietus, teigiamas kampas pagal laikrodžio rodyklę. Stovis aprašo **galinio tilto centrą**, ne automobilio centrą. Valdymas yra pasirašytas važiavimo atstumas ir pastovus kreivumas; neigiamas atstumas reiškia atbulinę eigą.

| Modelis | Ilgis × kėbulo plotis | Tikrinamas visas plotis | Ratų bazė | Galinio tilto mažiausias spindulys |
|---|---|---:|---:|---:|
| CAR | 4,500 × 1,800 m | 1,800 m | 2,700 m | 4,200 m |
| LCV | 5,981 × 2,059 m | 2,474 m, konservatyvus veidrodžių apvalkalas per visą ilgį | 3,750 m | 5,500 m, projektinė prielaida |
| RIGID | 8,130 × 2,440 m | 2,800 m, aiškiai prielaida apie veidrodžius | 4,475 m | 7,000 m, projektinė prielaida |

Kėbulas papildomai išplečiamas 0,10 m atsarga. Nepriklausomas verifier naudoja ne didesnį kaip 0,01 m galinio tilto integravimo žingsnį, perskaičiuotą 0,011 m nepertraukiamo judesio apvalkalą ir 0,001 m šaltinio kreivių aproksimavimo atsargą. Tikrinamas visas poligonas ir jo skirtumas nuo leistinos srities, ne vien centrinė trajektorija ar keturi kampai. Kontroliuojama kreivumo riba, tikslūs valdymo segmentų galai, pavaros ir tarpusavyje sujungtos pozos.

Visos netikslinės parkavimo vietos ir deklaruotos užimtos eilės blokuoja visą tikrą jų plotą. A vietų galutinis išplėstas CAR pėdsakas turi tilpti tikroje automobilio vietoje; prieinamos vietos šoninis rezervas nenaudojamas kaip platesnė automobilio vieta.

Atbulinė eiga leidžiama tik aiškiai deklaruotose vietinėse manevravimo srityse. Jos siaurina tikrą laisvą dangą ir nesukuria naujo kelio. Visas išplėstas automobilis privalo likti šiose srityse. Gatvių jungtys atliekamos pirmyn; išvykimo galutinė pavara yra pirmyn. Aiškiai tuščia atbulinės eigos sritis reiškia, kad atbulinė eiga visai neleidžiama.

## Šaltinių pagrįsti sprendimai

- Tikras šiaurinis kirtimas per dviračių juostą apribotas vienu jau esančiu SVG objektu `4e877112-1378-410e-8bc4-0b7aeb477a77` (16,7761955 m²). Jo paskirtį remia registruota ortofoto, 3D vaizdas ir oficialių dangų geometrija. Gretimi takai dėl to netampa automobiliniais.
- Vidinis vakarinio parkingo pietinis laiptų / sienelių mazgas lieka nevažiuojamas. Atskirai patvirtinta išorinės fasado juostos jungtis: TOPO 248595 ir 493181 turi bendrą 4,845481962 m briauną. Ankstesnė per plati išvada, kad šiaurinis ir pietinis tinklai nesusijungia, aiškiai atšaukta šaltinių pataisos istorijoje.
- Krovoje tikrinamos **dvi** realiai matomos konteinerių kliūtys. Jų ortofoto projekcijų bbox išplėstos dar po 0,25 m, atskirai nuo transporto atsargos. Tai jautrumo scenarijus, ne deklaruojamas tikslus geodezinis pėdsakas.
- LCV ir RIGID krovos atvykimas baigiasi atbulomis: galas į šiaurinę aptarnavimo pusę, kabina į pietus. Pakeista orientacija išsaugo ankstesnio sustojimo tikslų viso kėbulo pėdsaką. Aukštis, rampos nuolydis ar konkreti durų funkcija neišmatuoti.
- Oficialus konteinerių taškas 45580 aprašo požeminių / pusiau požeminių atliekų konteinerių aikštelę. Automobilis sustoja tikro kelio vakaruose; pėsčiųjų platforma nėra važiuojama. Čia neimituojamas kranas, atramos ar tikras šiukšliavežės modelis.
- Klaidinga ankstesnio piešinio skersinė 88505005… linija ties vakarine burna neįtraukiama kaip fizinis bortas. Tai konkreti oficialiu asfaltu ir atvira ortofoto burna pagrįsta išimtis. Visos linijos nepriskiriame gretimam GIS 2436 kodui. Galutinis žemėlapio paviršiaus atkūrimo užpildas nepraplečia automobilinės geometrijos.
- Pagrindinės gatvės keturios faktinės ištisinio centro ženklinimo figūros ir pagal jas sudaryta važiavimo pusės sritis draudžia kirsti žinomą centro ribą. Sritis tęsiama iki šaltinio ribų, todėl modelis negali apvažiuoti trumpo išsaugoto dažų fragmento galo. Tai nėra teisinio pirmumo ar visų eismo ženklų patvirtinimas.

Pirminiai duomenys ir interpretacijų ribos: [F šaltinių paketas](../F-source-2026-12-09/README.md) ir [topologijos pataisa](../F-topology-correction-2026-12-09/). Tinklo modelio kiekvienas svarbus dangos, kliūties ir parkavimo elementas išsaugo šaltinio SVG savininko / lapo ID. Ekraninio `non-scaling-stroke` linijos plotis nelaikomas geodeziškai išmatuotu borto pločiu.

## Vaizdinė manevrų peržiūra

Visuose vaizduose naudotas tikro galutinio SVG fonas. Mėlyna trajektorija reiškia važiavimą pirmyn, oranžinė — atbulinę eigą; parodyti ir pilni išplėsti pėdsakai. Atvaizdo pėdsakų žingsnis skirtas skaitomumui, o matematinį priėmimą pagrindžia atskira 0,01 m patikra. [render-manifest.json](figures/render-manifest.json) susieja vaizdus su originaliais trasų SHA.

| Vaizdas | Konkreti vertinta ypatybė |
|---|---|
| [Visas tinklas](figures/network_overview.png) | Įvažos, sujungimai ir šaltinio ribos |
| [Fasado rytinis grįžimas](figures/front_e_return.png) | 6 vietiniai pavaros keitimai |
| [Vidinis vakarinis grįžimas](figures/west_inner_return.png) | 4 vietiniai pavaros keitimai |
| [CAR krovos išvykimas](figures/car_loading_return.png) | 28,59 m vietinis atbulinis išvažiavimas |
| [RIGID atbulas įvažiavimas](figures/rigid_loading_backin.png) | Apie 25,70 m vietinis atbulinis segmentas, abi konteinerių kliūtys |
| [LCV atbulas įvažiavimas](figures/lcv_loading_backin.png) | Apie 25,42 m vietinis atbulinis segmentas |
| [A W4 atvykimas](figures/a_w4_arrival.png) | 40,01 m visas manevras, 3 pavarų keitimai, 11 vairo pakeitimo sustojimų |
| [Tikra šiaurinė įvaža](figures/north_gate_all.png) | RIGID posūkio iliustracija; visų trijų modelių tikro kirtimo pozų sujungimas patikrintas atskirose valdymo sekose |

Šie liudijimai rodo konkrečius telpančius veiksmus. Kai kurie terminalai reikalauja kelių žingsnių ir nėra pateikiami kaip lengvas vieno lanko apsisukimas. Paieškos smulkūs vairo pakeitimai nėra optimalūs vairuotojo maršrutai. W4 ilgiausia atbulinė atkarpa apie 21,98 m **nėra viso rinkinio atbulinės eigos maksimumas**. Pavaros keitimų skaičiavimas apima deklaruotos pradinės pavaros pakeitimą, todėl CAR krovoje pradinis pirmyn→atgal taip pat skaičiuojamas.

## Atkūrimas

Visas komandas galima vykdyti iš bet kurio katalogo, nurodant tikrą šio paketo kelią. `--output` turi būti naujas rašomas katalogas už nekintamo paketo ribų. Programa nekeičia dabartinio projekto SVG, ledger, work, registro ar Git būsenos.

### 1. Baitų ir kelių perkeliamumo patikra

Pakanka Python 3.12 standartinės bibliotekos:

```bash
python map_engine/reviews/F-network-model-2026-12-09/reproduce.py --check --output /tmp/ravylume-f-check
```

Programa patikrina kiekvieną archyvo narį, originalius 64 trasų bei 43 scenarijų SHA ir jų geometrijos ryšius. Originalius failus ji išpakuoja neperrašydama jų turinio. Tik atmintyje išspręstų scenarijų `geometry_file` nukreipiamas į naują vietą. Originalios ir išspręstos reikalavimų semantikos SHA turi sutapti, normalizavus vien failų vietą į jų SHA. `relocation-audit.json` aiškiai atskiria originalaus manifesto ir atmintyje išspręsto manifesto SHA; jie neapsimetami tais pačiais baitais.

Archyvo vidiniai ankstesnio darbo kelių vardai yra audito identifikatoriai. Jie nėra reikalavimas turėti pirminį kompiuterį. Senų paieškos `grid` ir `segments` kelių verifier neatidaro; regeneruojami paieškos cache ir vykdomieji binariniai failai sąmoningai neįtraukti.

### 2. Nepriklausomas visų trasų perskaičiavimas

```bash
python -m pip install -r map_engine/reviews/F-network-model-2026-12-09/requirements-replay.txt
python map_engine/reviews/F-network-model-2026-12-09/reproduce.py --verify --output /tmp/ravylume-f-replay
```

Tai kviečia originalų nepriklausomą `reviewer/verify_routes.py` per `Bundle.from_paths` ir `verify_set`. Originalūs kontroliniai atstumai, kreivumai ir SHA išlieka tie patys; trasos nepradedamos ieškoti iš naujo. Rezultatas įrašomas į `independent-replay.json`. Tanki patikra trunka ilgiau už paprastą baitų patikrą.

### 3. Pasirenkamas geometrijos atkūrimas iš užfiksuoto SVG

```bash
python -m pip install -r map_engine/reviews/F-network-model-2026-12-09/requirements-geometry.txt
python map_engine/reviews/F-network-model-2026-12-09/reproduce.py --rebuild-geometry --output /tmp/ravylume-f-geometry
```

Naudojami originalūs [išgavimo](tools/extract_geometry.py) ir [tinklo sudarymo](tools/build_network.py) kodai bei tikslus ribotai surastas objektų indeksas. Tikimasi tų pačių SVG geometrijos ir tinklo modelio SHA. Išgavimo klaidos riba patikrinta kreivės kontrolinio apvalkalo ir elipsės stygos analitinėmis ribomis, su transformacijos mastelio atsarga.

[C++ paieškos kodas](tools/network_search.cpp), ankstesnė jo versija ir originalūs Python paieškos / kompozicijų kodai saugomi audituojamai kilmei. Priėmimas nepriklauso nuo pakartotinai rastos tokios pačios heuristinės trasos: jis atkuria archyve esančius tikslius valdymus. Pakuotėje nėra runtime bibliotekų, paieškos binarų ar cache.

## Praktinės ribos

Modelis neįtraukia dinaminio kitų vairuotojų ir pėsčiųjų judėjimo, greičio ar vairo sukimo laiko, tikro antžeminio altimetrijos matavimo, šlaitų ir durų darbo zonų. LCV ir RIGID minimalūs spinduliai bei veidrodžių apvalkalo prielaidos yra deklaruoti. Nepriklausomo verifier PASS taikomas būtent šiems duomenims ir baigtinei aprėpčiai; neteigiama, kad bet kuris sunkvežimis ar tikra atliekų mašina gali saugiai atlikti visus šiuos veiksmus.

# RAVYLUME — kvartalo užbaigimo planas iki vientiso 9/10 vaizdo

2026-12-10. **Baigti 10 iš 12 etapų (83,3 % pagal etapų skaičių).** A–J paskelbti ir patikrinti. Kiekvieno etapo rezultatą jo apimtyje vertiname 9/10. Po I visas kvartalas įvertintas apie 8,6/10, po J – apie **8,7/10**. Likę K ir L etapai apima dangas, kontūrus, mastelį ir galutinį priėmimą.

G priimtas pagal tikrą Chrome bendrą vaizdą ir penkias jungčių peržiūras, tikslų viešo SVG baitų sutapimą ir sėkmingą publikavimą. H taip pat priimtas pagal tikrą bendrą ir keturis artimus Chrome vaizdus bei tikslų paskelbtą SVG. Po [I etapo peržiūros](reviews/I-stogai-2026-12-10.md) parengtas [įrangos inventorius](reviews/J-inventorius-2026-12-10.md) ir [priimtas J etapas](reviews/J-iranga-2026-12-10/README.md). [H galutinis priėmimas](reviews/H-vegetation-2026-12-09/README.md). Etapų skaičius nėra svertinis viso kvartalo baigtumo procentas. [G galutinis priėmimas](reviews/G-live-acceptance-2026-12-09/README.md), [A–C dabartinis įvertinimas](reviews/A-C-quality-recheck-2026-12-09/README.md). Ankstesnė D grąžinimo pataisoms istorija ir visi šaltinių ribojimai išsaugomi toliau.

## Audito pagrindas ir dabartinė būsena

Peržiūrėtas visas `planas/map.svg`, jo artimi šiaurinės, rytinės, pietinės ir
vakarinės dalių eksportai, aktyvus darbo checkpoint, registras bei dizaino
taisyklės. GitHub `main` audito metu sutapo su vietine versija:
`149c55a03f65960f619b5cfcf2d082fa428b4dd7`.
Žemėlapio SHA-256:
`60d00fe3e7fb40679402d9ba80e5801e99b3bba3ccac5df5fdfa151040f54604`.

Pradinis auditas užfiksuotas aukščiau nurodytoje versijoje. Toliau
atskirai sekamas etapų įgyvendinimas; tai nėra nauja realios vietos
inventorizacija.

- KL-Z001 13 vietų perkėlimas, patikra ir paskelbimas užbaigti: 4 vakarinės,
  8 rytinės vietos ir A rezervacija. To konkretaus ciklo būsena — 100 %.
- Atskirame 2026-12-08 vektoriniame eskize pasiūlyta platesnė mažojo kiemo
  aplinka jau pritaikyta pagrindiniame SVG: keturi šiauriniai želdynai,
  techninio pastato prieiga ir trys papildomi medžiai. Geometrijos,
  vaizdo, 153 Python testų ir 15 viewer grupių patikros praėjo;
  viešo leidinio SVG baitai ir gyvas Chrome vaizdas patikrinti.
- „Maximos“ vakarinė įstrižoji, šiaurinė ir pietinė parkavimo eilės jau turi
  aiškią dangų sistemą. Jas tobuliname pagal konkrečius radinius.
- Visam kvartalui dar nėra patvirtinto baigtumo procento. Engine priėmimo,
  zonų sistemos ir vienos aikštelės 100 % nėra kvartalo baigtumas.
- Pradinio audito registre buvo viena tiksli darbo zona ir devyni paieškos
  langai. B etapui įvestas antras tikslus kontūras — KL-Z002. Galutinę
  registro būseną nurodo aprėpties auditas ir `work.json`; zonų ar paieškos
  langų skaičius nėra darbų procento vardiklis.

## Patvirtinti vizualinio audito radiniai

| Radinys | Vieta / atrama | Reikalingas veiksmas |
| --- | --- | --- |
| Pradiniame audite rytinės aikštelės šiaurinis galas baigėsi prie vejos, be jungties į esamą taką | `east-paver-west`, `east-paver-drive`, `east-paver-east`; peržiūros bbox `[91,194,116,210]` | B etapas užbaigtas: 6 m galva ir 1,80 m jungtis; galiniai manevrai ribotai patikrinti. Pritaikyto SVG ir viešo vaizdo sutapimas patvirtintas. |
| Šiaurinės ilgos eilės galuose lieka tamsūs intarpai tarp trinkelių ir šoninių ribų | `row33-0`; `[37.2,185.8,84.2,194.4]` | C etape abu galai užbaigti iki esamų bortų; vietų ženklinimas išsaugotas. Paskelbtas vaizdas patikrintas. |
| Pietinėje gatvelėje didelis vientisos tamsios spalvos lopas nesutampa su aplinkine faktūra | `1e35016f-1918-45bb-9f9d-36ba749f9208`; `[1.1,258.2,46.2,265.9]` | C etape pritaikytas gretimos gatvės raštas; pradinis kontūras išsaugotas. Paskelbtas vaizdas patikrintas. |
| Šiauriau centro parkavimo linijų ritmas neužbaigtas; atskirai palikti trumpi brūkšniai | `[35,136,88,178]` | D etape pritaikytos dvi nuoseklios 17 + 7 vietų eilės ir statinės 5,25 / 6,00 m laisvos juostos. Paskelbtas vaizdas patikrintas. |
| Šiaurinio pastato išpjovoje matomi balti paviršiaus tarpai | Apytikriai `[99,156,122,166]`; atviros „Aikštelė“ polilinijos `cc59de5d…`, `d93c0ae7…` | Pirmame D variante pritaikytų trijų užpildų 273,5439285 m² suma yra istorinis techninis įrašas. D2 šaltiniai paneigė viso šio ploto priskyrimą kiemui ir takams: 62,825638 m² juosta yra žemesnis stogas / dengta konstrukcija. Dabartinę interpretaciją nustato [D2 šaltinių pataisa](reviews/D2-source-correction-2026-12-09.md). |
| Apytikslio įėjimo anotacija vizualiai maišosi su architektūriniu elementu | `door-turgus`; violetinis `f7cdb796…` istoriniame registre pavadintas balkonu | Pirmame D variante redakcinis `door-turgus` paslėptas, jo vidinė geometrija ir tikrintinas statusas išsaugoti. Ankstesni „balkonų“ pavadinimai nėra patvirtinta architektūrinė paskirtis; violetines projekcijas vertinti pagal konkretų šaltinį. |
| Stogų ir medžių vaizdavimo detalumas skiriasi | Šiaurinis pastatas, Liepojos g. 2/4/6, senos lajos ir naujas kiemas | H etape augalijos detalumas suvienodintas ir priimtas 9/10. I etape suderinome stogų briaunas, papildėme šiaurinį stogą ir atskyrėme tikrintinų įėjimų žymas. Pastatų lygių skirtumai išliko. |

Artimame vaizde patikrinta, kad rytinio „Maximos“ fasado laiptai jungiasi su
viršutiniu ir apatiniu takais. Tariamo tarpo taisyti nereikia. Vakarinės
perėjos ir rausvas dviračių takas bendrame vaizde turi tęstinę struktūrą.

## Darbų seka

Etapai apima dabartinio kvartalo 2D planą. Kiekvienas etapas turi konkrečią
peržiūrą, o jo pakeitimai pritaikomi per galiojančią Map Engine darbo eigą.
1–10 etapai **užbaigti, paskelbti ir patikrinti sutarta apimtimi**. 11 etapas pradėtas, 12 etapas suplanuotas. [Pradiniai I etapo radiniai ir šaltinių ribos](reviews/I-preflight-2026-12-09.md).

### 1. Etaloninis kiemas ir visa artimiausia jo aplinka — užbaigta

**A etapo įgyvendinimas:** keturi želdynai, trys medžiai, viengubi bortai
ir konkrečios dangų sandūros jau pagrindiniame SVG. 4 + 8 + A geometrija,
pastatai, gatvė, konteineriai ir jungtys išsaugoti. Aktualizuotas
`benchmarks/COURTYARD-DNA.md`. Patikrintas SVG:
`1d017c9a5f8647bb0d4a169a53829632accf9f2dcca8f09c4547d20d2b2055a9`.
Pagrindimas ir publikavimo būsena —
[A etapo peržiūroje](reviews/KL-Z001-stage-a-surroundings-2026-12-08.md).

Į pagrindinį mapą perkeltas atskirame eskize parengtas aplinkos sprendinys,
naudojant esamas projekto medžiagas ir jų mastelį. Platesnei aplinkai
parengtas tikslus darbo kontūras. Etapo pradžioje pasenęs 5 + 5 + 2
COURTYARD-DNA pavyzdys pakeistas dabartiniu 4 + 8 + A; istoriniai variantai
išsaugoti atskirai.

**Baigta, kai:** aikštelė, techninis pastatas, šiauriniai sodai ir rytinė
aplinka sudaro vieną sutvarkytą fragmentą pagrindiniame mape; peržiūra ir
paskelbta versija sutampa.

### 2. Ilga rytinė aikštelė prie „Maximos“ — užbaigta

B etape išsaugotos 38 nupieštos vietos (19 + 19), jų dangos ir visi
36 ankstesni skyrikliai. Šiaurėje suformuota 6,00 m laisvo gylio,
14,64 m laisvo pločio manevravimo galva su viengubu bortu ir atskiru
1,80 m taku į esamą įstrižą taką. Esamas išilginis pravažiavimas lieka
4,99 m pločio. Importuotas jungties bortas išsaugotas, projektinė danga
vietiškai uždengia tik tikrą jungties pėdsaką.

Vieno 4,50 × 1,80 m automobilio modelyje, kitoms vietoms esant užimtoms,
patikrintas apsisukimas ir pirmų vakarinės bei rytinės vietų atvykimas bei
išvykimas: penki maršrutai, 8 460 padėčių, be susidūrimų ar išėjimo už ribų.
Taikytas 0,10 m kėbulo rezervas ir papildomas tarpinių padėčių apgaubimas.
Vakarinis atvykimas reikalauja trijų krypties pakeitimų. Tai nėra visų
38 vietų ar posūkio iš gatvės patikra.

Pagrindas — [B etapo peržiūra](reviews/KL-Z002-stage-b-north-end-2026-12-08.md)
ir [modelio santrauka](reviews/KL-Z002-stage-b-maneuver-2026-12-08.json).
Geometrijos, vaizdo QA, audituotas pritaikymas ir paskelbimas užbaigti.
Vieši SVG baitai ir gyvas Chrome patikrinti;
[publikavimo įrodymai](reviews/KL-Z002-stage-b-publication-2026-12-08.json) išsaugoti.

**Baigta, kai:** peržiūrėtas sprendinys pritaikytas audituota eiga,
patikrintas naujas SVG, o paskelbta versija ir Chrome rodo tą patį hash.

### 3. Likusios „Maximos“ aikštelės ir prieigos — užbaigta

C etape užbaigti du šiaurinės eilės dangos galai (+8,9538 m²), išlaikant
16 vietų ir 15 skyriklių. Pietinio gatvės praplatėjimo bei krovos įvažos
faktūros suvienodintos su esama gretima danga; abiejų kontūrai nepakeisti.
Penkios įėjimų, laiptų ir pietinių takų vietos peržiūrėtos — papildomų
geometrijos pataisų poreikis nepatvirtintas. A/B sprendiniai ir visi kiti
objektai išsaugoti. [C etapo peržiūra](reviews/C-maxima-finishes-2026-12-08.md)
saugo konkrečius geometrijos, išsaugojimo ir publikavimo įrodymus.
C priėmimas — 5/5: vieši SVG baitai ir gyvas Chrome patikrinti;
[publikavimo įrodymai](reviews/C-maxima-finishes-publication-2026-12-08.json) išsaugoti.

**Baigta, kai:** visas komercinis centras turi vientisą parkavimo ir
pėsčiųjų dangų sistemą; galai, kampai ir įėjimų mazgai nepalieka atsitiktinių lopų.

### 4. Šiaurinis pastatas ir jo aikštelės — D2 paskelbtas ir priimtas, 9/10

**Pirmo D varianto istorija.** Pritaikytos 17 + 7 projektinės
2,50 × 5,10 m vietos, pilnas ženklinimo ritmas ir trys užpildai, kurių
bendras geometrinis plotas buvo 273,5439285 m². Patikrintos 5,25 / 6,00 m
statinės laisvos juostos; atėmus faktinius eilių dangų poligonus buvo
užfiksuotas vientisas 1 348,3413 m² plotas. Redakcinė įėjimo anotacija
paslėpta išsaugant jos vidinę geometriją. A/B/C ir bendros medžiagos
išsaugotos. Šie įgyvendinimo faktai savaime nepatvirtino dangų ir
architektūrinių projekcijų paskirties.

[D peržiūra](reviews/D-north-building-2026-12-09.md) saugo ankstesnės
geometrijos, išsaugojimo, vaizdo ir pritaikymo įrodymus. To varianto
privalomos vietinės patikros praėjo. **5/5, 100 % buvo pirmo techninio
pakeitimų paketo atlikimo įrašas.** [Pakartotinė kokybės peržiūra](reviews/D-quality-reassessment-2026-12-09.md)
atšaukė D kokybės užbaigimą; jos ankstesnį siūlymą prijungti naują
pėsčiųjų juostą pakeičia žemiau pateikta D2 šaltinių pataisa.
[Pirmo varianto publikavimo įrodymai](reviews/D-north-building-publication-2026-12-09.json)
išsaugoti kaip istorija.

**D2 šaltinių pataisa.** 3D atlasas, registruota 2024 m. ortofotografija
ir atrinkti savivaldybės GIS įrašai patikslino Liepojos g. 12 mazgą:

- Ankstesnis `north-recess-walk-d-20261209`, kurio plotas 62,825638 m²,
  vaizdavo žemesnį stogą / dengtą konstrukciją. Ankstesnė užduotis sujungti
  šią juostą su pėsčiųjų prieiga panaikinta. Istorinė 273,5439285 m²
  užpildų suma nebenaudojama kaip patvirtinto kiemo ir takų ploto rodiklis.
  Po uždengimu esantys topo paviršiai neįrodo atviro ar praeinamo maršruto.
- Atvirame kieme matoma plokščių danga ir jos siūlės; ankstesnis asfalto
  užpildas nebuvo šaltiniu pagrįstas medžiagos pasirinkimas.
- `fe5b0cc2…` ir `c9f2abea…` atitinka tikrą L formos sieną / atitvarą.
  Jos negalima traktuoti kaip nereikalingos vienodos dangos siūlės.
  Atskira `7c774564…` linija grindinyje nėra šios sienos tęsinio įrodymas.
- Istorinė žolinė juosta (GIS 40888) baigiasi ties vietine
  z = 154,23–154,45, maždaug 4 m prieš L sieną. Jos negalima pratęsti
  per visą šešėlį iki sienos; 2006 m. įrašas nėra dabartinės vejos
  inventorizacija.
- Istoriniai violetinių objektų „balkonų“ vardai nepatvirtina balkonų,
  laiptų, durų ar angų funkcijos. Likusias projekcijas sieti su konkrečiais
  šaltiniais ir išlaikyti aiškiai įvardytą neapibrėžtumą.

Pagrindinės D2 šaltinio korekcijos SVG SHA-256 buvo
`a2cce98e44423bb688c2ab481b6dd9dd8ce6deefdfba2d4b522b8e77a7069cfd`.
Po atskiro dviejų iškyšų grafinio suvienodinimo galutinis paskelbtas SVG:
`80bd559cf462276cc3402921505b383116a1f14867b2a996d24175a5e1787313`.
Pakeitimų apimtį ir patikras fiksuoja [D2 šaltinių pataisos peržiūra](reviews/D2-source-correction-2026-12-09.md),
o pirminius vaizdus, koordinates, kilmę ir interpretavimo ribas —
[D2 šaltinių paketas](reviews/D2-source-2026-12-09/README.md).
**D priimtas: tikras visas D vaizdas su visa 17 + 7 vietų eile ir kiemo
priartinimas peržiūrėti Chrome; viešo SVG baitai ir DOM hash sutampa su
patikrintu šaltiniu. Subjektyvus D balas — 9/10.**
[Galutiniai publikavimo ir vaizdo įrodymai](reviews/D2-source-correction-publication-2026-12-09.json).
Neaiškios iškyšų paskirtys, medžiagos ir scheminiai briaunų pločiai lieka
aiškiai įvardytos neblokuojančios šaltinių ribos; naujos paskirtys nespėjamos.

**Baigta, kai:** šaltiniais pagrįsti stogo ir žemės paviršiaus lygiai,
patvirtintos prieigos, tikros atitvaros ir dangų ribos aiškiai perskaitomi,
o visas D mazgas sudaro vientisą vaizdą. Konkretus sprendinys turi pereiti
audituotą pritaikymą ir paskelbto vaizdo kokybės patikrą. Vien failų ar
persidengimų patikros nėra šio kokybės priėmimo pakaitalas.

### 5. Liepojos g. 2, 4 ir 6 gyvenamųjų namų aplinka — paskelbta ir priimta, 9/10

2026-12-09: paskelbtos šaltiniais pagrįstos betoninių / metalinių prieigų, trijų klaidingos vejos intarpų, architektūrinių briaunų ir Nr.4–6 baltos siūlės pataisos. Visų senų kontūrų išsaugojimas ir privalomos patikros patvirtinti. Peržiūrėtas visas E bei šiaurinės ir pietinės jungčių detalės gyvoje Chrome versijoje; vieši SVG baitai ir DOM hash sutampa su patikrintu šaltiniu. E priimtas 9/10. [E peržiūra](reviews/E-residential-source-correction-2026-12-09.md), [publikavimo įrodymai](reviews/E-source-correction-publication-2026-12-09.json). Nr.6 vertinama esamame apskritimo apkirpime matoma šiaurinė dalis; nepatvirtinti praėjimai, aukščiai ir papildomos pakopos lieka tiksliai įvardyti šaltinių klausimai.

Sutvarkyti laiptų, aikštelių, takų ir vejos mazgus kaip bendrą grandinę.
Išsaugoti jau išmatuotas briaunas. Numanomus praėjimus po korpusais tikrinti
pagal papildomą šaltinį; planuojama jungtis ir patvirtintas esamas praėjimas
turi skirtingą statusą.

**Baigta, kai:** patvirtintos atviros prieigos sujungtos ir grafiškai
užbaigtos, o kiekvienas likęs neaiškus mazgas turi tiksliai įvardytą klausimą.

### 6. Bendras automobilių judėjimas ir aptarnavimas

**Dabartinė būsena — užbaigta, 9/10 sutarta apimtimi.** [F auditas](reviews/F-transport-audit-2026-12-09.md) ir [atkuriamas modelis](reviews/F-network-model-2026-12-09/README.md) saugo 64 trasų, 57 tikslių jungčių ir 695 108 transporto padėčių patikrą bei faktinę gyvo žemėlapio peržiūrą. Tai trijų nurodytų transporto modelių geometrija su užimtomis parkavimo vietomis ir aiškiais vietinio manevravimo apribojimais; kėlimo darbai ir sklandžios NPC vairavimo kreivės nepatvirtinamos.

Sujungti zonų manevrų patikras į bendrą kelių sistemą: posūkiai iš pagrindinės
gatvės, įvažiavimai, aklini galai, krovos maršrutas ir konteinerių aptarnavimas.
Vertinti pravažiavimą esant užimtoms parkavimo vietoms. Tikrinti konkrečius
transporto modelius, nurodant jų gabaritus ir likusias prielaidas.

**Baigta, kai:** kiekviena projektuojama transporto jungtis turi veikiančią
trajektoriją ir nepriklauso nuo per užimtą vietą vedančio pravažiavimo.

### 7. Pėsčiųjų ir dviračių tinklas — paskelbta ir priimta, 9/10

[G galutinis priėmimas](reviews/G-live-acceptance-2026-12-09/README.md): visos 17 inventoriaus grupių peržiūrėtos, 26 teigiami koridoriaus liudijimai ir dvi tiesioginės dviračių dangų briaunos išsaugotos. Dvi šiaurinio kirtimo sandūros sutvarkytos nepakeitus esamų dangų ar ženklinimo. Tikras paskelbtas bendras vaizdas ir paveiktos jungtys patikrinti; nežinomi įėjimai ir aukščiai lieka nežinomi.

Sujungti įėjimus, parkavimą, perėjas ir bendrus takus; suvienodinti dangų
perėjimus. A rezervą vertinti kartu su keliu iki aptarnaujamo įėjimo.
Rausvą dviračių taką peržiūrėti abiejose pagrindinėse įvažose ir sankirtose.

F baigiamojoje peržiūroje užfiksuotas konkretus G kandidatas: šiaurinio
raudono dviračių tako kirtimo sandūrų dvigubi kontūrai vizualiai primena
bortus. Pagal šaltinius tai atvira įvaža; prieš linijų pataisą atskirti
dangos sandūros grafiką nuo tikro pakelto borto. F modelis šių kontūrų
nelaiko patvirtintu fiziniu transporto barjeru.

**Baigta, kai:** maršrutai perskaitomi kaip vientisas tinklas; stovintys
automobiliai, nauji želdynai ir bortai nepanaikina deklaruojamų jungčių.

### 8. Visi želdynai ir medžiai — paskelbta ir priimta, 9/10

[H peržiūros paketas](reviews/H-vegetation-2026-12-09/README.md) apima visus želdynus ir lajų grafiką. Esamų 46 augalijos siluetų vidinis detalumas suderintas su septyniais kiemo medžiais; pridėta 13 grafikos grupių, nepakeitus jokio vejos, lajos ar judėjimo ploto. 46 siluetai nėra atskirų medžių inventorius. Salelių, ovalių vejų ir siaurų juostų geometrijos esminių trūkumų peržiūroje nenustatyta. Galutinis H įvertinimas po root gyvos peržiūros — 9/10. Visų penkių Chrome peržiūrų hash sutapo; tikslūs viešo SVG baitai ir sėkminga publikacija patvirtinti. [Kokybės pagrindimas ir likusios ribos](reviews/H-vegetation-2026-12-09/quality.json).

Sutvarkyti likutines saleles ir jų kampus, parinkti kelis nuoseklius mažų,
vidutinių bei didelių lajų variantus. Išsaugoti esamus augalijos plotus ir
aiškiai žymėti projektuojamus papildymus. Prieš keičiant bendrą augalijos
raštą tikrinti visus jo naudotojus: dalis didžiųjų lajų nėra atskiri objektai.

**Baigta, kai:** želdynai užbaigia dangų kompoziciją, lajos turi vienodą
grafinį detalumą, nauji sodinimai nekerta numatytų judėjimo erdvių.

### 9. Visų pastatų stogai ir įėjimų grafika — paskelbta ir priimta, 9/10

[Patikrinta brėžinio versija](https://github.com/EdgarasPet/ravylume-kvartalo-planas/commit/b468a510c32eb7675854972c6beb30fc0f7c34bc) ir [pakeitimų aprašas](reviews/I-stogai-2026-12-10.md). SVG SHA-256 yra `0111df5bfc8f3b08852cd3039ce2bcff0829cf2b6a98a18c4e7ac5451e1c14e0`. Viešo puslapio brėžinio ir peržiūros programos kontrolinės sumos sutapo su patikrintomis. Debesijos „Chrome“ peržiūrėtas [visas kvartalas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-98.56532%2C114.07452%2C302.88889%2C208&full=1) ir keturi vienodo mastelio vaizdai.

| Sritis | Ką patvirtino peržiūra |
| --- | --- |
| [Šiaurinis pastatas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=48.53312%2C127%2C101.93376%2C70) | Dvi papildytos plokštumos ir vidinės briaunos padeda atskirti lygius. Žema dengta juosta aiškiai atskirta nuo kiemo. Pagal ortofotografiją pažymėtų 17 formų dydžiai apytiksliai, jų paskirtis nepatvirtinta. |
| [„Maxima“](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=8.53312%2C187%2C101.93376%2C70) | Neutralūs stogelių kraštai dera su stogu, įėjimai ir krovos priestatas matomi atskirai. |
| [Liepojos g. 2, 4 ir 6](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-23.46688%2C252%2C101.93376%2C70) | Išliko plokštumų tonų skirtumai ir laiptų jungtys. |
| [Kretingos g. 51 ir mažasis kiemas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=46.53312%2C252%2C101.93376%2C70) | Techninį pastatą skiria tamsus stogas su šviesiu slenksčiu. Kraštų stilius dera su gretimu stogu. Papildomo siūlių rašto mažajam stogui neprireikė. |

[Rytinės sienos vaizde](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=74.02564%2C198%2C34.94872%2C24) įjungus **Zonos → Rodyti tikrintinų įėjimų žymas** matomos dvi brūkšninės žymos. Išjungus abi pasislepia, kamera lieka vietoje. Šis pasirinkimas nekeičia įėjimų duomenų.

I etapo vertinimą nuo 8,5 iki 9/10 pakėlė 13 neutralių architektūrinių briaunų, aiškesni šiaurinio stogo lygiai ir atskirtos darbo žymos. Esminių šios apimties trūkumų nepastebėta. Toliau galioja pradiniai vertinimo kriterijai.

Suderinti stogų plokštumas, briaunų storius, stogelius, balkonus ir durų
vaizdavimą. „Maximos“ detalumo lygį naudoti kaip atramą, pritaikant kitai
pastato rūšiai. Įrangą ir konstrukcijas vaizduoti pagal šaltinį arba aiškiai
įvardytą projektinį sprendinį. Informacinės patikros žymos priklauso darbo
sluoksniui, o ne galutiniam pasaulio vaizdui.

**Baigta, kai:** visi pastatai atpažįstami kaip tos pačios vizualinės sistemos
dalis; įėjimai ir stogo detalės nebesimaišo su redaktoriaus anotacijomis.

### 10. Teritorijos įranga ir orientavimas — paskelbta ir priimta, 9/10

Pagal [pradinį inventorių](reviews/J-inventorius-2026-12-10.md) įbraižyti devyni šviestuvai, šiukšliadėžė, trys dviračių stovai, suolas ir du simboliai. Tai projektinės vietos. [J patikros ir gyvos peržiūros išvados](reviews/J-iranga-2026-12-10/README.md) apima ir 416 palyginimų su 26 išsaugotomis atkarpomis. Be tinklų ir nuolydžių duomenų nebraižome šulinių ar lietaus surinkimo grotelių.

Inventorizuoti ir prasmingai papildyti apšvietimą, ženklus, dviračių stovus,
suolus, šiukšliadėžes, šulinių dangčius bei lietaus surinkimo detales ten,
kur jos reikalingos. Parengti nedidelę pakartotinai naudojamų elementų šeimą.
Tikri ir projektuojami elementai turi aiškią kilmę. Žaidėjui skirti užrašai
naudoja paprastą anglų kalbą ir bendrą RAVYLUME grafiką.

**Baigta, kai:** įranga padeda perskaityti vietos paskirtį ir neužkemša takų;
vienodos paskirties elementai priklauso tai pačiai dizaino šeimai.

### 11. Bendras dangų, kontūrų ir mastelio užbaigimas — pradėta

**K1. „Maximos“ fasado trinkelės.** [Brėžinyje](https://github.com/EdgarasPet/ravylume-kvartalo-planas/commit/b79f566f8ad044bb2ef87248b04b7adc65415323) du tos pačios dangos plotai turėjo 10 sutampančių kraštinių. Jų ilgis 151,884 m. Nors dangų kontūrai sutapo, tarp jų ekrane matėsi plona šviesi siūlė. Po sandūra pridėtas 0,12 m pločio ir 151,684 m ilgio to paties `walkway-bond` rašto fonas, nuo abiejų galų atsitraukus po 0,10 m. Tai grafinis sluoksnis. Fizinis praėjimo plotis ir visos 945 ankstesnės grupės išliko tokie patys.

[Atkuriama patikra](reviews/K-dangos-2026-12-10.py) tikrina 536 kitas šių dviejų dangų kraštines. Mažiausia atsarga nuo juostos krašto yra 0,033 m. Išėmus vieną naują objektą atmintyje tiksliai atkuriamas J brėžinys. Patikrą galima pakartoti iš K1 leidimo komanda `python map_engine/reviews/K-dangos-2026-12-10.py`.

**K1 sandūros peržiūra 9/10.** [Publikavimas sėkmingas](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48507240531). Paskelbto brėžinio SHA-256 yra `de4c79484c227959aa3f36a5ec61d7d742cc0269d04c25f22d54a652f5d52bb7`. Debesijos „Chrome“ [prie dviračių stovų](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=21.85043%2C189%2C23.29915%2C16) išliko ta pati kamera kaip J etape. Įstrižame ruože ir ties [rytiniu kampu](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=83.35043%2C185%2C23.29915%2C16) nebesimato šviesios linijos. Išliko vienodas trinkelių raštas, [krovos kiemo prieigos](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=48.33226%2C214%2C55.33547%2C38) ir [bendras vaizdas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-98.56532%2C114.07452%2C302.88889%2C208&full=1). Vertinimas apima tik šią pataisą. Viso K etapo dar nevertiname.

**K etapo tęsinys.** Atranka aptiko 49 objektų porų ir kraštinių krypties derinius su vienodu raštu ir sutampančiais galais. Į šį skaičių įeina K1 ir to paties ploto denginiai. Kiekvienu atveju būtina apžiūrėti matomą rezultatą. Paieška apima uždarus tiesių atkarpų kontūrus. Kreivės, skirtingos medžiagos, nevienodai suskaidytos atkarpos ir linijų storiai vertinami atskirai.

| Kito patikrinimo vieta | Radinys |
| --- | --- |
| Pietinis pravažiavimas | Dvi vienodos dangos kraštinės, iš viso 45,28 m. Ilgiausia tęsiasi nuo (1,161 m, 258,218 m) iki (46,127 m, 261,431 m). Matyti plona šviesi linija. Aikštelė ir gatvė naudoja tą patį asfalto raštą, abu objektai neturi kontūro. Patikrinti kitus sluoksnius ir kraštines prieš sprendžiant dėl pataisos. |
| Šiaurinis namas ir Liepojos g. gyvenamieji pastatai | Tikrinti trinkelių ir fasadų sandūras. Vien sutampantys kraštai gali būti teisinga dviejų plotų riba. |
| Mažasis kiemas, vakarinė prieiga ir pietinė vejos juosta | Peržiūrėti bortų galus, siūles, pločius ir linijų ryškumą bendru bei artimu masteliu. |

Pereiti visą kvartalą vienodu bendru ir artimu masteliu. Šalinti atsitiktines
siūles, dvigubus bortus, nepaaiškinamus persidengimus, rašto mastelio šuolius
bei nesuderintus linijų storius. Išsaugoti prasmingus skirtingų dangų vaidmenis.

**Baigta, kai:** nebelieka lokalios pataisos ir aplinkos grafinių konfliktų;
žemėlapis vienodai tvarkingas iš toli ir priartintas.

**K4. Bortelių mastelis.** [83 iš 86 importuotų bortelių](reviews/K4-bortai-2026-12-10/README.md) įgijo vienodą grafinį plotį. Trys saugomi objektai liko nepakeisti. K4 paskelbta ir patikrinta šešiais vaizdais. Bortelių mastelis 9/10, kvartalas 8,7/10. K lieka atviras ties įstrižo tako jungtimi prie P rodyklės.

### 12. Viso kvartalo priėmimas ir pakartotinis naudojimas

Prieš pakartotinį naudojimą sutikrinti du istorinius registro aprašus `roof-grain-main` ir `roof-grain-east`. Dabartinio SVG raštai `grain-roof-ce1-finish` ir `grain-roof-ce1-east` kartojasi kas 1,2 × 6 m ir pasukti 4,8°. Registre saugomi ankstesnės versijos matmenys ir kampas.

Patikrinti visų etapų kriterijus, pagrindines judėjimo grandines ir
nepakeistas atramas, peržiūrėti galutinį vaizdą Chrome. Paskelbtas SVG turi
sutapti su patikrintu šaltiniu. Iš veikiančių sprendimų išskirti DNR šeimas:
parkavimo eilę, kampą, įvažą, tako jungtį, želdyną ir įėjimo mazgą.

**Baigta, kai:** visas šis kvartalas priimtas kaip vienas etalonas, o naujoje
zonoje galima panaudoti jo taisykles ir elementus. Automatinio generatoriaus
veikimas turi būti įgyvendintas ir patikrintas atskirai — šis planas jo
nepaskelbia jau veikiančiu.

## Lygiagretūs darbai ir duomenų ribos

Likusių K–L etapų metu neaiškius įėjimus, architektūrines projekcijas ir numanomus praėjimus tikrinti pagal konkrečius šaltinius. Ankstesnės D2 / E šaltinių pataisos galioja; nauja grafika neturi pakeisti patvirtintos stogo ir žemės paviršiaus interpretacijos. Šaltinio klausimai neturi stabdyti aiškių pataisų kitose vietose.

Išorinis 100 m apskritimas yra turimo šaltinio aprėptis. Kai kurių pietinių
figūrų raw kontūrai jau baigiasi tuo lanku. Šio krašto užpildymas išgalvotais
pastatais ar takais nėra šiame plane numatytas „tarpų taisymas“.

## Pažangos taisyklė

Etapų būsenos: **suplanuota → projektuojama → parengta peržiūrai → pritaikyta
→ patikrinta paskelbtoje versijoje**. Konkrečius šaltinių klausimus žymėti
atskirai. Viso kvartalo procentą skaičiuoti tik suskaidžius šiuos nevienodos
apimties etapus į patikrinamus darbus; vien 1 iš 12 etapų nereiškia 8,3 %
visos teritorijos darbo. Kokybės balas ir darbų baigtumas yra atskiri rodikliai.

**Toliau tikriname pietinio pravažiavimo asfalto sandūrą.** Po jos pereisime likusias K etapo vietas, sutikrinsime linijų storius, bortus ir dangų mastelį.

## Šaltiniai projekte

- [Kanoninis brėžinys](../planas/map.svg)
- [Dabartinis checkpoint](work.json)
- [Galiojantis dizaino registras](DESIGN-DNA.md)
- [13 vietų projekto peržiūra](reviews/KL-Z001-concept13-2026-12-08.md)
- [B etapo peržiūra](reviews/KL-Z002-stage-b-north-end-2026-12-08.md)
- [B etapo manevrų santrauka](reviews/KL-Z002-stage-b-maneuver-2026-12-08.json)
- [D2 šaltinių pataisos peržiūra](reviews/D2-source-correction-2026-12-09.md)
- [D2 šaltinių ir įrodymų paketas](reviews/D2-source-2026-12-09/README.md)
- [F transporto tinklo ir šaltinių auditas](reviews/F-transport-audit-2026-12-09.md)
- [F atkuriamas transporto modelis](reviews/F-network-model-2026-12-09/README.md)
- [Zonų sistema](ZONES.md)
- [Darbo eiga](WORKFLOW.md)
- [Istorinis vietos duomenų ir pataisų žurnalas](../MAP-WORK-QUEUE.md)

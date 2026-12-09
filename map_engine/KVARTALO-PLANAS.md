# RAVYLUME — kvartalo užbaigimo planas iki vientiso 9/10 vaizdo

Data: 2026-12-09. Būsena: A, B ir C užbaigti; D pirmas variantas paskelbtas, tačiau grąžintas kokybės pataisoms.
D techninio pritaikymo ir publikavimo įrodymai išlieka, bet bendros zonos kokybės užbaigimas atšauktas.
Pakartotinės peržiūros subjektyvus balas — apie 6,5/10; tai nėra darbų procentas.
Kitas darbas — D pataisos: rytinis kiemo mazgas, pėsčiųjų jungtis, bortų galai ir grafikos aiškumas. E etapas seka po D priėmimo.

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
| Šiaurinio pastato išpjovoje matomi balti paviršiaus tarpai | Apytikriai `[99,156,122,166]`; atviros „Aikštelė“ polilinijos `cc59de5d…`, `d93c0ae7…` | D etape pritaikyti trys tikslūs kiemo ir pėsčiųjų užpildai, iš viso 273,5439285 m²; pastatai ir išorinis fonas išsaugoti. Paskelbtas vaizdas patikrintas. |
| Apytikslio įėjimo anotacija vizualiai maišosi su architektūriniu elementu | `door-turgus`; violetinis `f7cdb796…` registre yra balkonas | D etape redakcinis door-turgus paslėptas, jo vidinė geometrija ir tikrintinas statusas išsaugoti; abu balkonai lieka. Paskelbtas vaizdas patikrintas. |
| Stogų ir medžių vaizdavimo detalumas skiriasi | Šiaurinis pastatas, Liepojos g. 2/4/6, senos lajos ir naujas kiemas | Suvienodinti bendrą detalumo lygį, išsaugant prasmingus pastatų ir augalijos skirtumus. |

Artimame vaizde patikrinta, kad rytinio „Maximos“ fasado laiptai jungiasi su
viršutiniu ir apatiniu takais. Tariamo tarpo taisyti nereikia. Vakarinės
perėjos ir rausvas dviračių takas bendrame vaizde turi tęstinę struktūrą.

## Darbų seka

Etapai apima dabartinio kvartalo 2D planą. Kiekvienas etapas turi konkrečią
peržiūrą, o jo pakeitimai pritaikomi per galiojančią Map Engine darbo eigą.
1, 2 ir 3 etapai **užbaigti, paskelbti ir patikrinti**. 4 etapas (D) **grąžintas kokybės pataisoms** po pirmo varianto peržiūros. 5–12 etapai
**suplanuoti**. Viso kvartalo pradinis auditas nėra visų pataisų užbaigimas.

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

### 4. Šiaurinis pastatas ir jo aikštelės — grąžinta kokybės pataisoms

D etape pritaikytos 17 + 7 projektinės 2,50 × 5,10 m vietos, pilnas
ženklinimo ritmas ir trys tikslūs 273,5439285 m² dangų užpildai.
Patikrintos 5,25 / 6,00 m statinės laisvos juostos; net atėmus visus
faktinius eilių dangų poligonus lieka vientisas 1 348,3413 m² plotas.
Redakcinė įėjimo anotacija paslėpta išsaugant jos vidinę geometriją;
pastatai ir balkonai lieka tikslūs. A/B/C ir bendros medžiagos išsaugotos.

[D peržiūra](reviews/D-north-building-2026-12-09.md) saugo geometrijos,
išsaugojimo, vaizdo ir pritaikymo įrodymus. Privalomos vietinės patikros
praėjo. **5/5, 100 % buvo pirmo techninio pakeitimų paketo atlikimo įrašas.** Pakartotinėje peržiūroje D zonos kokybės užbaigimas atšauktas: trūksta aiškios naujos pėsčiųjų juostos jungties, nebaigta vidinių bortų logika ir bendras grafikos aiškumas. [Kokybės peržiūra](reviews/D-quality-reassessment-2026-12-09.md) nustato pataisų eilę.
[Publikavimo įrodymai](reviews/D-north-building-publication-2026-12-09.json) išsaugoti.

**Baigta, kai:** aiškiai parodytos pėsčiųjų jungtys, išspręsta vidinių bortų ir dangų ribų logika, o pastato ir kiemo grafika sudaro vientisą vaizdą. Konkretus sprendinys turi pereiti audituotą pritaikymą ir paskelbto vaizdo patikrą. Vien failų ar persidengimų patikros nėra šio kokybės priėmimo pakaitalas.

### 5. Liepojos g. 2, 4 ir 6 gyvenamųjų namų aplinka

Sutvarkyti laiptų, aikštelių, takų ir vejos mazgus kaip bendrą grandinę.
Išsaugoti jau išmatuotas briaunas. Numanomus praėjimus po korpusais tikrinti
pagal papildomą šaltinį; planuojama jungtis ir patvirtintas esamas praėjimas
turi skirtingą statusą.

**Baigta, kai:** patvirtintos atviros prieigos sujungtos ir grafiškai
užbaigtos, o kiekvienas likęs neaiškus mazgas turi tiksliai įvardytą klausimą.

### 6. Bendras automobilių judėjimas ir aptarnavimas

Sujungti zonų manevrų patikras į bendrą kelių sistemą: posūkiai iš pagrindinės
gatvės, įvažiavimai, aklini galai, krovos maršrutas ir konteinerių aptarnavimas.
Vertinti pravažiavimą esant užimtoms parkavimo vietoms. Tikrinti konkrečius
transporto modelius, nurodant jų gabaritus ir likusias prielaidas.

**Baigta, kai:** kiekviena projektuojama transporto jungtis turi veikiančią
trajektoriją ir nepriklauso nuo per užimtą vietą vedančio pravažiavimo.

### 7. Pėsčiųjų ir dviračių tinklas

Sujungti įėjimus, parkavimą, perėjas ir bendrus takus; suvienodinti dangų
perėjimus. A rezervą vertinti kartu su keliu iki aptarnaujamo įėjimo.
Rausvą dviračių taką peržiūrėti abiejose pagrindinėse įvažose ir sankirtose.

**Baigta, kai:** maršrutai perskaitomi kaip vientisas tinklas; stovintys
automobiliai, nauji želdynai ir bortai nepanaikina deklaruojamų jungčių.

### 8. Visi želdynai ir medžiai

Sutvarkyti likutines saleles ir jų kampus, parinkti kelis nuoseklius mažų,
vidutinių bei didelių lajų variantus. Išsaugoti esamus augalijos plotus ir
aiškiai žymėti projektuojamus papildymus. Prieš keičiant bendrą augalijos
raštą tikrinti visus jo naudotojus: dalis didžiųjų lajų nėra atskiri objektai.

**Baigta, kai:** želdynai užbaigia dangų kompoziciją, lajos turi vienodą
grafinį detalumą, nauji sodinimai nekerta numatytų judėjimo erdvių.

### 9. Visų pastatų stogai ir įėjimų grafika

Suderinti stogų plokštumas, briaunų storius, stogelius, balkonus ir durų
vaizdavimą. „Maximos“ detalumo lygį naudoti kaip atramą, pritaikant kitai
pastato rūšiai. Įrangą ir konstrukcijas vaizduoti pagal šaltinį arba aiškiai
įvardytą projektinį sprendinį. Informacinės patikros žymos priklauso darbo
sluoksniui, o ne galutiniam pasaulio vaizdui.

**Baigta, kai:** visi pastatai atpažįstami kaip tos pačios vizualinės sistemos
dalis; įėjimai ir stogo detalės nebesimaišo su redaktoriaus anotacijomis.

### 10. Teritorijos įranga ir orientavimas

Inventorizuoti ir prasmingai papildyti apšvietimą, ženklus, dviračių stovus,
suolus, šiukšliadėžes, šulinių dangčius bei lietaus surinkimo detales ten,
kur jos reikalingos. Parengti nedidelę pakartotinai naudojamų elementų šeimą.
Tikri ir projektuojami elementai turi aiškią kilmę. Žaidėjui skirti užrašai
naudoja paprastą anglų kalbą ir bendrą RAVYLUME grafiką.

**Baigta, kai:** įranga padeda perskaityti vietos paskirtį ir neužkemša takų;
vienodos paskirties elementai priklauso tai pačiai dizaino šeimai.

### 11. Bendras dangų, kontūrų ir mastelio užbaigimas

Pereiti visą kvartalą vienodu bendru ir artimu masteliu. Šalinti atsitiktines
siūles, dvigubus bortus, nepaaiškinamus persidengimus, rašto mastelio šuolius
bei nesuderintus linijų storius. Išsaugoti prasmingus skirtingų dangų vaidmenis.

**Baigta, kai:** nebelieka lokalios pataisos ir aplinkos grafinių konfliktų;
žemėlapis vienodai tvarkingas iš toli ir priartintas.

### 12. Viso kvartalo priėmimas ir pakartotinis naudojimas

Patikrinti visų etapų kriterijus, pagrindines judėjimo grandines ir
nepakeistas atramas, peržiūrėti galutinį vaizdą Chrome. Paskelbtas SVG turi
sutapti su patikrintu šaltiniu. Iš veikiančių sprendimų išskirti DNR šeimas:
parkavimo eilę, kampą, įvažą, tako jungtį, želdyną ir įėjimo mazgą.

**Baigta, kai:** visas šis kvartalas priimtas kaip vienas etalonas, o naujoje
zonoje galima panaudoti jo taisykles ir elementus. Automatinio generatoriaus
veikimas turi būti įgyvendintas ir patikrintas atskirai — šis planas jo
nepaskelbia jau veikiančiu.

## Lygiagretūs darbai ir duomenų ribos

Kol tvarkomi 1–3 etapai, galima tikslinti šiaurinio pastato paviršių paskirtį,
neaiškius įėjimus ir numanomus praėjimus. Tai neturi stabdyti aiškių dangų
ir ženklinimo pataisų kitose zonose.

Išorinis 100 m apskritimas yra turimo šaltinio aprėptis. Kai kurių pietinių
figūrų raw kontūrai jau baigiasi tuo lanku. Šio krašto užpildymas išgalvotais
pastatais ar takais nėra šiame plane numatytas „tarpų taisymas“.

## Pažangos taisyklė

Etapų būsenos: **suplanuota → projektuojama → parengta peržiūrai → pritaikyta
→ patikrinta paskelbtoje versijoje**. Konkrečius šaltinių klausimus žymėti
atskirai. Viso kvartalo procentą skaičiuoti tik suskaidžius šiuos nevienodos
apimties etapus į patikrinamus darbus; vien 1 iš 12 etapų nereiškia 8,3 %
visos teritorijos darbo. Kokybės balas ir darbų baigtumas yra atskiri rodikliai.

Kitas konkretus darbas: **D kokybės pataisos — rytinis kiemo mazgas, naujos pėsčiųjų juostos jungtis ir neaiškių bortų galai; po D priėmimo — E.**

## Šaltiniai projekte

- [Kanoninis brėžinys](../planas/map.svg)
- [Dabartinis checkpoint](work.json)
- [Galiojantis dizaino registras](DESIGN-DNA.md)
- [13 vietų projekto peržiūra](reviews/KL-Z001-concept13-2026-12-08.md)
- [B etapo peržiūra](reviews/KL-Z002-stage-b-north-end-2026-12-08.md)
- [B etapo manevrų santrauka](reviews/KL-Z002-stage-b-maneuver-2026-12-08.json)
- [Zonų sistema](ZONES.md)
- [Darbo eiga](WORKFLOW.md)
- [Istorinis vietos duomenų ir pataisų žurnalas](../MAP-WORK-QUEUE.md)

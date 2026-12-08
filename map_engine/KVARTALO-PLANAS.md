# RAVYLUME — kvartalo užbaigimo planas iki vientiso 9/10 vaizdo

Data: 2026-12-08. Būsena: A etapas užbaigtas, paskelbtas ir patikrintas Chrome.
Kitas darbas — B etapas; likę etapai suplanuoti.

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
- Registre yra viena tiksli darbo zona ir devyni paieškos langai. Paieškos
  langų skaičius nėra darbų procento vardiklis.

## Patvirtinti vizualinio audito radiniai

| Radinys | Vieta / atrama | Reikalingas veiksmas |
| --- | --- | --- |
| Ilgos rytinės aikštelės šiaurinis galas baigiasi prie vejos; nėra nupieštos jungties į gretimą fasado taką | `east-paver-west`, `east-paver-drive`, `east-paver-east`; peržiūros bbox `[91,194,116,210]` | Parengti aiškų galinį užbaigimą ir pėsčiųjų jungtį, patikrinti galinių vietų manevrus. Šoniniai ir galinis bortai jau yra. |
| Šiaurinės ilgos eilės galuose lieka tamsūs intarpai tarp trinkelių ir šoninių ribų | `row33-0`; `[37.2,185.8,84.2,194.4]` | Užbaigti eilių dangų kraštus pagal tikrus bortus ir pravažiavimo angą. |
| Pietinėje gatvelėje didelis vientisos tamsios spalvos lopas nesutampa su aplinkine faktūra | `1e35016f-1918-45bb-9f9d-36ba749f9208`; `[1.1,258.2,46.2,265.9]` | Suderinti medžiagą bei sandūrą, nekeisti gatvės kontūro vien dėl spalvos. |
| Šiauriau centro parkavimo linijų ritmas neužbaigtas; atskirai palikti trumpi brūkšniai | `[35,136,88,178]` | Suformuoti vieną prasmingą parkavimo schemą su aiškiomis pradžiomis ir pabaigomis. |
| Šiaurinio pastato išpjovoje matomi balti paviršiaus tarpai | Apytikriai `[99,156,122,166]`; atviros „Aikštelė“ polilinijos `cc59de5d…`, `d93c0ae7…` | Nustatyti paviršiaus paskirtį, tada uždaryti tinkamą dangos poligoną. Balti plotai savaime nėra trūkstamas stogas. |
| Apytikslio įėjimo anotacija vizualiai maišosi su architektūriniu elementu | `door-turgus`; violetinis `f7cdb796…` registre yra balkonas | Atskirti informacinį žymeklį nuo architektūros grafikos. Nepaversti balkono durimis pagal spalvą. |
| Stogų ir medžių vaizdavimo detalumas skiriasi | Šiaurinis pastatas, Liepojos g. 2/4/6, senos lajos ir naujas kiemas | Suvienodinti bendrą detalumo lygį, išsaugant prasmingus pastatų ir augalijos skirtumus. |

Artimame vaizde patikrinta, kad rytinio „Maximos“ fasado laiptai jungiasi su
viršutiniu ir apatiniu takais. Tariamo tarpo taisyti nereikia. Vakarinės
perėjos ir rausvas dviračių takas bendrame vaizde turi tęstinę struktūrą.

## Darbų seka

Etapai apima dabartinio kvartalo 2D planą. Kiekvienas etapas turi konkrečią
peržiūrą, o jo pakeitimai pritaikomi per galiojančią Map Engine darbo eigą.
Pirmas etapas užbaigtas ir paskelbtas; 2–12 etapai
**suplanuoti**. Viso kvartalo pradinis auditas atliktas; jis nėra visų
šių pataisų užbaigimas.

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

### 2. Ilga rytinė aikštelė prie „Maximos“ — kitas darbas

Sutvarkyti akliną šiaurinį galą, suprojektuoti pėsčiųjų jungtį į esamą taką,
patikrinti galinių vietų naudojimą ir išvažiavimą. Sulyginti eilių pradžias,
pabaigas bei šonines sandūras. Esamus bortus panaudoti, nedubliuoti.

**Baigta, kai:** kiekvienos eilės galas turi aiškią paskirtį, pėsčiųjų kelias
nenutrūksta prie vejos, o parkavimo ir manevravimo erdvė patikrinta.

### 3. Likusios „Maximos“ aikštelės ir prieigos

Užbaigti šiaurinės ilgos eilės galų intarpus, suderinti pietinės gatvelės
dangos lopą, peržiūrėti įėjimo, pakrovimo ir pėsčiųjų paviršių sandūras.
Vakarinės įstrižosios bei pietinės eilės naudojamos kaip jau veikiantys
pavyzdžiai. Sutvarkyti konkrečias neatitiktis, išlaikant jų aiškią struktūrą.

**Baigta, kai:** visas komercinis centras turi vientisą parkavimo ir
pėsčiųjų dangų sistemą; galai, kampai ir įėjimų mazgai nepalieka atsitiktinių lopų.

### 4. Šiaurinis pastatas ir jo aikštelės

Išspręsti baltų plotų paskirtį pastato išpjovoje, uždaryti trūkstamus
paviršius, sutvarkyti nutrūkstantį parkavimo linijų ritmą. Atskirtai
peržiūrėti tikrą architektūrą ir apytiksles įėjimų anotacijas.

**Baigta, kai:** kiekvienas plotas turi aiškią medžiagą ir paskirtį; pastato
kontūras, įėjimai, parkavimas bei takai sudaro nuoseklią visumą.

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

Kitas konkretus darbas: **1 etapas — etaloninio kiemo platesnės aplinkos
perkėlimas į pagrindinį mapą, išlaikant dabartinę 13 vietų schemą.**

## Šaltiniai projekte

- [Kanoninis brėžinys](../planas/map.svg)
- [Dabartinis checkpoint](work.json)
- [Galiojantis dizaino registras](DESIGN-DNA.md)
- [13 vietų projekto peržiūra](reviews/KL-Z001-concept13-2026-12-08.md)
- [Zonų sistema](ZONES.md)
- [Darbo eiga](WORKFLOW.md)
- [Istorinis vietos duomenų ir pataisų žurnalas](../MAP-WORK-QUEUE.md)

# K47 · Nuo durų iki tako ir perėjos

[Visų 10 maršrutų peržiūra](marsrutai.jpg) · [Patikros duomenys](patikra.json) · [Kvartalas ir jungtys be pagalbinės linijos](planas.jpg)

Skiltyje **Patikra → Maršrutai** galima pasirinkti pėsčiųjų duris arba pereiti rodyklėmis. Žalsvas taškas žymi išorinę slenksčio pusę, gelsvas – patikrinto kelio pabaigą. Perjungus į „Įėjimai“ rodomos tos pačios durys iš arti. Uždarius patikrą linija dingsta.

| Tikrinta vieta | Rezultatas plane |
|---|---|
| [„Maxima“ prie panduso](pereja.jpg) | 32,63 m nuo slenksčio po stogeliu iki perėjos prieigos. Maršrutas eina tiesiai taku šalia panduso. |
| Šiaurinis įėjimas | Pirminė trasa per trikampių kraštinių vidurius be reikalo lankstėsi. Toje pačioje takų dalyje ištiesinus liniją liko 71,78 m vietoje 94,29 m. |
| Techninis pastatas | [18,17 m iki kiemo tako](kiemas.jpg). Pirminė linija kirto vejos kampą. Įtraukus lenktas vejas ir jų bortus ji apeina salelę. Per gatvę jungtis nenubrėžta. |
| Priestado vakarinė įduba | 233,99 m aplink pastatą per laiptus. Tai ilgiausias rastas kelias, kurį verta tikrinti toliau. Trumpesnei jungčiai per įvažą plane trūksta pagrindo. |

Devyni atsekami keliai baigiasi prie tos pačios perėjos. Aptiktos ir patikrintos abiejų galų prieigos prie visų trijų pažymėtų perėjų. Krovos vartai lieka angų patikroje. K47 nekeičia plano dangų ir neprideda naujų durų.

## Kas perskaičiuojama

1. Nuo angos ašies K46 išveda patikrintą ruožą per slenkstį, galimą įdubą arba aikštelę su laiptais. Papildomai tikrinamos kliūtys iki pirmojo tako taško. Antžeminis bortas po patikrinta pakelta laiptų dalimi kelio nepertraukia.
2. Skaičiuojama matoma pėsčiųjų danga. Atimamos ją dengiančios kitų medžiagų sritys, pastatai, bortai, turėklai ir atpažinta įranga. Stogeliai takų nesukuria ir esamos dangos neužstoja. Lankai bei Bézier kreivės skaidomi po transformacijos, siekiant iki 0,5 mm stygos paklaidos. Originali geometrija ir tikslių zonų taisyklės išlieka.
3. Iš perėjos juostų geometrijos nustatomi abu galai. Prieigos ieškoma nuo ašies į šonus tik ženklinimo pločio ribose. Prie briaunos leidžiama 11 cm užlaida. Tai plano tikrinimo prielaida.
4. Taikoma [ankstesnė kvartalo metodika](../G-pedestrian-network-2026-12-09/README.md) su 0,60 m skersmens juosta. Paieškai paliekamas papildomas 1 cm rezervas kiekvienoje pusėje. [Shapely ribota trianguliacija](https://shapely.readthedocs.io/en/stable/reference/shapely.constrained_delaunay_triangles.html) išlaiko kontūrus ir skyles. Gretimi trikampiai turi bendrą kraštinę. Po A* paieškos [piltuvėlio algoritmas](https://digestingduck.blogspot.com/2010/03/simple-stupid-funnel-algorithm.html) pašalina bereikalingus posūkius. Suapvalintų koordinačių linija su visu spinduliu dar kartą tikrinama pradinėje dangoje.
5. Skelbimo patikra tikrina pradžią ties stakta, ilgį, galą, suvestinę ir leidžiamą vienintelę vietinę jungtį. Techninio pastato trasa gali būti pratęsta iki pagrįstos perėjos. Kitos jungties praradimas negali būti paslėptas tuo pačiu bendru skaičiumi.

Tai modelio junglumo patikra. Ji negarantuoja trumpiausio kelio, realių aukščių, eismo sąlygų ar prieinamumo be laiptų. Durų padėtims galioja [K46 šaltinių ribos](../K46-2026-12-11/README.md). Maršrutų ilgiai apskaičiuoti brėžinyje.

## Peržiūra ir priėmimas

K46 ir K47 vaizdai be žymėjimo sutapo visuose šešiuose tikrintuose kadruose. Kiekvienas maršrutas išbandytas keturiuose ekrano dydžiuose. Užfiksuotos kameros, tikrintos ir tiesioginės nuorodos, pasukimas, priartinimas, perjungimas ir uždarymas. Antra nepriklausoma tako pločio patikra prie matomų bortų po pataisos visiems dešimčiai kelių parodė 0 m² išėjimą už dangos.

**K47 peržiūrai skiriu 9/10.** Aiškiai matyti abi kelio ribos, išlaikytas originalus planas, trumpus ir ilgus maršrutus galima peržiūrėti telefonu. **Visam kvartalui lieka 8,5/10.** Trūksta duomenų apie aukščius ir dalį angų. Mažajame kieme liko dvi anksčiau įvertintos pastabos dėl borto galo bei uždengto dangos sluoksnio. Kitas žingsnis – patikrinti ilgąjį priestato apėjimą ir atskirti kelius su laiptais.

2026-12-10 duotas leidimas taikomas šio 2D plano kartotinėms pataisoms. Tikrinto varianto identifikatoriai įrašyti į patikros failą. Viešas diegimas tikrinamas atskirai po paskelbimo.

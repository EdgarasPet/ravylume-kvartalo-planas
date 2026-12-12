# K61 · įkrovimo stotelės prie Liepojos g. 10

## Ką patvirtina vaizdas

[2024 m. Klaipėdos ortofotografijoje](../F-source-2026-12-09/ortho2024-f.jpg) ties šešiomis elektromobilių vietomis matyti trys atskiri įrenginiai su šešėliais. Atkurti galima pagal [eksporto ribas](../F-source-2026-12-09/ortho2024-f-jpg-export.json). Vaizde 12 px atitinka vieną metrą. Tikrinta sritis nuo (1200, 595) iki (1550, 770) px. Vienas įrenginys yra ties įstrižai pažymėtu tarpu, du kiti ties vietų poras skiriančiomis linijomis. [„Vingo“ pagal „Via Lietuva“ duomenis](https://vingo.lt/ikrovimo-vieta/ignitis-on-klaipeda-liepojos-g-10/) šiuo adresu nurodo šešias „Ignitis ON“ jungtis. Plane trys dviejų jungčių įrenginiai atitinka šį vietų išdėstymą. Duomenys neleidžia patvirtinti konkrečių jungčių tipų kiekvienoje vietoje.

## Įrangos mastelis ir išdėstymo taisyklė

- [„Kempower Satellite“ gamintojo brėžinyje, 6 p.](https://kempower.com/wp-content/uploads/2022/10/Kempower-Satellite-EN-Datasheet-V3-1022-1-1.pdf#page=6) pateiktas dviejų nuolatinės srovės jungčių korpusas. Plotis ir gylis po 300 mm, aukštis 1518 mm, viršutinės projekcijos gabaritai su jungtimis 493 × 439 mm. [LRT pranešime](https://www.lrt.lt/naujienos/eismas/7/2606848/i-uostamiescio-gatves-isvaziavo-50-nauju-elektrobusu) tokio tipo įranga aprašyta kitoje Klaipėdos aikštelėje. Tai tik vietinei rinkai tinkamas matmenų pavyzdys. Gamintojas šiame sklype nenustatytas.
- Apytiksliai parinktas pagrindas su šoninėmis apsaugomis užima 0,86 × 0,46 m. Centre pavaizduotas korpusas su dviem laikikliuose paliktais laidais. Spalvos ir apsaugų forma scheminės. Šviesus akcentas nerodo stotelės būsenos.
- [Generatorius](../../ev_stations.py) projektuoja tarpo ir skiriamųjų linijų centrus į bendrą aikštelės kraštą. Visi pagrindai pasukti pagal tą pačią ašį, jų centrai atitraukti 0,335 m nuo borto ašies į trinkelių pusę. Kiekvienas pagrindas tikrinamas pagal trinkelių ribą ir atstumą iki vejos. Kitos aikštelės lieka nepakeistos iki vietoje matomos įrangos patvirtinimo.
- Esami šeši simboliai, septynios brūkšniavimo linijos, parkavimo geometrija, trinkelės ir vejos plotas išsaugoti. Maršrutų skaičiuoklė kiekvieną pagrindą laiko fizine kliūtimi.

## Patikra prieš bendrą pritaikymą

Pradinė SVG maiša `a685dcb1f4d3585a1dce94342e411e3ec3c74ee84280620ec21d47f6cb72e258`. Tikrintas atskiras trijų objektų pasiūlymas naršyklėje 810 × 810 px. Bendras vaizdas `#view=47.4,164,26,26`, tarpo galas `#view=51.2,172.5,4.4,4.4`, kitos poros `#view=56.9,171.9,10,10`. Visos stotelės telpa už borto, atsuktos į atitinkamas vietas. Matosi abiejų laidų kilpos ir apsaugos. Virš pirmosios stotelės ties smailiu vejos kampu pastebėta trumpa ankstesnė bortelio siūlė. Bendroje [K61 peržiūroje](charging.jpg) siūlės išsikišimas pašalintas pagal kampą apskaičiavus sandūros ilgį. Vejos kontūras išliko.

[Du pradiniai automatiniai testai](../../../tests/test_map_ev_stations.py) praėjo. Ties trimis stotelėmis skerspjūviuose tarp pagrindo ir vejos bortelio lieka apie 0,78, 0,75 ir 0,73 m. Per visą 13 m ruožą telpa projekto 0,60 m praėjimo patikros juosta su 0,01 m atsarga abipus. Tai geometrinis modelio testas. Prieinamumas vežimėliui ir atitiktis statybos reikalavimams nevertinti. Visos aikštelės maršrutų patikros rezultatai nepasikeitė. Lieka sujungti 10 iš 10 pėsčiųjų pradžios taškų ir 7 iš 10 maršrutų be laiptų. Atskirai tikrinant šiuos tris įrenginius naujų kokybės įspėjimų ir aprėpties sumažėjimo nėra. Ankstesnės trys peržiūros žymos išliko.

Vietinis įkrovimo įrangos vaizdas vertinamas 9/10. Trys įrenginiai dera su nuotraukoje matomomis poromis ir neuždengia ženklinimo. Naudingiausias tolesnis patikslinimas būtų vietos nuotrauka iš aikštelės pusės, leidžianti patvirtinti apsaugų ir jungčių formą.

# K61 · Liepojos gatvė ir dvi stovėjimo aikštelės

Palyginti visi septyni Edgaro vaizdai su [savivaldybės 2024 m. ortofotografija ties stotele](https://maps.klaipeda.lt/arcgis/rest/services/Ortofoto_2024_WM/MapServer/export?bbox=319562.4235013104,6181282.058791141,319610.4235013104,6181326.058791141&bboxSR=3346&imageSR=3346&size=960,880&format=jpg&f=image) ir [įkrovimo aikštelės vaizdu](../F-source-2026-12-09/ortho2024-f.jpg). Vietų skaičius prie stotelės remiasi Edgaro patikslinimu. Žemiau esančių porų kairėje ankstesnis K60 planas, dešinėje K61. [Tos pačios 16 kamerų](views.json) apima ir gretimas jungtis, trinkeles, veją bei visą kvartalą.

## Stotelės aikštelė

Tarp dviejų išmatuotų brėžinio atramų telpa 20 m eilė. Vietoje aštuonių statmenų vietų joje yra trys išilginės. Kiekvienai tenka apie 6,67 × 2,99 m. Tai brėžinio matmenys. Eilės plotį nustato gretimos statmenos eilės išorinis kraštas. Pėsčiųjų prieigos trinkelės ir jos bortas baigiasi toje pačioje tiesėje. Abi kraštinės juostos baigiasi ties vietų danga. Tolimesnių statmenų vietų už kvartalo ribos nepridėta.

![Stotelės eilė ir praėjimas](parking.jpg)

## Gatvės skiriamoji juosta

Abiejų ištisinių linijų galai sutampa pagal gatvės ašį. Bortas eina lanku iki abiejų vejos šonų. Pirminis kelio pagrindas ir bendros zonų atramos išliko. [Tikroji salelės pradžia](median.md) jau už dabartinio kvartalo ribos. Plane jos galas perkeltas apie 9 m į pietvakarius. Plečiant kvartalą šią interpretaciją reikia suderinti su visu atskaitos ruožu.

![Linijų pabaigos ir salelė](median.jpg)

## Įkrovimo vietos

[Trijų dviviečių įrenginių](ev.md) pagrindai pririšti prie pažymėto tarpo ir dviejų porų skyriklių. Išsaugoti visi šeši elektromobilių ženklai. Įrenginių modelis, jungtys ir apsaugos pavaizduoti apytiksliai. Už pagrindų iki vejos bortelio lieka maždaug 0,73–0,78 m. Pro juos telpa modelio pėsčiojo patikros juosta. Realus praėjimo plotis ir prieinamumas vežimėliui nepatvirtinti.

![Trys stotelės prie įkrovimo vietų](charging.jpg)

## Bendrosios taisyklės

- Trumpesnėse nei 0,75 m vientisose borto dalyse ir kampų jungtyse papildoma siūlė nebekertama. [SVG brūkšniavimo taisyklė](https://www.w3.org/TR/SVG2/painting.html#StrokeDashing) taikoma ir perskaičiavus ilgį. Smailiame kampe sandūros ilgis priklauso nuo kampo ir apvado pločio. Taip pašalintas tamsus trikampis ties pirmu įkrovikliu ir kvadratėlis ties vejomis kitoje aikštelėje.
- Kai skersinis ženklas beveik per visą eilės gylį patenka ant stačiakampės stovėjimo dangos, jį tikrina aikštelių taisyklės. Papildomas gatvės brūkšnių testas išlieka trumpam, išilginiam ar ant asfalto esančiam ženklui. Keturios ties stotele buvusios klaidingos pastabos pašalintos.
- Dėl pakeisto vietų skaičiaus skyriklių sumažėjo nuo 162 iki 157. Tikrinama 14 dangų, 13 eilių su skyrikliais, 12 atskirai pažymėtų vietų. Patikra reikalauja naujojo salelės borto, išlaiko 46 gatvės brūkšnius ir 42 tarpus.

![Kampas prie įvažiavimo](kerb.jpg)

## Patikra

Peržiūrėtas ir pritaikytas variantas `draft-20261212T121942Z-84527c8bcd9b4604`. 15 operacijų. Bendrai naudojamos apibrėžtys ir saugomi zonų taškai nepakito. SVG SHA-256 `21485d8202b50fcf53f48afb95273cccad7eee547782f296dc86fcaf75fc5822`.

- [Aikštelių bandymas](../K49-L-2026-12-12/stop_parking.py) su `--all-turns` apima 159 vietinius manevrus 15 eilių. Prie stotelės ir gretimose D eilėse patikrintos 30 trajektorijų, kitur 129. Prie stotelės laisvas 13,92 m pėsčiųjų ruožas su 0,60 m pločio patikros juosta.
- Devyni manevrai SW-11–19 nepatenka į anksčiau apibrėžtas aikštelės galų atbulinės eigos zonas. [Atskiras bandymas](SW.md) tikrina, ar automobiliui užtenka erdvės. Papildomos vietinės manevravimo zonos yra modelio prielaida.
- [Viso kvartalo palyginimas](grid.json) apima 169 priartintus vaizdus. Papildomai patikrintos 25 žiūryklės bandymų grupės, stovėjimo eilės ir gatvės ženklinimo atpažinimas, salelės geometrija bei įkrovimo įrenginiai. Iš 169 vaizdų 41 pasikeitė. Rytinio stogo sandūroje `r02c11` liko tie patys 72 fono pikseliai. Ankstesnės trys [K59 sandūros](../K59-2026-12-12/README.md) peržiūrėtos atskirai. Naujų pastabų nėra.

- Pridėjus veją prie gatvės, pasikeitė daugiakampių sujungimo tvarka. 37 lajų grupės viduje dviejų pievų kraštus skyrė mažiau nei 0,000000001 m skaičiavimo tarpas. [Sujungiant vejas](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.union_all.html) taikomas 0,00000001 m tinklelis. Kliūtys iškerpamos visu tikslumu. Patikra atskiria 1 mm fizinį tarpą. 22 želdinių testai praėjo, medžių padėtys ir 29 individualios lajos išliko.

**K61 vaizdo įvertis – 9/10.** Šiame ruože bortas susijungia be iškyšos, gretimų vietų linijos baigiasi ties trinkelėmis, o trijų įkroviklių padėtis dera su ženklais. Išsaugotas praėjimas link stotelės ir dviračių tako tęsinys. Vertinimas taikomas pavaizduotam ruožui. Tiksliai vietai atkurti trūksta už dabartinės ribos esančios gatvės dalies. Techninis publikavimas tikrinamas atskirai.

**Toliau** verta patikrinti praėjimo plotį už įkrovimo įrenginių ir stotelės borto aukštį pagal vaizdą iš gatvės. Atviros vietos lieka [K60 želdinių sąraše](../K60-2026-12-12/README.md) ir K59 pastabose apie slenksčius bei rytinę stogo sandūrą. Pratęsus Liepojos gatvę į šiaurę, bus galima parodyti tikrą salelės pradžią ir tolesnes statmenas vietas.

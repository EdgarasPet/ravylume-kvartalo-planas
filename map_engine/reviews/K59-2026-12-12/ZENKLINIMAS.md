# K59 · Gatvės, perėjos ir dviračių tako ženklinimas

## Ką parodė palyginimas

[2024 m. Klaipėdos ortofotografiją](../F-source-2026-12-09/ortho2024-f.jpg) tikrinome pagal [EPSG:3346 aprėptį](../F-source-2026-12-09/ortho2024-f-jpg-export.json). Vaizde vienas metras atitinka 12 pikselių. Nuo paskutinio dviejų metrų brūkšnio centro ties (−1,54, 190,11) į pietvakarius išilgai ašies (−0,695, 0,719) apžiūrėti skerspjūviai kas 25 cm. Maždaug už 21,3–24,5 m ir 25,5–28,3 m matyti du šviesūs ruožai. Tarp jų asfaltas aiškiai tamsesnis. Vienas 7,1 m ilgio brėžinio potėpis anksčiau dengė abu ruožus. Už 29,25 m prasideda ištisinė linija. Tarpo toliau į šiaurę prieš pirmąjį trijų metrų brūkšnį neužpildėme, nes ten nuotraukoje papildomo brūkšnio nesimato.

[Įvažiavimo taisyklė](../../marking_approach.py) naudoja paskutinio taisyklingo brūkšnio centrą, sustojimo žymą ir esamą asfalto ribą. [Shapely interpoliacija](https://shapely.readthedocs.io/en/stable/reference/shapely.line_interpolate_point.html) ir [stačiai užbaigtas buferis](https://shapely.readthedocs.io/en/stable/reference/shapely.buffer.html) išlaiko ašies ilgius. Ženklinimo žingsnis, 3 m ilgis, 1 m tarpai ir 12 cm plotis paimti iš gretimos brūkšnių eilės. Ištisinė dalis dabar to paties pločio. 2024 m. vaizde trūkstamo brūkšnio poziciją galima nustatyti tik apytiksliai. Brėžinio matmenys nėra realių dažų matavimai.

- Per 12 priartintų kadrų peržiūrėtos trys perėjos, dviračių jungtys, stotelė ir gatvių juostos. Stotelės ištisinė atkarpa ir 10 atskirų brūkšnių dera su turimu planu. Trys viduriniai tebėra K58 interpoliacija.
- Ties vidurine įvaža pagal perėjos kryptį išlygiuotos dvi eilės po tris esamus trikampius. Jų grupių centrai išsaugoti. Perėjų juostų skaičius nepakito.
- [Dviračių simbolių vieta](../../cycle_corridor.py) skaičiuojama esamoje eismo pusėje. Iki 75 cm išilgai tako ieškoma padėties, kur užtenka erdvės iki dangos krašto ir kitų dažų. Jei tokios vietos nėra, generavimas sustoja. Pagal ortofotografiją vakarinėje atšakoje pridėtas dviračio simbolis. Jo padėtis scheminė. Iš viso 10 simbolių. Mažiausias tarpas iki tako ašies brūkšnio padidėjo nuo 5,0 iki 26,6 cm, iki dangos krašto liko bent 11,1 cm.
- Pakartotinės ženklinimo ir viso dviračių tako generatorių užklausos negeneruoja papildomų pakeitimų. Patikrinti 46 gatvės ir 42 takų brūkšniai, 125 tako skerspjūviai, 24 perėjų juostos ir 6 perėjų galai. [Regresiniai testai](../../../tests/test_map_marking_approach.py) patikrina ir pasuktą sceną bei draudimą pratęsti dažus už asfalto.

**Vizualiai 9/10.** Įvažos link vedančios juostos plotis ir ritmas vientisi, dviračių simbolius lengva atskirti nuo brūkšnių. Nežinomi nusitrynusių dažų kraštai, realūs bortų aukščiai ir dabartinė ženklinimo būklė. Vertintas 2D planas.

## Kameros

Vienodas lango kraštinės ilgis metrais abiem kryptimis, skiriamoji geba 844 × 844.

| x | y | kraštinė |
| ---: | ---: | ---: |
| −46 | 218 | 34 |
| −41 | 198 | 33 |
| −21 | 182 | 32 |
| 3 | 161 | 34 |
| 15 | 176 | 17 |
| 25 | 140 | 38 |
| 42 | 114 | 42 |
| −21 | 202 | 9 |
| −36 | 222 | 10 |
| −3 | 188 | 12 |
| −34 | 217 | 9 |
| 56 | 126 | 14 |

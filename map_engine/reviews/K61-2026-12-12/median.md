# K61 · Liepojos gatvės skiriamoji juosta

[Klaipėdos savivaldybės 2024 m. ortofotografijoje](https://maps.klaipeda.lt/arcgis/rest/services/Ortofoto_2024_WM/MapServer/export?bbox=319562.4235013104,6181282.058791141,319610.4235013104,6181326.058791141&bboxSR=3346&imageSR=3346&size=960,880&format=jpg&f=image) matyti dvi besiskiriančios ištisinės linijos prieš suapvalintą veją. Eksporto kadras apima vietines koordinates x = 40–88 m ir z = 99–143 m. Mastelis yra 20 pikselių metrui. Apytikslė vejos pradžia ties (63,05, 116,36) yra už dabartinio 100 m spindulio kvartalo.

**Projektinė interpretacija.** Kad atsiskyrimas matytųsi dabartiniame kvartale, apvalią pradžią perkėlėme apie 9 m į pietvakarius iki (57,60, 123,49). Tikslaus pločio, šviestuvo vietos ir bortų gamintojo šioje vietoje netvirtiname. Plečiant kvartalą į šiaurę, pirmiausia atkurti visą atskaitos profilį iš K60 versijos `8f1d292f` ir nustatyti pradžią pagal visą matomą veją. Dabartinė anga ties kvartalo riba neturi skersinio borto.

## Kaip patikrinti

`map_engine.road_median.fit` parenka apvalaus galo centrą pagal abiejų dažų kraštų atstumą. Išgaubtas kontūras sujungia 0,71 m spindulio lanką su dviem liestinėmis. Išorinis borto kraštas lieka bent 0,10 m atokiau nuo ankstesnių linijų. Abiejų 0,12 m pločio linijų galus nustato vienas skerspjūvis. Pakelta salelė yra atskiras fizinis elementas (`data-physical-role="road-median"`) ant išsaugoto gatvės pagrindo. Tiesioms atkarpoms tinka [„Betono mozaikos“ VIA kelio bordiūro](https://www.betonomozaika.lt/produktai/via/) 1000 × 150 × 300 mm matmenys. Lanko siūlės brėžinyje yra grafinės.

Atkūrimas iš K60 per `map_engine.road_median.proposal(ET.parse("planas/map.svg").getroot())`, kur `ET` yra `xml.etree.ElementTree`. K61 versijoje ta pati funkcija tikrina esamą jungtį. Bandymus paleidžia `python -m unittest discover -s tests -p test_map_road_median.py`.

| Kameros padėtis | Patikrinta |
| --- | --- |
| `#view=41,112,36,36` | Bendras vaizdas su stotelės ruožu |
| `#view=52,116,14,14` | Tęsinys iki kvartalo ribos |
| `#view=56,121,4,4` | Lankas, borto siūlės ir abiejų dažų galai |

Vejos kontūro iki borto ašies plotas 10,83361 m². Borto ilgis 13,8133 m. Abu pirminiai asfalto sluoksniai lieka nepakeisti. Vejos kontūras telpa pagrindo ribose.

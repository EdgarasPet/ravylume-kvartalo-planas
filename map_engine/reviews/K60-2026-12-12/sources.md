# K60 · Želdinių šaltiniai ir sutapimų ribos

**Šaltinis – Klaipėdos miesto savivaldybės GIS.** RAVYLUME sugretino du taškų sluoksnius 2026-12-12. Lajų forma, šešėliai ir apipavidalinimas yra plano interpretacija.

| Sluoksnis | Kas panaudota |
| --- | --- |
| [Inventorizuoti želdynai, želdiniai, 2023–2024 m.](https://maps.klaipeda.lt/arcgis/rest/services/Zelldiniai_2011_2024/MapServer/181) | Taškas, įrašo numeris, rūšis, aukštis, skersmuo, inventorizacijos metai, jei nurodyti. |
| [Medžiai iš geodezinių darbų, 2023-05-19](https://maps.klaipeda.lt/arcgis/rest/services/Medziai_geod_darbai_20230519/MapServer/1) | Tik taškas ir įrašo numeris. Pagal juos tikriname vietą. |

[Savivaldybės pranešime](https://www.klaipeda.lt/lt/naujienos/7654/klaipedos-mieste-pradedama-zeldiniu-inventorizacija%3A4039) aprašyta Klaipėdos valstybinės kolegijos vykdyta inventorizacija. [2024 m. ataskaitos 4.6.2 punkte](https://www.klaipeda.lt/data/public/uploads/2025/02/klaipedos-miesto-savivaldybes-aplinkos-apsaugos-remimo-specialiosios-programos-2024-metu-priemoniu-vykdymo-ataskaita.pdf#page=7) savivaldybė nurodo viešą prieigą prie duomenų. [Inventorizacijos](https://maps.klaipeda.lt/portal/sharing/rest/content/items/030928bd76c64fbe8ede0c45ddde2680?f=pjson) ir [geodezijos](https://maps.klaipeda.lt/portal/sharing/rest/content/items/594fa71b0be64460925c41a5277947d0?f=pjson) paslaugų metaduomenyse atskiros pakartotinio platinimo licencijos nerasta. Pirminės ištraukos lieka vietiniame `.map-work/` kataloge. Importas neprašo pastabų ar įrašus pildžiusių asmenų duomenų.

## Ką rodo palyginimas

[Importas](../../tree_inventory.py) skaito SVG atskaitos pradžią ir centrą metrais. LKS94 koordinatės perskaičiuojamos pagal `x = E − E₀`, `z = N₀ − N`. Atranka apima 100 m spindulį aplink centrą. Užklausoje paliekama dar 2 m abipusiai paieškai. Ties imties kraštu įtraukiami ir už apskritimo esantys konkurentai.

| Grupė | Kiekis | Reikšmė |
| --- | ---: | --- |
| `same` | 35 | Iki 1 m imtinai abiem kryptimis randama vienintelė pora, o arčiau nei 0,5 m nėra kito inventoriaus įrašo. |
| `amb` | 10 | Yra keli galimi atitikmenys arba labai artimų įrašų grupė. Atskirai tikrintina. |
| `rev` | 15 | Iki 1 m nerasta geodezinio atitikmens. Vien dėl to želdinys neatmetamas. |

Tai projekto atrankos slenksčiai. Sutapimas patvirtina tik vietų artumą. Dabartinę būklę, tikslų kamieno centrą, rūšį ar lajos skersmenį reikia tikrinti atskirai. Artimiausias ribai vienareikšmis atstumas buvo 0,999904 m. Sprendžiama pagal neapvalintus atstumus. Įrašų numeriai galioja savo sluoksnyje, todėl jų negalima tapatinti tarp sluoksnių.

47 iš 60 įrašų neturi datos, likę 13 pažymėti 2010 m. Vienareikšmių porų grupėje atitinkamai 26 ir 9. Sluoksnio pavadinimas nepatvirtina kiekvieno matavimo metų. Dviejų darželinių jazminų skersmens reikšmė yra nulis. Pagal ją lajos dydžio nustatyti negalima.

## Atkūrimas

Pirmoji komanda skaito vietines ištraukas. Antroji aiškiai užsako naują imtį ir patikrina abu sluoksnius prieš pakeisdama vietinę kopiją. Nė viena komanda nekeičia SVG.

```bash
python -m map_engine.tree_inventory
python -m map_engine.tree_inventory --refresh
python -m unittest discover -s tests -p test_map_tree_inventory.py -v
```

Pirminė ir pakartotinė minimali užklausa davė tuos pačius 60 rezultatų, lyginant visus grąžinamus laukus. 2026-12-12 rezultatų SHA-256 – `dcb5887352857fe324a278bfe0d295e81959c775495261d8798ec02df4d914a8`. Tarnyboms atnaujinus duomenis rezultatas gali keistis. [Automatiniai bandymai](../../../tests/test_map_tree_inventory.py) naudoja sintetinius taškus ir nesijungia prie tinklo.

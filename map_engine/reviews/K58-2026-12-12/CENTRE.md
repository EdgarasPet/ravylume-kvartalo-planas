# K58 · centrinės dalies apžiūra

Tikrinau SVG `1f88556093cd02dea86f1bd12498b199b7220a3909a28b2073a6a39d6aec86ab` ir du pataisų pasiūlymus. Peržiūrėti visi **52 kadrai** nuo `r04c00` iki `r07c12`, įskaitant ribinius plotus. 896 × 896 px kadras dengia 18 × 18 m. Gretimi kadrai persidengia 2 m. Kiekvienos kameros koordinatės sutapo su užsakytomis. Padėtį galima atkurti su `#view=x,y,18,18`, kur x = −52 + 16 × stulpelio numeris, y = 113 + 16 × eilės numeris.

| Kadrai | Kas tikrinta | Sprendimas |
|---|---|---|
| r04–05, c00–03 | Vakarinė įvaža, vejos, gatvės linijos, pėsčiųjų tako galas | Atkurta neužpildyta veja iki rajono ribos. Šaligatvio pratęsimo per įvažą šaltinis nepatvirtina. |
| r04–05, c04–07 | Pervaža, aikštelės, elektromobilių simboliai, dviračių stovai ir šiaurinis įėjimas | Šeši simboliai sutelpa tarp skiriamųjų linijų. Sutvarkytas brūkšniavimas. Papildomai tikrinti r03c06 ir r03c07. |
| r04–05, c08–12 | Rytinė eilės pabaiga, šaligatvių išsišakojimas, stogai ir kiemo galas | Eilės gale palikta trumpa trinkelių atbraila. Papildomai viso gylio vietai nėra pagrindo. |
| r06–07, c00–03 | Vejos ir gatvės lanko sandūra, dviračių takas, perėjos, taktilinio vedimo pradžia | Vejos kraštas sutampa su esamu gatvės kontūru. Sankryžos plotis išliko toks pats. |
| r06–07, c04–07 | Prieigos prie „Maximos“, taktilinio vedimo pabaiga, stogeliai ir krovos kiemas | 2024 m. vaizde juosta baigiasi prieš stogelį. Jos ir įėjimų vietų nekeičiau. |
| r06–07, c08–12 | Laiptai, aikštelės, pastato prieigos, medžiai ir pakraščiai | Rastos kampuotos lajų šešėlių ribos. Jos perduotos bendrai lajų atvaizdavimo pataisai. |

## Vakarinė veja

Pradinė naudotojo vejos žyma `7b019244` yra atvira 42,521 m ilgio linija, sutampanti su `3453c0fe` įvažos kraštu. [2024 m. vaizde](../F-source-2026-12-09/ortho2024-f.jpg) pakraščiu eina medžių lajos. Septyni kontroliniai taškai nuo (−42, 188) iki (−46, 223) yra už [TOPO gatvės 472846](../F-source-2026-12-09/gis-selected-surfaces.json) ribų. Žolė po lapija yra įvertis.

`k58-centre-west-lawn` užpildo 118,0123 m² iki pirminio gatvės krašto ir 100 m spindulio rajono ribos. Išsaugoti abu ribiniai taškai ir visos bendros gatvės atkarpos viršūnės. Persidengimas su gatve ir įvaža mažesnis nei 0,000001 m². Matoma plona esama įvažos kontūro linija. Patikros kameros `#view=-49,215,13,13` ir `#view=-50,181,48,48`.

## Įkrovimo vietos

[Ortofotografijoje](../F-source-2026-12-09/ortho2024-f.jpg) matomi šeši simboliai ir rausvas įstrižas žymėjimas tarp pirmųjų dviejų vietų. Simboliai išsaugoti, jų plotis suvienodintas iki 1,86 m. Vidurio taškai apskaičiuoti pagal esamos dangos kraštus ir gretimas linijas. Prieš pataisą vienas ženklas lietė liniją, didžiausia centrų paklaida pasirinkto tinklelio atžvilgiu siekė 26,5 cm. Pasiūlyme mažiausias tarpas tarp ženklo ir gretimų linijų ar brūkšniuojamos zonos yra 23 cm, paklaida mažesnė nei 1 mm. Septynios 45° įstrižainės telpa faktiniame tarpo kontūre, jų atspalvis apytikslis. Eilių talpa ir dangų geometrija nepakito. Patikros kameros `#view=49.3,174.35,8,8` ir `#view=47.4,166.4,25,25`.

## Šaltinių ribos ir pakartojimas

Ties (−22, 206) pėsčiųjų takas baigiasi prie platesnio asfaltuoto ploto. [Įvažos apžiūra](../F-source-2026-12-09/west-mouth-review.json) ir ortofotografija nepagrindžia naujos perėjos ar skersinio borto. [„Maximos“ vakarinės prieigos nuotraukoje](../F-source-2026-12-09/ortho2024-west-crossing.png) geltona juosta baigiasi ties pastato prieigomis. Po stogeliu jos eiga nepatvirtinta.

Šios patikros matuoja brėžinio geometriją. Jomis negalima patvirtinti realaus eismo pirmumo ar vietoje esančio ženklinimo tikslumo.

```powershell
python map_engine/reviews/K58-2026-12-12/k58_centre_ev.py --svg planas/map.svg
python map_engine/reviews/K58-2026-12-12/k58_centre_lawn.py --svg planas/map.svg
```

Prie tos pačios komandos pridėjus `--request .map-work/naujas-pasiulymas.json`, kiekvienas generatorius gali paruošti savo atskirą pasiūlymą pagal pradinį SVG. Pasiūlymai savaime nepakeičia žemėlapio.

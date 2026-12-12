# K58 · Šiaurinė dalis

Peržiūrėtos 52 kameros nuo `r00c00` iki `r03c12` prieš ir po šiaurinio pasiūlymo. Iš jų 21 patenka į kvartalą, 19 kerta jo kraštą, 12 lieka už apskritimo. Kiekvienas „Chrome“ kadras apima 18 × 18 m ir turi 896 × 896 pikselius. Viršutinis kairysis kampas apskaičiuojamas pagal stulpelį ir eilutę `x = −52 + 16c`, `y = 113 + 16r`. Abiejose peržiūrose tikrintos faktinės kameros koordinatės.

## Radiniai ir patikra

- **Gatvės vidurys.** Dvi ištisinės linijos ties `#view=41.9,138.6,4.2,4.2` nutrūkdavo 0,353 ir 0,666 m. Abi sujungtos per visą esamų juostų plotį, tarpas tapo 0 m. Plotis skersai kreivės yra 0,12 m. Atstumas tarp linijų šiaurėje platėja, kaip matyti [2024 m. ortofotografijoje](../F-source-2026-12-09/ortho2024-f.jpg). Paliktos abi kryptys.
- **Stotelės įvaža.** Ties `#view=42,114,34,34` matėsi vienas 2 m brūkšnys. Pagal [registruotą vaizdo aprėptį](../F-source-2026-12-09/ortho2024-f-jpg-export.json) atkurta apie 12 m ištisinė atkarpa ir 10 vieno metro brūkšnių. 0,20 m plotis ir trys nusitrynusių vidurinių brūkšnių padėtys yra projektiniai. Ryškios atkarpos ir taškai tikrinti toje pačioje vietinėje koordinačių sistemoje. Ženklinimas telpa asfalto kontūre. Šiauriniame variante patikrintas 361 dažų poligonas, fragmentų ir dublių įspėjimų negauta.
- **Apkirpimo kraštas.** Ties gatve, aikštele, veja ir kiemo plokštėmis iki 0,68 m gylio įkirpimai užbaigti tomis pačiomis medžiagomis. Pakeitimas apsiriboja išorine 0,80 m juosta. Plotas pratęstas iki apskritimo po esamais objektais, prie jų paliekant 20 mm užlaidą. Apkirpimo kaukė ir judėjimo atramos liko tokios pačios. Patikrinta ties `#view=59,116.8,6,6`, `#view=95,126,14,14` ir `#view=108,133,14,14`.
- **Rytinis fasadas.** Ties `#view=133.2,160,4,4` atsirasdavo iki 76 mm pločio plyšys. Vidinis trinkelių kraštas dabar remiasi į esamą pastato briauną. Papildyta 0,755 m² grindinio, patikrinta, kad jis neužeina ant stogo. Atskiros stogų išpjovos ties (132,35 m, 157,45 m) nelietėme, nes nėra pagrindo sujungti pastatus. [D2 atlaso medžiaga](../D2-source-2026-12-09/README.md) patvirtina L formos aukščių sienelę kieme, todėl ją išlaikėme.

## Atkūrimas

[k58_north.py](k58_north.py) priima K57 failą `planas/map.svg` iš revizijos `15cedd0` (SHA-256 `1f88556093cd02dea86f1bd12498b199b7220a3909a28b2073a6a39d6aec86ab`). Programa su NumPy ir Shapely 2 išveda 8 veiksmų pasiūlymą. Ji tikrina jungčių ilgį, persidengimus, dangos ribas ir atmeta pakartotinį pakeitimą. Prieš pakartojant reikia naudoti pradinės revizijos SVG. Pasiūlymas nepatvirtina dabartinės ženklinimo būklės vietoje ar eismo taisyklių.

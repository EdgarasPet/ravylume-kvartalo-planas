# Liepojos stotelė ir aikštelių patikra

## K49 · nuo perono iki tako tarp eilių

[TOPO įrašo 123377](../K48-2026-12-12/stop-evidence.json) vakarinę taktilinės juostos atšaką ir [2024 m. ortofotografiją](../F-source-2026-12-09/ortho2024-f.jpg) panaudojome vietai parinkti. Įspėjamųjų paviršių pora ir 1,50 m pločio vieno lygio jungtis per dviračių taką yra projekto sprendinys. Vietoje nepatvirtinti aukščiai, įrangos matmenys ir eismo pirmumas.

- Tik aiškiai pažymėtas skersinis praėjimas gali sujungti dvi pėsčiųjų dangas. Tikrinamas viršutinis matomas paviršius. Ties jungtimi nuleidžiamas tik po visu dviračių taku nubraižytas pagrindas su savo kraštais. Turėklai, atskiri bortai ir įranga lieka kliūtys.
- Plane 13,92 m ilgio ir 0,60 m pločio patikros juosta telpa nuo paviljono priekio per abu įspėjamuosius laukus iki `k48-liepojos-approach`. Abu laukai išlieka virš dviračių tako apdailos sluoksnio ir laisvi nuo įrangos. Stotelė netampa automatiniu maršruto tikslu. Važiavimas autobusu nemodeliuojamas.

## K51 · aikštelės

- Įprasta ženklinimo patikra tikrina 14 dangų, 162 skiriamąsias linijas ir 12 atskirai pažymėtų vietų. Vienvietę dangą `row33-1` riboja jos kraštai. A tipo rezervą papildomai įtraukėme į pravažiavimo patikrą.
- 15 eilių ir rezervų patikrai tarp gretimų linijų ir ties atvirais galais sugeneruoti 164 skersiniai mėginiai. Visose eilėse vienoje pusėje nuo 0,10 iki 2,70 m nuo vietų krašto laisvas kelias. Mėginių galai priklauso bendram koridoriui su abiem įvažiavimais, atitraukus kraštus po 1,012 m. Mėginių skaičius nepatvirtina faktinio stovėjimo vietų skaičiaus.
- D aikštelėje pakartota [18 ankstesnių bandymų](../K48-2026-12-12/CAR.md) ir pridėta 17 vakarinės eilės manevrų. Patikrintos visos 35 vietos, kai kitos užimtos. 4,50 × 1,80 m automobilis su 11,2 cm atsarga kiekvienoje pusėje įvažiuoja atbulomis ir išvažiuoja ta pačia trajektorija pirmyn. Galinio tilto posūkio spindulys 4,20 m, žingsnis iki 1 cm. Devyni manevrai (`SW-11`–`SW-19`) išeina už ankstesnių F galinių taškų atbulinės eigos patikros langų. Jiems patikrinta vietinė geometrija, eismo leidimas nenustatytas.
- Išplėstiniu režimu tikrinti dar 129 vietiniai manevrai. Galutiniame variante gauti **164 iš 164 privažiavimų** ir atskirai **164 iš 164 vietinių įvažiavimo ir išvažiavimo trajektorijų**. Kiekvieną kartą atveriama viena vieta tarp skiriamųjų linijų. Ieškoma įsukimo iš abiejų pusių, naudojant tris skirtingas pradines automobilio padėtis. Tikrinamas visas išplėstas kėbulas abiem kryptimis.

### Kuri kliūtis trukdė

Prieš pataisą praėjo 163 manevrai. `row33-3` gale ties (16,643 m, 238,445 m) trajektoriją kirto iki 14 mm pločio seno grindinio trikampis `maxima-covered-entry-apron-edge49-0`. Pašalintas tik šis 0,01791 m² likutis. Patikrinome variantą, kurio SVG SHA-256 yra `1f88556093cd02dea86f1bd12498b199b7220a3909a28b2073a6a39d6aec86ab`. Atmintyje grąžinus trikampį kitu identifikatoriumi, bandymas vėl aptiko kliūtį.

Naudota [F archyvo](../F-network-model-2026-12-09/README.md) laisva važiuojamoji danga, atnaujinta pagal K48 vietų išdėstymą, dabartinių eilių kontūrus ir praėjimą. Senųjų `row33-3` ir `row33-4` ribų skirtumams taikoma F važiuojamoji danga. Trikampio išimtis taikoma tik kai SVG neliko jo objekto, buvęs plotas patenka į F važiuojamąją dangą ir nekerta kitų F kliūčių ar bortų. Geometrijų jungtims palikta 1,2 mm skaitinė paklaida. Kiekvienos trajektorijos padėtys papildomai tikrinamos pagal dabartiniame plane atpažįstamus bortus, įrangą, laiptus, rampas ir pėsčiųjų dangas.

Tai statinė 2D patikra be veidrodžių ir judančių kliūčių. Privažiavimo junglumas ir vietiniai posūkiai neįrodo visos nepertraukiamos kelionės iš gatvės į kiekvieną vietą, eismo pirmumo ar saugumo.

## Pakartojimas

Repozitorijos šaknyje, naudojant Python su NumPy ir Shapely 2.1, paleisti

```powershell
python -m unittest discover -s tests -p test_map_cycle_passages.py
python map_engine/reviews/K49-L-2026-12-12/stop_parking.py --svg planas/map.svg --all-turns
```

# Liepojos kvartalas · K5–K14 · 2026-12-10

**Patvirtinta 2026-12-10 po 17 kamerų peržiūros.** Ankstesnė versija K4. Pirminis planas 0b574b03cf71185163452ae96b1b27f03b0c5ec6dede38418e1c1e61caee8b2e. Siūlomas planas ec633b7f04bd9abe5db8c65e79c2b34072269d9535f221cc6fe7c44a70f00164. 22 operacijos. Taikymą fiksuoja ledger.jsonl. Viešos versijos būseną tikrinti pagal version.json.

## Peržiūros rezultatas

Visas kvartalas 8,8/10. Pagerėjo matomų siūlių ir ženklinimo vientisumas. Dar lieka kampuotas šiaurinio dviračių tako kraštas, skirtingi kai kurių aikštelių galai ir nepatvirtintas ryšys po stogeliu. 9/10 priėmimas lieka atviras. Vertinimas vizualinis, tikslumas vietoje nematuotas.

| Sritis | Patikrinta ir pasiūlyta | Ribos |
|---|---|---|
| K5 | 75 bendruose bortelių galuose atkurta betono spalva ir skersinė siūlė | Trijų saugomų vietų geometrija palikta. Prie P ženklo skiriasi įstrižos atkarpos apvadas |
| K6 | 21 brūkšnys pagal tako skerspjūvius. Pusė atstumų iki kraštų skirtumo daugiausia 0,8856 → 0,00344 m. Septynių perėjos juostų sankirta su raudona danga 0,1423 → 0 m². Pašalinta pietinio tako kontūro savikirta | Išlaikytos esamos dangų ribos. walks.json matuoja K4 ir modeliuoja naują ženklinimą. Skerspjūviai nėra laisvas praėjimo plotis |
| K7 | 13 eilių, 148 skiriamosios linijos. Šešių vietų vakarų eilės trinkelės pratęstos iki užapvalinto bortelio. Žingsnis 2,611 m | D kraštų ašių 2,44 m intervalas atitinka 2,50 m vietas dėl 0,06 m dažų įtraukimo. row33-1 išplėtimas iki 2,50 m kirstų 0,144 m² štrichavimo, todėl palikta esama riba. Naujos vietos nepriskirtos |
| K8 | Šiaurinio įėjimo stumdomų durų rodyklės perkeltos į stogelio pusę. Apžiūrėti stogai ir prieigos | Durų padėtis ir praėjimo tęsinys po stogeliu nepatvirtinti |
| K9 | Mažesnis dviračių tako grūdėtumas. Asfalto kontrastas perjungiamas per Zonas | Ekrano nustatymas nekeičia SVG asfalto geometrijos |
| K10 | Pakeisti keturi želdinių grafikos elementai, paryškinta lajų šviesa | Naujų medžių ar išmatuotų šešėlių nepridėta |
| K11 | Patikrintas J inventorius, suapvalinti abu P ženklai | Nėra patikimo pagrindo papildomiems šuliniams |
| K12 | Dabartinio varianto 8 patikrintos 0,60 m pėsčiųjų trajektorijos. Devintam ryšiui tarp pasirinktų susiaurintų dangų lieka 8,63 m | Tai modelio aprėpties atstumas. Tikro tako spragos neįrodo. 64 trasos ir 57 jungtys atkurtos tik F archyve, patikrinti 213 failų |
| K13 | Vienas tempimo atnaujinimas per animacijos kadrą ir galutinės pozicijos įrašymas. Išjungtos planą uždengiančios SVG užuominos, paliktos prieinamos žymos | Chrome patikrintas mygtukas, tempimas, mastelis ir tekstūros. 120 sintetinių judesio įvykių vienu metu sukėlė vieną viewBox atnaujinimą. FPS pagerėjimas nematuotas |
| K14 | 17 kamerų su bendru masteliu, iš jų 7 pagal naudotojo nuotraukas. Patikros rezultatas teigiamas su konservatyvaus 7 objektų geometrinio apvalkalo įspėjimu | Prieš plėtrą tikrinti door-7 iš gatvės arba vietoje |

## Atkūrimas prieš pritaikymą

Pasiūlymui atkurti naudojami šios peržiūros įrankiai su pradiniu K4 planu. Iš saugyklos šaknies su Python, Shapely 2, Pillow, Playwright ir Chrome. Naudoti tik nurodytą K4 pagrindą. Katalogas .map-work skirtas vietinėms išvestims.

```powershell
$t = "map_engine/reviews/K5-K14-2026-12-10/tools"
python "$t/assemble.py" kerbfix cyclefix crossfix walkfix finish foliage furniture buildings
python "$t/walk_audit.py"
python -m map_engine.cli draft .map-work/k5-all.json
$id = "įrašykite gautą draft ID"
python -m map_engine.cli diff $id
python -m map_engine.cli check $id
python "$t/verify.py" $id
python "$t/compare5.py" $id
python "$t/drag.py"
```

Atverti vietinį .map-work/K5-K14.html. Tikrinama vieta rodoma iš abiejų pusių vienodu masteliu. Kairėje K4, dešinėje pasiūlymas. Pirmieji septyni kadrai pateikti proof0.jpg ir proof1.jpg, kiti proof2.jpg, proof3.jpg ir pair16.jpg. Šaltiniai – naudotojo vaizdai, K4 brėžinys, F, G ir J patikrų archyvai.

## Techninių testų rezultatai

16 iš 16 naršyklės testų grupių, 11 zonų patikra ir pasiūlymo patikra praėjo. Iš 173 Python testų praėjo 172. Testui test_symlink_and_path_traversal_are_rejected Windows neleido sukurti simbolinės nuorodos (WinError 1314). Atskira imituotos nuorodos ir kelio patikra praėjo, tačiau nepakeičia bandymo su tikra nuoroda.

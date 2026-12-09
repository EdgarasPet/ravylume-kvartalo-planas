# H — esamų želdynų ir lajų grafinis suvienodinimas — priimta 9/10

2026-12-09. **Pritaikyta, paskelbta ir priimta po tikro gyvo vaizdo peržiūros.** H subjektyvus įvertinimas — **9/10 sutarta želdynų ir lajų grafikos apimtimi**. Bendras kvartalo vaizdas vertinamas apie 8,5/10; I–L dar laukia. Apsaugos ir jų taisyklės nepakeistos.

[Pritaikymo įrašas](application.json), [vietinės patikros](local-verification.json), [publikavimo įrodymai](publication.json), [gyvos peržiūros įrašas](live-observations.json), [galutinis kokybės priėmimas](quality.json). Įgyvendinimo commit: `0350a88bc1b4c0ad8924f4d7cb09240dcdc736ca`. Tikras bendras ir keturi artimi Chrome vaizdai peržiūrėti ties žemiau nurodytu H hash; viešo SVG baitai sutampa su canonical. Praėjo 153 Python testai, 15 viewer grupių, SVG / zonų patikros, build ir GitHub Actions publikavimas.

**Įrodymų ribos:** šiame kataloge išsaugoti dešimt prieš / po PNG yra tikslūs Inkscape eksportai. Gyvi Chrome ekrano vaizdai buvo pateikti ir peržiūrėti pokalbyje; pasikeitus jungties kontekstui jų baitai neišliko kaip atskiri failai. Tikros DOM reikšmės ir peržiūrėtos kameros užfiksuotos `live-observations.json`.

Toliau išsaugota parengimo eiga. Ten nurodyti pirminiai draft yra istoriniai peržiūros kandidatai. Atnaujinus G checkpoint pasikeitė galiojantis policy hash, todėl root sąžiningai sukūrė naujus draft: pirmą iš G bazės, antrą po pirmo pritaikymo. Tikrus ID ir du audito įvykius nurodo `application.json` bei `applied-*.json`; senieji draft nebuvo pakartotinai patvirtinti apeinant patikrą.

## Apimtis

Visų dabartinio kvartalo želdynų kompozicija ir lajų grafinis detalumas. Peržiūrėtas bendras vaizdas bei šiaurės vakarų, rytų, pietvakarių ir A kiemo vietos. Esamų želdynų salelės, dvi ovalios vejos, likę žoliniai trikampiai, siauri gyvenamųjų namų vejos ruožai, A sodai ir jungtys išsaugoti. Šiame cikle jų fizinės geometrijos pakeitimo poreikis nenustatytas. Didžiausias neatitikimas buvo 46 plokšti seno augalijos rašto lajų / jų grupių siluetai ir septyni jau detalizuoti A kiemo medžių simboliai.

Šios 46 figūros nėra 46 patvirtintų atskirų medžių inventorius. Dalį sudaro susijungusios lapijos masės. Išlaikyti jų originalūs išoriniai kontūrai ir to paties šaltinio vejų plotai. Nepatvirtinamos naujos rūšys, kamienų vietos, aukščiai ar tikroji dabartinė būklė.

## Sprendinys

Esamose matomose lajose pridėtos trijų tonų lapijos ir nedidelio apatinio šešėlio figūros. Spalvų šeima paimta iš esamų mažųjų A medžių: `#69866c`, `#7d9877`, `#75916f`, `#618365`; vidinis apatinis šešėlis `#4e7058`. Mažos ir vidutinės siluetų masės turi po nuoseklų trijų tonų grafikos fragmentą. Didelėms sujungtoms masėms tas pats detalumas kartojamas mažais vidiniais fragmentais. Tai scheminiai lapijos šviesos plotai, ne nauji pasodinimai.

Pagrindinis `surveyed-turf-819a78` raštas ir visos jo 41 dangos vartotojo figūros lieka nepakeisti. Naujų detalių grafika pradedama 0,14 m viduje nuo seno lajos silueto ir papildomai 0,08 m viduje nuo gavėjo vejos krašto. Nepratęsiami net ir tokie siluetai, kurie pasiekia rašto plytelės kraštą x=155. Visos detalės apskaičiuotos seno silueto, tikros jo rašto plytelės ir konkretaus gavėjo vejos sankirtoje.

Kiekviena papildoma grupė įterpta iškart po jos originalaus vejos objekto ir prieš kitą esamą objektą. Tai išsaugo vėliau nupieštų kelių, stogų, laiptų, ženklinimo, takų ir kitų elementų uždengimą. Dviem sudėtiniams kiemo objektams papildomai atimtos vėlesnių to paties objekto užpildų sritys. Ankstyvasis visas sutampantis rytinio želdyno dublikatas nedetalizuojamas antrą kartą — detales gauna vėlesnis gavėjas.

## Parengimo istorija: tikslūs failai ir pritaikymo seka

Bazinė G versija: `bb1e90de7ad2718857cf3a7913dfbbee2de194f62f51625b6ec786a714cb1b98`.
Bendras abiejų request vietinis peržiūros kandidatas: `69cacd28ca1a1b09ed66c5cc8a465d20da420d007b326622229272deaf0d720d`.

1. `request-outside-required.json`: 11 grafinių grupių ir 303 užpildų figūros už abiejų privalomų darbo zonų ribų. Draft `draft-20261209T205312Z-ddad712aacaf462d`, kandidatas `b24a853ca20486c1732cb43a9039d23f0333a042af126a3504664402cb1c74a0`. Guard: jokios privalomos zonos nepaliečiamos.
2. `request-small-courtyard.json`: dvi grafikos grupės ir septynios figūros tik KL-Z001. Atskirai peržiūrėtas draft `draft-20261209T205334Z-60da3a673cb14e3a` iš tos pačios bazės praėjo check. Pritaikius pirmą request, antrą būtina iš naujo draft/check prieš patvirtinant — ankstesnė bazė nebetiks.

Dviem request nereikia keisti bendrų augalijos aprašų ar viso kvartalo zonos politikos. B privalomos zonos geometrija, jos saugomi želdynų objektai ir visos kitos atramos nepakeistos.

## Parengimo patikros

- Visi 913 senų objektų fragmentų ir visi bendri definitions sutampa; jų santykinė piešimo tvarka nepakeista.
- Septyni esami projektiniai A medžiai išsaugoti identiškai.
- Tiksliai patikrinta kiekvienos naujos grupės įterpimo vieta po jos šaltinio gavėjo.
- Nė vieno naujo medžio, pasodinimo, vejos, lajos ar fizinės judėjimo kliūties nepridėta. `data-kind=vegetation-graphic` atskiria šią lapijos grafiką nuo fizinės augalijos inventoriaus.
- Visuose penkiuose peržiūros kadruose pikselių pakeitimai telpa baigtinėje grafikos srityje (iki 1,1 px antialiasingo paklaidos) ir originalių MATOMŲ lajų kaukėje (iki 1 px). Keturiuose artimuose kadruose nėra nė vieno pakeisto pikselio už pačios kaukės; bendrame kadre liko vienas krašto antialiasingo pikselis.
- Abi atskiros originalios Map Engine draft patikros praėjo su nekeistomis apsaugomis. Bendras kandidatas sukurtas tik laikinoje peržiūros kopijoje; canonical SVG / ledger šiame parengime neliesti.

Atkuriamas paketas: `reproduce.py`, `geometry-scope.json`, `preservation-proof.json`, `independent-review.json`, `render-manifest.json`, abiejų atskirų draft rezultatai ir tikslios užklausos. Skaičiavimams naudota Shapely 2.1.2, PNG eksportams Inkscape 1.4. Kodas parengtas pagal dabartinius šaltinius, o ne realaus pasaulio naujus matavimus.

## Istorinis vietinis kandidato vertinimas

Parengusiam agentui apžiūrėjus tikrus eksportus: H grafikos kandidatas — 9/10. Aiškus pagerėjimas: išnyko didelis detalumo skirtumas tarp naujų kiemo medžių ir senos plokščios augalijos; mažos, vidutinės ir sujungtos lajos naudoja tą pačią spalvų bei vidinės šviesos šeimą. Veja, salelių struktūra, keliai, stogai ir žinomi praėjimai nepakeisti. Tai dar nėra galutinis root / gyvos peržiūros priėmimas ir ne viso kvartalo 9/10.

Išliko šaltinio kampuoti lajų kraštai. Jie sąmoningai neapvalinami už patikrinto kontūro. Labai arti A pietuose galima matyti ankstesnį sudėtinių vejos sluoksnių sandūros brūkšnį; jis matomas ir prieš pataisą, neturi dangos tarpo ar naujos judėjimo kliūties ir priklauso bendram K kontūrų užbaigimui. Naujų faktinių medžių ar želdynų įrengimo sprendinių be šaltinio nesiūloma.

## Patikrinti ar atkurti paketą

Tik išsaugotų failų vientisumui pakanka standartinės Python bibliotekos:

```bash
python map_engine/reviews/H-vegetation-2026-12-09/reproduce.py --check
```

Perskaičiuoti abu tikslius request į atskirą laikiną katalogą, nepritaikant jų dabartiniam žemėlapiui:

```bash
python -m pip install -r map_engine/reviews/H-vegetation-2026-12-09/requirements.txt
python map_engine/reviews/H-vegetation-2026-12-09/reproduce.py --replay --output /tmp/ravylume-h-replay
```

Reikia Inkscape 1.4. Bazė paimama iš įrašyto G Git commit. Jei jo nėra vietinėje istorijoje, pateikiamas `--base-svg /kelias/iki/tikslaus-G-map.svg`; priimamas tik pradinis bb1e90de SHA. `--replay` nuosekliai tikrina nepakitusias zonų apsaugas, tikslų kandidatą, visus senus objektų baitus ir lapų geometriją / grafiką, naujų pigmentų aprėptį bei penkis tikrus prieš / po kadrus. Komanda neturi approve / apply veiksmų ir nekeičia originalo. Reprodukavimo PNG baitai gali skirtis keičiantis rendererio aplinkai; originalūs PNG ir jų kameros atskirai surišti manifeste.

Galutinis pritaikymas ir publikavimas užregistruoti atskiruose aukščiau nurodytuose įrašuose; `file-manifest.json` apima nekintamą techninį payload, o ne būsimas priėmimo pastabas.

2026-12-09 nepriklausomoje parengto paketo patikroje `--check` praėjo, o švarus `--replay` atkuria tikslų 69cacd28 kandidatą, 13 grupių ir 310 užpildų figūrų. Abu nuoseklūs zonų guards praėjo, visi 913 seni raw objektų fragmentai ir 1976 ankstesni lapų parašai / tvarka sutampa. [Atkūrimo rezultatas](replay-result.json).

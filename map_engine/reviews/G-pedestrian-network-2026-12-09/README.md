# G — pėsčiųjų ir dviračių tinklo baigtinė peržiūra

Šis paketas tikrina **visą iš anksto deklaruotą G inventorių** pasirinktomis teigiamo pločio jungtimis ir aiškiai išvardija nepatvirtintus galus. Jis nekeičia žemėlapio ir nekuria naujų takų. Tai esamo 2D brėžinio topologijos ir skaitomumo įrodymai, ne visų maršrutų dinamika, durų inventorizacija ar prieinamumo atitikties patvirtinimas.

## Įvestis ir apimtis

Vienintelė šių skaičiavimų bazė — F etapo SVG `c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0`. `g_geometry.py` perskaito jau paskelbtą nekintamą F paketą per jo `Payload` klasę. Patikrinami archyvo ir visų saugomų failų baitai, tada privalomai sutikrinami žemėlapio, išgautos geometrijos `7fc096...` ir tinklo `b55f168...` SHA. Ankstesnio kompiuterio, scratch kelio, vendored runtime ar išpakuotų F duomenų kopijos nereikia.

Jei vėliau keičiama vien grafinė skersinių siūlių danga, šio paketo negalima tiesiog pervadinti naujo SVG įrodymu. Reikia atskiro tikslaus originalių lapų / žemės geometrijos išsaugojimo ryšio. Pasirinktinis `--svg` sąmoningai priima tik tikslų bazinį c09 failą.

`scope-and-known-unknowns.json` apima 17 baigtinių inventoriaus grupių: abi dviračių įvažų sankirtos, trys pėsčiųjų perėjos, A takai ir rezervas, B galvos/fasado/pietų jungtys, C žinomos išorinės prieigos, D išorinė ir tikra kiemo danga, Liepojos g. 2, 4 ir 6 prieigos. Išsaugoti **26 teigiami koridoriaus liudijimai ir dvi teigiamo ilgio tiesioginės dviračių dangų briaunos**. Keli liudijimai tikrina tą pačią svarbią jungtį skirtingu pločiu; skaičius nėra 26 atskirų viso kvartalo maršrutų pažadas. Vienas išsaugotas nesėkmingas C bandymas rodo nepatvirtintą tęsinį po šiauriniu stogeliu. Atskirai išsaugotas pietų dviračių per siauro spalvų modelio neigiamas rezultatas.

## Esminiai rezultatai

- A: atėmus visas užimtas vietas, veją, pastatų kūnus ir bortus, nuo A persėdimo rezervo iki dokumentuotos Kretingos g. 51 šiaurinės laiptų prieigos telpa 1,20 m geometrinis koridorius, apie 55,76 m ilgio. Automobilio vieta blokuojama savo tikru 17,68 m² plotu; šoninis / galinis pėsčiųjų rezervas nėra automobilio kliūtis. Konkrečios aptarnaujamos durys ir vieno lygio ryšys lieka nepatvirtinti.
- B/C: 12 iš 13 pasirinktų išorinių koridorių turi 0,60 m liudijimus. B šiaurinės 1,80 m projektinės dangos negalima laikyti bortu vien dėl žodžio jos `data-part`; importuoto borto vietinis uždengimas remiasi ankstesne B peržiūra. Žinomo vakarinio įėjimo stogelis nėra žemės kliūtis. `door-7` bei po stogeliu esantis tęsinys lieka tikrintini.
- Šiaurinis dviračių kirtimas tiksliai jungiasi 2,6788 m ir 2,5930 m briaunomis. Dvigubų skersinių kontūrų klausimas yra grafikos interpretacija.
- Pietuose raudonas dangas skiria 9,895 m tikras gatvės kirtimas. Modelis, kuriam leidžiama tik raudona danga ir asfaltas, turi neigiamą rezultatą: jis praleidžia jau nupieštus šaligatvio užpildus ties briaunomis. Įtraukus tikrus esamus pereinamuosius dangų lapus, per pažymėtą kirtimą telpa tiesus 0,80 m koridorius, 12,673 m ilgio. Jo plotas už pradinės dangų aibės yra tik 4,69 × 10⁻¹⁵ m². **Naujo raudono tako per gatvę nesiūloma.**
- Visų trijų pėsčiųjų perėjų esami dažai ir jų tikros prieigos sudaro teigiamus 0,60 m koridorius. Dažų juostų galai natūraliai nepasiekia šaligatvio 0,198–0,271 m; audito ašis tęsiama daugiausia 0,75 m kiekviename gale, liekant esamoje kelio / šaligatvio dangoje. Pietinėje vidinėje sankirtoje atskirai pažymėtas mažesnis nei 1 mm koordinatės siūlės normalizavimas.
- D/E: keturi atrinkti išorinės / tikros kiemo dangos liudijimai praeina 0,60 m skersmens disko ir papildomą 0,0005 m išgavimo rezervą. D žemasis stogas neįtraukiamas, L sienelė išlieka kliūtimi. Kiemo 2,9983 m kontaktas sutampa su išsaugotu bortu; jis nevadinamas patvirtintu laisvu / vieno lygio įėjimu. Gyvenamųjų prieigų danga atskirta nuo pamatų, pakopų ir nepatvirtintų praėjimų po korpusais.

0,60 m, 0,80 m ir 1,20 m yra čia pasirinkti **geometrinių liudijimų pločiai**, ne teisinės normos ar siūlomos minimalios projektavimo vertės. Brėžinys nepatvirtina nuolydžio, aukščio, eismo pirmumo ar durų naudojimo. Užimtos vietos yra geometrinės kliūtys; judantis eismas ir žmonės nesimuliuojami.

## Baitų patikra ir atkūrimas

Tik archyvo failų patikrai pakanka standartinės Python bibliotekos:

```bash
python map_engine/reviews/G-pedestrian-network-2026-12-09/reproduce.py --check
```

Perskaičiuoti visus liudijimus į atskirą katalogą:

```bash
python -m pip install -r map_engine/reviews/G-pedestrian-network-2026-12-09/requirements.txt
python map_engine/reviews/G-pedestrian-network-2026-12-09/reproduce.py --replay --f-package map_engine/reviews/F-network-model-2026-12-09 --output /tmp/ravylume-g-replay
```

Norint papildomai tikrinti tikslų bazinį SVG, pridėti `--svg /kelias/iki/c09-map.svg`. Atkūrimas remiasi archyvuota baze ir nekeičia dabartinio `planas/map.svg`. Programa sukuria naujus JSON ir du aiškiai pažymėtus diagnostinius PNG. Publikuotų JSON ir PNG baitai saugomi manifeste; naujų PNG baitai gali skirtis pagal grafikos aplinką.

A/B/C srityse 1 µm normalizavimas sprendžia skirtingai suapvalintų to paties paviršiaus galų topologiją; kiekvienas liudijimas papildomai pateikia plotą už neapvalinto domeno. Zebra atveju riba 1 mm įrašyta atskirai. Tai nėra leidimas paslėpti tikrus fizinius tarpus.

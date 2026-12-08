# KL-Z002 — rytinės aikštelės šiaurinio galo B etapo peržiūra

Data: 2026-12-08. **Peržiūrėtas B sprendinys pritaikytas pagrindiniame SVG.**
Geometrijos, vaizdo, išsaugojimo ir riboto manevrų modelio patikros praėjo.
Privalomos vietinės patikros praėjo: 153 Python testai, 15 viewer grupių,
source ir dviejų zonų validavimas bei publikavimo build. Paskelbimas taip pat
patvirtintas: GitHub CI praėjo, vieši SVG baitai sutampa, gyvas Chrome patikrintas.

## Tikslas ir pasirinkimas

Ilgos rytinės aikštelės šiaurinis bortas uždarė pravažiavimą ties pirmomis
vietomis; nuo gretimo tako jį skyrė veja. B etapas suteikia šiam galui
manevravimo erdvę ir pėsčiųjų jungtį, išsaugant esamas dvi parkavimo eiles.
Tai esamo 2D projekto tobulinimas, ne nauja realios teritorijos inventorizacija.

Pasirinkta **38 vietos (19 + 19), 6,00 m naudingo gylio ir 14,641913 m
naudingo pločio šiaurinė manevravimo galva bei atskiras 1,80 m takas**.
Esamas pravažiavimas lieka 4,989952 m pločio; 6,00 m reiškia naujos galvos
gylį, o ne pravažiavimo praplatinimą per visą eilę. Vietų gylis
4,975980 m, eilės ilgis 49,390833 m, žingsnis apie 2,60 m.

Galvos išorė siekia V−6,15, o 0,15 m vidinis bortas palieka laisvą
kraštą V−6,00. Šoninės laisvos ribos U0,15–14,791913, šiaurinių vidinių
kampų spindulys 0,85 m. Koordinačių pradžia yra (97,554; 202,194), vietinė
U ašis pasukta 3,625251°, V nukreipta išilgai eilės į pietus. Naujos
galvos išorinis dangos plotas apie 91,464910 m².

Pagrindinis pėsčiųjų takas eina už galvos, V−7,95…−6,15, o 1,80 m
anga per šiaurinį bortą pasiekia V−6,00. Jungtis remiasi į esamą įstrižą
taką. Ji nesuteikia naujo patvirtinimo `door-21` ar tikrintinam `door-26`.
Importuotas bortas išlieka su tikslia ankstesne geometrija bei stiliumi;
projektinė tako danga vietiškai uždengia jungties pėdsaką. Tai nėra
istorinio borto iškirpimas šaltinyje. Mažas 0,039908 m² užpildas ties
esamu kampu pašalina ankstesnį matomą juodą išsikišimą.

## Išsaugotas piešinys ir vaizdo patikra

Pakeisti tik `east-paver-drive` ir `court-concrete-north`. Pridėti
`stage-b-north-pedestrian-link`, `stage-b-north-walk-curbs` ir
`stage-b-terminal-bay-marks`. Objektų nepašalinta. Abi parkavimo dangos,
visi 36 ankstesni vietų skyrikliai, šoniniai bortai, „Maximos“ kontūras,
esamos takų ir gatvės atramos bei durų žymekliai išliko tikslūs.
Visi 29 bendri definitions išsaugoti. Mažojo kiemo A etapas nepakeistas.

Galutiniame artimame renderio vaizde tako danga tęstinė, 1,80 m anga
matoma, vienas galvos bortas susijungia su esamais šoniniais bortais.
Pietvakariniame tako sujungime nebeliko atskiro juodo išsikišimo ar balto
dangos tarpo. Likusi importuota vertikali kraštinė eina palei veją.

## Ribotas manevrų palyginimas

Vienas 4,50 × 1,80 m automobilio kėbulas: ratų bazė 2,70 m, iškyšos po
0,90 m, mažiausias galinės ašies spindulys 4,20 m. Veidrodžiai neįtraukti.
Kitos vietos modeliuotos kaip visiškai užimti jų stačiakampiai. Pėsčiųjų
takas nepriskirtas važiuojamam paviršiui.

| Variantai pradiniame ribotame modelyje | Rezultatas |
| --- | --- |
| 38 vietos, esamas aklinas galas | Trasa per nustatytą paiešką nerasta |
| 36 vietos, pašalinta pirma pora, išorinė riba neplečiama | Trasa per nustatytą paiešką nerasta |
| 38 vietos ir nominali 3 m galva | Trasa per nustatytą paiešką nerasta |
| 38 vietos ir nominali 5 m galva | Rasta pirmyn–atgal–pirmyn trasa |
| 38 vietos ir nominali 6 m galva | Rasta pirmyn–atgal–pirmyn trasa |

Pradinis palyginimas naudojo stačiakampes galvas su 0,15 m vidiniu
šiauriniu bortu, todėl nominalus 6 m variantas turėjo 5,85 m laisvo gylio.
Pasirinkta trasa paskui nepriklausomai patikrinta pagal tikro kandidato
6,00 m laisvą gylį, šoninius atitraukimus ir 0,85 m kampus. Paieškos
nesėkmė nėra geometrinio neįmanomumo įrodymas; rastos trasos nevadinamos
optimaliomis.

| Galutinės 6 m geometrijos trasa | Krypties pakeitimai | Tankiai patikrintos padėtys | Rezultatas |
| --- | ---: | ---: | --- |
| Apsisukimas, visos 38 vietos užimtos | 2 | 2 700 | PASS |
| Pirmos vakarinės vietos atvykimas | 3 | 1 665 | PASS |
| Išvykimas iš pasiektos vakarinės pozos | 0 | 1 260 | PASS |
| Pirmos rytinės vietos atvykimas | 1 | 1 575 | PASS |
| Išvykimas iš pasiektos rytinės pozos | 0 | 1 260 | PASS |

Visose **8 460** padėtyse – 0 susidūrimų ir 0 išėjimų už leistinos
geometrijos. Nepriklausoma rekonstrukcija naudojo ne didesnį kaip 0,01 m
galinės ašies žingsnį, 0,10 m kėbulo rezervą ir papildomą 0,011 m tarpinių
padėčių apgaubimą. Parkavimo modelyje laisva tik tikrinama vieta; likusios
37 užimtos. Išvykimo pradžia sutampa su faktiškai pasiekta atvykimo poza.
Vakarinės vietos atvykimas sudėtingesnis: reikia trijų krypties pakeitimų.

Tai yra apsisukimo ir **dviejų pirmų vietų**, o ne visų 38 vietų manevrų
patikra. Modelis nevertina posūkio iš gatvės, didesnio transporto,
veidrodžių, durų atidarymo, nuolydžių ar realaus įrengimo atitikties.
Vairavimo kampo kitimo greitis neribotas. Visa analizė yra brėžinio modelio
įrodymas su nurodytomis prielaidomis.

## Aprėptis ir įrodymai

B etapui įvesta atskira `KL-Z002` / `maxima-east-parking` darbo zona,
`boundary_ref: zone-kl-z002-stage-b-edit-envelope-20261208`.
Galutinė aprėptis — 423,815923 m² ir 720 kontūro taškų, be techninių
jungiamųjų koridorių. Saugoma 12 atramų, vienas konkretus SVG „Maximos“ pastato
kontūras, dvi jungtys ir visos šešios privalomos politikos. Tikslų kontūrą
bei patikros rezultatus pateikia
[aprėpties auditas](KL-Z002-stage-b-scope-2026-12-08.json).
Darbo apvalkalas nėra kadastro riba; jo realios vietos statusas lieka
`needs-verification`.

- [Išsaugojimo auditas](KL-Z002-stage-b-preservation-2026-12-08.json).
- [Manevrų modelio santrauka](KL-Z002-stage-b-maneuver-2026-12-08.json).
- [Atkuriamo modelio failai](KL-Z002-stage-b-model-2026-12-08/).

Peržiūrėtas matomas kandidatas:
`9260eeb1f8273db4ad3361537b8b994557f06ce7e3b6c4380136f186032c0866`.
Jo bazė – A etapo SVG:
`1d017c9a5f8647bb0d4a169a53829632accf9f2dcca8f09c4547d20d2b2055a9`.
Peržiūrėtos užklausos SHA-256:
`a4c11c6acf4fd1b873f4e8e61719a58dc9ba9bfb86cc446472379c1ba5a63191`.
Nevaizduojamo darbo kontūro parengimas gali pakeisti galutinį SVG hash;
matomos geometrijos atitiktis tada tikrinama atskirai.

## Audituotas pritaikymas

Parengimo įvykis `event-20261208T212235Z-15c3d0a4ccb14783` pridėjo nematomą B darbo ribą
ir vieną stabilų ID esamam tikram „Maximos“ pastato kontūrui. Visi matomo
piešinio įrašai išliko identiški. Tikras kontūras sutampa su esamu stogo
clip; visas pastato owner lieka geometrijos atrama. Taip pastato footprint
apsauga remiasi tikru kontūru, o ne nukirptos vidinės tekstūros raw aprėptimi.

Išdėstymo įvykis `event-20261208T212401Z-833b99a4ae2e4466` pritaikė peržiūrėtą kandidatą.
Galutinio SVG SHA-256:
`bbc920f81975ced60fb9dace659cef1a88cdcac30b83201ce410b794c9a65444`.
Matomo kandidato ir pritaikyto SVG visų piešimo įrašų parašai sutampa.
Abi tikslios zonos ir visos ankstesnės A apsaugos išlieka.

[Nepriklausomas QA](KL-Z002-stage-b-qa-2026-12-08.json) ir išsaugojimo
auditas patvirtina tikslų pritaikymą. Privalomų vietinių testų rezultatai
pateikti [patikrų ataskaitoje](KL-Z002-stage-b-validation-2026-12-08.json).

## Publikavimo priėmimas

B etapo priėmimas **užbaigtas: 5 iš 5 kriterijų, 100 % šio etapo**.
Tai nėra viso kvartalo baigtumo procentas.

Pritaikymas paskelbtas per [PR #4](https://github.com/EdgarasPet/ravylume-kvartalo-planas/pull/4),
leidinys `4adb4093a8d7965732f861d555a1470132b8ab28`.
[GitHub Actions #59](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48165675726)
baigėsi sėkmingai. Viešo leidinio 1 153 991 SVG baitas identiškas
patikrintam pagrindiniam SVG. Chrome rodo tą pačią leidinio, žemėlapio
ir viewer tapatybę, 885 žemėlapio objektus, įskaitant visus tris naujus B objektus.

[Publikavimo ir gyvo vaizdo įrodymai](KL-Z002-stage-b-publication-2026-12-08.json)
apima [šiaurinio galo ekraną](KL-Z002-stage-b-live-2026-12-08.jpg) ir
[visos aikštelės ekraną](KL-Z002-stage-b-overview-2026-12-08.jpg).
Tai tikros paskelbto puslapio ekrano nuotraukos, ne atskiras maketas.

Kitas darbas — 3 etapas (C): likusios „Maximos“ aikštelės ir prieigos.

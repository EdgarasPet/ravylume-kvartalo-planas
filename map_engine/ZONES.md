# RAVYLUME — zonų darbo sistema

## Paskirtis

Pastatų ir pagrindinės gatvės pagrindą išsaugome, o aikšteles, takus ir
želdynus tobuliname aiškiai apibrėžtose darbo zonose. Kiekviena zona turi
pastovų ID/kodą, vardą, kilmę, ribą, privalomas funkcijas ir DNR profilį.
Vartotojui pakanka pasirinkti zoną, priartinti ją ir nurodyti tikslą.

## Viena geometrijos tiesa

- `planas/map.svg` saugo piešinį ir nevaizduojamus darbo kontūrus `<defs>`.
- `registry.json` saugo nuorodas, vardus, kilmę, politiką ir DNR. Jame nėra
  antro redaguojamo koordinačių rinkinio.
- Tikslios zonos bbox ir peržiūros kontūras kiekvieną kartą išvedami iš SVG.
- Sritys be `boundary_ref` yra paieškos langai; jų rėmai nėra tikros ribos.
- Bendro objekto bbox sankirta su zona reiškia paieškos kandidatą, ne leidimą
  keisti visą objektą.

## Pirmasis pilotas

**KL-Z001 — Mažojo kiemo aikštelė**, ID `small-courtyard`.

Pradinė darbo riba yra užfiksuotas esamo projektinio aikštelės paviršiaus
išorinis kontūras. Jos kilmė: `fcf28bed58a3ef9796fa67ae726e205de4aecd68`, objekto
`f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0` dalis `court-footprint`.

Šis paskelbtas pasiūlymas jau apima 2026-12-07 atliktą maždaug 2,4–2,8 m
pietinio krašto pertvarką. Nauja darbo riba **nepatvirtina šios pertvarkos
atitikties kadastrui ar realiai teritorijai**. Pasirinktas 2D variantas lieka sąlyginis; prieš realų įgyvendinimą
išorines sąlygas reikia sutikrinti. Ribos statusas
`needs-verification`, oficialus aikštelės adresas nepatvirtintas.

Zonų sistemos įvedimas matomos geometrijos nekeitė. Vėlesniu 2026-12-08
„Go all in“ pavedimu pasirinktas 11 vietų projektinis pasiūlymas tame pačiame
kontūre. To varianto pastatai, takai, jungtys ir konteinerių figūros buvo išsaugoti.
Vėlesni pavedimai tikslino vidaus takų paskirtį ir talpą; šių etapų istorija
išsaugota peržiūrose.

**Aktualus 2026-12-08 rezultatas — 13 vietų: 4 įprastos vakaruose,
8 rytuose ir viena A tipo rezervacija.** Įprastos vietos yra 5,10 × 2,50 m,
centrinis pravažiavimas 6,00 m, abipus eilių numatyti 1,80 m takai su
konkrečiomis išorinėmis jungtimis. Šiaurinių lygiagrečių vietų nebėra.
Tai pagrindiniame SVG įgyvendintas projektinis sprendinys; jo parametrai
ir ribos aprašyti [DESIGN-DNA.md](DESIGN-DNA.md) bei
[13 vietų peržiūroje](reviews/KL-Z001-concept13-2026-12-08.md).
Dabartinę darbų būseną nurodo `work.json`.

13 vietų varianto darbo apvalkalas
`zone-kl-z001-13-space-walk-envelope-20261208` išsaugo pirminę zoną ir
ankstesnį bortų redagavimo apvalkalą. Jo papildomi 9,191101600 m² apima
tik konkretaus rytinio pėsčiųjų tako dažą; tai nėra parkavimo arba
kadastrinės teritorijos plėtra. Visos 24 saugomos atramos, penkių jungčių
geometrija ir šešios privalomos politikos išliko. Pagrindas —
[aprėpties auditas](reviews/KL-Z001-concept13-scope-2026-12-08.json) ir
[išsaugojimo patikra](reviews/KL-Z001-concept13-preservation-2026-12-08.json).

[12 vietų 5 + 5 + 2 variantas](reviews/KL-Z001-user-contour-2026-12-08.md)
ir jo matmenys lieka istorija. Dabartinis 4 + 8 + A nėra universalus
kitų zonų šablonas; jų kontūrai ir veikiantys ryšiai nustatomi atskirai.

## A etapo aplinkos aprėptis

2026-12-08 pagrindiniame SVG pritaikytas platesnės kiemo aplinkos A etapas:
keturi šiauriniai želdynai, jų viengubi bortai, vietinės techninio pastato
prieigos sandūros ir trys siūlomi medžiai. 13 vietų išdėstymas išsaugotas.
**A etapas paskelbtas; vieši SVG baitai ir gyvas Chrome vaizdas patikrinti.**

Aktualus `boundary_ref` yra
`zone-kl-z001-stage-a-edit-envelope-20261208`; apvalkalo plotas
765,1513469744325 m², prie ankstesnio apvalkalo pridėta
168,1291625472428 m². Ankstesni ribų aprašai išsaugoti. Keturios 0,02 m
pločio techninės jungtys sujungia redagavimo kontūro dalis. Jos nėra
fiziniai takai ir nesukuria SVG dangos ar naujo judėjimo maršruto.
Aprėpties plotas nepervadinamas parkavimo arba kadastrinės teritorijos
plėtra.

Ribotam `d140…` antros atkarpos galo trumpinimui pirmos atkarpos dažymo
elementai parengimo metu gavo atskirus ID ir išliko saugomi. Po matomo
pakeitimo atkurta viso d140 objekto apsauga. Galutinis rinkinys —
26 atramos (ankstesnės 24 ir du pirmos atkarpos elementai) bei du
`protected_footprint_ids` pastatų kontūrai. Šešios privalomos politikos
ir penkios deklaruotos jungtys išliko.

Pagrindas ir priėmimo būsena —
[A etapo peržiūra](reviews/KL-Z001-stage-a-surroundings-2026-12-08.md),
[aprėpties auditas](reviews/KL-Z001-stage-a-scope-2026-12-08.json) ir
[išsaugojimo patikra](reviews/KL-Z001-stage-a-preservation-2026-12-08.json).
Pritaikyto originalo ir paskelbto vaizdo sutapimas tikrinamas atskirai;
aktuali patikrų bei paskelbimo būsena lieka `work.json`.

## KL-Z002 — rytinės aikštelės B etapo aprėptis

B darbo zonos ID `maxima-east-parking`, kodas **KL-Z002**, vardas
„Maximos rytinė aikštelė“. Įvesta atskira nuo KL-Z001 riba:
`zone-kl-z002-stage-b-edit-envelope-20261208`. Tikslus 423,815923 m² darbo
apvalkalas turi 720 kontūro taškų ir sudarytas iš faktiškai keičiamų dangų
bei jungčių, be techninių jungiamųjų koridorių; senas bbox lieka tik
paieškos atrama. Saugoma 12 atramų, vienas konkretus SVG „Maximos“ pastato
kontūras, dvi jungtys ir visos šešios privalomos politikos. Tikslią sudėtį pateikia
[aprėpties auditas](reviews/KL-Z002-stage-b-scope-2026-12-08.json).
Reali teritorijos riba lieka `needs-verification`; privalomas darbo
kontūras savaime nėra kadastrinės priklausomybės patvirtinimas.

Pritaikytame pasiūlyme išlieka 38 vietos (19 + 19), visi 36 esami
skyrikliai ir esama 4,99 m pravažiavimo juosta. Šiaurėje numatyta
6,00 × 14,64 m laisva manevravimo galva ir atskiras 1,80 m takas į esamą
įstrižą jungtį. „Maximos“ pastato, gatvės, esamų takų bei durų atramos
saugomos. Importuota jungties borto geometrija ir stilius išsaugomi;
projektinė danga uždengia tik jungties pėdsaką. KL-Z001 ribos, 26 atramos,
penkios jungtys ir matoma A etapo geometrija išlieka.

[Modelio santrauka](reviews/KL-Z002-stage-b-maneuver-2026-12-08.json)
apima apsisukimą ir pirmų vakarų bei rytų vietų atvykimą/išvykimą vienam
4,50 × 1,80 m automobiliui. Tai penki konkretūs maršrutai, ne visų 38 vietų,
gatvės posūkio ar normų atitikties patvirtinimas. Pėsčiųjų plotas šiose
trasose nelaikomas manevravimo danga.

Geometrijos ir vaizdo peržiūra, audituotas pritaikymas bei paskelbimas užbaigti.
Vieši SVG baitai identiški patikrintam šaltiniui; gyvas Chrome vaizdas patikrintas.
[B etapo peržiūra](reviews/KL-Z002-stage-b-north-end-2026-12-08.md),
[išsaugojimo auditas](reviews/KL-Z002-stage-b-preservation-2026-12-08.json)
ir `work.json` seka šį priėmimą atskirai.

## Išsaugomos atramos ir jungtys

`protected_object_ids` saugo objektų geometriją ir jos transformacijas.
`protected_footprint_ids` papildomai nurodo esamame brėžinyje saugomus pastato
kontūrus, kurių negalima uždengti nauju objekto dažymu virš jų. Bendras gatvės
pagrindo paviršius nėra visą kvartalą draudžianti užėmimo zona.

`connections` rodo į konkrečias gyvas tako dalis. Nuorodos gali būti SVG ID
arba pora `object_id` / `data_part`. Nuorodos patikra įrodo, kad konkretus
elementas egzistuoja ir turi baigtinę geometriją; judėjimo, manevrų, laisvo
pločio ar teisinės atitikties ji savaime neįrodo.

Pradiniame pilote bendras takų objektas saugotas visas. Vėlesniu aiškiu
Edgaro pavedimu vidaus takai pertvarkomi, o septynios išorinės dalys ir
jungtys atskiriamos ID-only audito etapu. Jų geometrija, dažymas ir tėvinės
transformacijos saugomos. Kitos atramos ir privalomos politikos nekeičiamos.
Atkūrimo tvarka: naujas išdėstymas → ID-only būsena → ankstesnė visos grupės
registro apsauga → ID-only atšaukimas. Negalima palikti registro nuorodų
į neegzistuojančius ID.

## DNR ir pakartotinis naudojimas

`dna_profiles` nurodo bendrų medžiagų vaidmenis bei kompozicijos principus.
`layout_templates` saugo išdėstymo šeimas ir jų taikymo sąlygas. Šablonas
gauna konkrečios vietos kontūrą, jungtis ir reikalavimus. Jis neplečia
teritorijos, nemažina privalomų matmenų ir nekopijuoja ankstesnės vietos
absoliučių koordinačių.

Šiame etape `layout_templates` yra projektavimo šeimų metaduomenys.
Automatinis visos aikštelės išdėstymo generatorius dar neįgyvendintas;
pirmiausia reikia patikrinto ir priimto zonos pavyzdžio.

Patvirtintos zonos kortelėje išsaugome pasirinkimo priežastis, atmestus
variantus ir likusius neaiškumus. Tai projekto atmintis, prieinama kitai
sesijai be viso ankstesnio pokalbio skaitymo.

## Reikalavimų įrodymai

`rule_profiles` saugo dokumentų šaltinius ir konkretaus taikymo būseną.
Rezultatai: `passed`, `failed`, `unchecked`, `not-applicable`.

Pilote sutikrinti STR 2.03.01:2019 14.1 ir 16 punktai bei 1 lentelė,
taip pat STR 2.06.04:2014 31 lentelės išlipimo apsaugos pastaba. Brėžinio
rezervai tikrinami skaitmeniškai, tačiau tai neįrodo visos atitikties. Reikia nustatyti taikomą punktą, matavimo metodą ir realius
duomenis; nuolydžiams, inžineriniams tinklams bei aptarnavimui gali reikėti
papildomų duomenų už 2D geometrijos ribų.

## Darbo eiga

```bash
python -m map_engine.cli zones
python -m map_engine.cli zones KL-Z001 --check
python -m map_engine.cli zones KL-Z001 --geometry
python -m map_engine.cli context --zone KL-Z001 --limit 15
python -m map_engine.cli export --zone KL-Z001 --output .map-work/zone-review.svg
```

Pataisos užklausoje pateikiamas `zone_id: "KL-Z001"`. Toliau taikoma
esama draft → diff → check → tikros autorizacijos užfiksavimas → apply eiga.
Zonos ribos ir atramų apsauga galioja ir praleidus `zone_id`.

Į 9/10 kokybės tikslą einame palyginę 2–3 variantus vienodame kontūre:
talpą, manevrus, pėsčiųjų kelią, konteinerių aptarnavimą, želdynus ir bendrą
vaizdą. Esminis nepatikrintas klausimas negali būti paslėptas aukštu balu.

## Ankstesnis piloto variantas ir atviri realios vietos klausimai

Palygintas ankstesnis 10 vietų variantas, analitinė 12 įprastų vietų schema
ir du 11 vietų pasiūlymai su A vieta. Pasirinktas **4 + 6 ir A vakaruose**:
paprastesnis rastas manevras, vientisas šiaurės rytų želdynas, laisvi
pietiniai išlipimo pakraščiai. Tai nėra maksimalaus teoriškai įmanomo vietų
skaičiaus įrodymas. Pilnas pagrindimas —
[KL-Z001 peržiūroje](reviews/KL-Z001-2026-12-08.md).

1. Realiais šaltiniais patvirtinti kontūrą, ankstesnį pietinio krašto
   pastūmimą ir oficialaus adreso ryšį.
2. Nustatyti prieinamų vietų poreikį visame objekte ir teisingą vietą prie
   aptarnaujamo įėjimo, prieinamą maršrutą, nuolydžius ir aukščius.
   Ankstesnio varianto A lokacijos pašalinimas nepatvirtino teisinės
   išimties; dabartinė A rezervacija savaime nepatvirtina viso maršruto.
3. Patikrinti atliekų aptarnavimą, gaisrinę prieigą, tinklus ir kitus
   realiai taikomus reikalavimus.
4. Kitą vartotojo parodytą vietą pradėti nuo atskiro kontūro ir jungčių,
   naudojant išsaugotus DNR principus bei šio piloto patirtį.

## C etapas — vietinės pataisos už A/B darbo kontūrų

C etapo trijų objektų prieš / po dažo apvalkalai nesikerta su KL-Z001
ar KL-Z002. Naujo tikslaus kontūro nekurta ir bbox paieškos langui
nesuteikta redagavimo zonos reikšmė. Užklausa nenurodo `zone_id`;
engine toliau tikrina abi privalomas zonas, visas jų ribas, atramas,
bendrų jungčių geometriją ir pastatų kontūrus.

Nepriklausomas [C aprėpties auditas](reviews/C-maxima-finishes-scope-2026-12-08.json)
leidžia tik vieną `d`, du `fill` ir tikslius trijų objektų kilmės
metaduomenis. Visi kiti SVG baitai, registras bei A/B sutartys identiški.
Tai konkrečios trijų objektų pataisos apimtis, ne leidimas kitoms
kvartalo pertvarkoms. Publikavimo priėmimas užbaigtas: vieši SVG baitai
ir gyvas Chrome sutampa su patikrintu C šaltiniu.

## D etapas — šiauriniai vietiniai pakeitimai

D keičia 18 konkrečių objektų ir prideda 7 vietinius objektus.
Jų prieš / po apvalkalai nesikerta su KL-Z001 ar KL-Z002; request
nenaudoja `zone_id`. Abi privalomos zonos, 39 saugomos atramos ir
7 deklaruotos jungtys lieka patikrintos, registras nepakitęs.
`whole-district` išlieka paieškos langas ir darbo kontekstas.

[D aprėpties auditas](reviews/D-north-building-scope-2026-12-09.json)
patvirtina 867 kitų objektų, 1 881 kitos piešimo figūros, visų 30 bendrų
aprašų bei A/B/C rezultatų išsaugojimą. Paviršių ir parkavimo patikra
aprašyta [D peržiūroje](reviews/D-north-building-2026-12-09.md).
D publikavimo priėmimas užbaigtas: vieši SVG baitai ir gyvas Chrome sutampa su patikrintu D šaltiniu.

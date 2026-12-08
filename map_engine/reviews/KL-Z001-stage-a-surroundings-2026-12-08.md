# KL-Z001 — A etapas: mažojo kiemo aplinka

Data: 2026-12-08. **Būsena: A etapas užbaigtas, paskelbtas ir patikrintas
gyvame Chrome. Šio etapo priėmimas — 100 %.**

Pagal Edgaro „Go“ tęsti peržiūrėtą pirmąjį kvartalo darbų etapą į
pagrindinį mapą perkeltas platesnės kiemo aplinkos sprendinys. Galiojantis
vartotojo leidimas užbaigti šį RAVYLUME darbą apima patikrintą paskelbimą.
Įvykių autorizacijos nuorodos užfiksuoja šį tikrą pavedimą; jos nėra naujas
vartotojo atsakymas. Tai projektinis vektorinis teritorijos planas.

## Rezultatas

| Dalis | Pritaikytas sprendinys |
| --- | --- |
| Šiauriniai želdynai | Sutvarkyti keturi kontūrai: du virš kiemo, siauras į rytus nuo techninio pastato ir naujas prie pagrindinio pastato šiaurinės pusės. |
| Bortai | Vienas fizinis 0,15 m bortas. Naujų dalių dažas telpa želdynų viduje. Pirmų dviejų želdynų pietuose išnaudojamos esamos atkarpos. |
| Šiaurinis takas | Tarp pirmų dviejų želdynų išlaikytas 1,80 m tarpas. Nepriklausomas SVG matavimas: 1,79999973 m. |
| Ketvirtas želdynas | Sušvelnintas kontūras išlaiko 2,40 m projektinį tarpą nuo gatvės krašto. |
| Techninio pastato prieiga | Sutrumpintas taką kirtęs seno borto galas; išsaugota esama durų ir tako danga. 3,60 m durų prieigos rezervui papildomo dažo nereikia. |
| Rytinė dangų sandūra | Atlaisvintas 1,1598285 m² seno želdyno ir šalinamų bortų pėdsakas užpildytas esama tako medžiaga; baltas plyšys uždarytas. |
| Medžiai | Pridėti trys projektiniai medžiai: vienas naujame šiauriniame želdyne ir du pagrindinio pastato priekiniame želdyne. Lajos bei šešėliai telpa vejos kontūruose. |
| Medžiagos | Esami vejos, trinkelių ir bortų aprašai; medžių piešinys iš esamo kiemo. Bendri raštai ir viso mapo paletė nekeisti. |

17 operacijų pakeitė keturis objektus, pašalino šešis senų bortų objektus
ir pridėjo keturis naujus: vieną želdyną bei tris medžius. Dviejų želdynų
objektai išlaiko savo ID, bet jų sluoksnių vieta pritaikyta prie bendros
tako dangos, kad ši nebeuždažytų padidintos vejos.

## Išsaugotas 13 vietų kiemas

Abi parkavimo eilės, A rezervas, aikštelės pagrindas, 6,00 m pravažiavimas,
abu takų tinklo objektai, šeši konteineriai ir keturi esami projektiniai
medžiai išliko. Talpa lieka **4 vakarų + 8 rytų + A = 13 vietų**.
Ankstesnis [13 vietų sprendinys](KL-Z001-concept13-2026-12-08.md) nekeistas.

Nepriklausomas palyginimas su pradine paskelbta versija patvirtino
880 nepakitusių matomų savininkų ir 1868 nepakitusių figūrų. Jų tarpusavio
piešimo tvarka, visos pradinės bendros definitions, pastatai, gatvė,
bendras išorinis takas ir penkių deklaruotų jungčių geometrija išsaugoti.
Visų pakeistų, pašalintų ir naujų objektų rinkinys tiksliai sutampa su
peržiūrėta užklausa.

## D140 bortas ir darbo aprėptis

Pirmos d140 atkarpos geometrija bei abu dažymo sluoksniai nepakeisti.
Antroje išsaugota pradžia `(70.746010; 272.320098)` ir visas stilius;
galas sutrumpintas iš `(79.118; 272.816)` iki
`(77.185536903; 272.701534007)`, atitinkančio antro želdyno U14,45 kraštą.

Prieš geometrijos pakeitimą atskiru įvykiu pridėti du stabilūs pirmos
atkarpos ID ir nematomas darbo apvalkalas. Šiame parengime matomų figūrų
pokyčių buvo nulis. Tik vienam konkrečiam galinės atkarpos trumpinimui
viso d140 apsaugą pakeitė pirmos atkarpos tikslių dalių apsauga. Iškart po
layout apply viso d140 apsauga atkurta, abi papildomos nuorodos paliktos:
galutinai saugomos **26 atramos**. Papildyta rytinio pastato footprint
apsauga; techninio pastato apsauga išlieka. Šešios privalomos politikos ir
penkios jungtys nepakeistos; guard programos kodas nekeistas.

Dabartinis `zone-kl-z001-stage-a-edit-envelope-20261208` apima
765,151347 m², ankstesnis apvalkalas — 597,022184 m². Papildomi
168,129163 m² skirti tik A etapo redagavimo aprėpčiai. Visos trys
ankstesnės ribų definitions ir fizinė parkavimo riba išsaugotos.

Penkioms atskiroms dažo saloms sujungti į engine palaikomą vieną paprastą
žiedą deklaruoti keturi 0,02 m pločio techniniai redagavimo koridoriai.
Jie nesukuria fizinės dangos, tako arba maršruto. Paieškos langas atskirai
pritaikytas platesnei aplinkai; jis nėra tikroji redagavimo riba.

## Peržiūra ir tikslūs įvykiai

- Pradinio SVG SHA-256: `60d00fe3e7fb40679402d9ba80e5801e99b3bba3ccac5df5fdfa151040f54604`.
- Nematomo parengimo įvykis: `event-20261208T201855Z-71a8091fbea9425f`.
- Geometrijos draft: `draft-20261208T201919Z-0658782554af4124`.
- Geometrijos apply: `event-20261208T202137Z-faa551da48264120`.
- Galutinio SVG SHA-256: `1d017c9a5f8647bb0d4a169a53829632accf9f2dcca8f09c4547d20d2b2055a9`.

Pirmoje vaizdo peržiūroje rastas siauras baltas plyšys prie techninio
pastato. Jis pašalintas tiksliu atlaisvintos dangos užpildu. Perteklinis
durų prieigos paviršius atmestas, nes esama danga jau dengė visą rezervą.
Pakartotinė 2000 px peržiūra ir nepriklausomas formaliojo kandidato XML
palyginimas patvirtino galutinį vaizdą. Taip pat atskirai patikrintas
visų trijų medžių ir šešėlių tilpimas želdynuose.

## Patikros ir paskelbimas

| Patikra | Būsena |
| --- | --- |
| Prep diff / check, 0 matomų figūrų pokyčių | PASS |
| Galutinis layout diff / check, 49 pakitusios figūros | PASS |
| Nepriklausomas geometrijos išsaugojimas ir vaizdo peržiūra | PASS |
| Viso d140 apsaugos atkūrimas | PASS |
| Python testai | PASS — 153 testai |
| 15 viewer priėmimo grupių | PASS |
| Source validate ir zones check | PASS |
| Pages build | PASS — patikrinto SVG kopija baitas į baitą |
| Viešo SVG baitai ir gyvas Chrome | PASS — vieša kopija identiška patikrintam SVG; patikrintas gyvas vaizdas |

Pagrindimas: [aprėpties ir apsaugų auditas](KL-Z001-stage-a-scope-2026-12-08.json)
bei [geometrijos ir vaizdo patikra](KL-Z001-stage-a-preservation-2026-12-08.json).
Realių aukščių, tinklų ir viso kvartalo transporto bei prieinamumo
vertinimas priklauso tolesniems [kvartalo plano etapams](../KVARTALO-PLANAS.md).

## Paskelbimo įrodymas

PR #3 sujungtas į `main`, įgyvendinimo leidinys `ebb04ee21b5766b39bc3903c1ffd744375ffa4f7`.
GitHub Actions #57 užbaigė testus ir diegimą sėkmingai. Viešas SVG
baitas į baitą sutapo su vietoje patikrintu originalu. Debesų Chrome
patvirtintas tas pats map hash, trys nauji medžiai ir sutvarkyti želdynai.
Vietinio Chrome jungtis šioje sesijoje buvo nepasiekiama.

[Mašininis paskelbimo įrodymas](KL-Z001-stage-a-publication-2026-12-08.json).

![Paskelbtas A etapo planas Chrome](KL-Z001-stage-a-live-2026-12-08.png)

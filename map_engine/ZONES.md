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

Darbo riba yra užfiksuotas esamo projektinio aikštelės paviršiaus išorinis
kontūras. Jos kilmė: `fcf28bed58a3ef9796fa67ae726e205de4aecd68`, objekto
`f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0` dalis `court-footprint`.

Šis paskelbtas pasiūlymas jau apima 2026-12-07 atliktą maždaug 2,4–2,8 m
pietinio krašto pertvarką. Nauja darbo riba **nepatvirtina šios pertvarkos
atitikties kadastrui ar realiai teritorijai**. Pasirinktas 2D variantas lieka sąlyginis; prieš realų įgyvendinimą
išorines sąlygas reikia sutikrinti. Ribos statusas
`needs-verification`, oficialus aikštelės adresas nepatvirtintas.

Zonų sistemos įvedimas matomos geometrijos nekeitė. Vėlesniu 2026-12-08
„Go all in“ pavedimu pasirinktas 11 vietų projektinis pasiūlymas tame pačiame
kontūre. To varianto pastatai, takai, jungtys ir konteinerių figūros buvo išsaugoti.
Vėlesnis pavedimas tikslina vidaus takų paskirtį ir didina talpą; išorinės
jungtys lieka. Dabartinę eigą nurodo work.json ir DESIGN-DNA.md.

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
   Ankstesnės A lokacijos pašalinimas nepatvirtina teisinės išimties.
3. Patikrinti atliekų aptarnavimą, gaisrinę prieigą, tinklus ir kitus
   realiai taikomus reikalavimus.
4. Kitą vartotojo parodytą vietą pradėti nuo atskiro kontūro ir jungčių,
   naudojant išsaugotus DNR principus bei šio piloto patirtį.

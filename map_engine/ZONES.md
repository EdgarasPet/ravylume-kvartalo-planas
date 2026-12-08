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
atitikties kadastrui ar realiai teritorijai**. Iki projektavimo varianto
pasirinkimo išorines sąlygas reikia sutikrinti. Ribos statusas
`needs-verification`, oficialus aikštelės adresas nepatvirtintas.

Naujas zonų sistemos etapas nepakeičia matomų pastatų, dangų, vietų skaičiaus,
konteinerių ar takų. Tai aiškios tolesnio darbo ribos ir atmintis.

## Išsaugomos atramos ir jungtys

`protected_object_ids` saugo objektų geometriją ir jos transformacijas.
`protected_footprint_ids` papildomai nurodo esamame brėžinyje saugomus pastato
kontūrus, kurių negalima uždengti nauju objekto dažymu virš jų. Bendras gatvės
pagrindo paviršius nėra visą kvartalą draudžianti užėmimo zona.

`connections` rodo į konkrečias gyvas tako dalis. Nuorodos gali būti SVG ID
arba pora `object_id` / `data_part`. Nuorodos patikra įrodo, kad konkretus
elementas egzistuoja ir turi baigtinę geometriją; judėjimo, manevrų, laisvo
pločio ar teisinės atitikties ji savaime neįrodo.

Pilotą kertantis bendras takų objektas saugomas visas. Jo išorinių dalių
negalima pakeisti vien pasirinkus kiemą. Prieš tokį darbą reikia atskiro
audituoto padalijimo, išlaikančio esamą vaizdą ir jungtis, arba suderinto
kelių zonų projekto.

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

Pirmame pilote teisinių atstumų ir matmenų skaitinės normos dar neįvedamos.
STR nuoroda yra tyrimo šaltinis, ne įrodymas, kad dabartinė aikštelė atitinka
visą dokumentą. Reikia nustatyti taikomą punktą, matavimo metodą ir realius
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

## Kas toliau

1. Sutikrinti piloto darbo ribą su realiais šaltiniais ir pasirinkti
   vienodą kontūrą visiems projektavimo variantams.
2. Patikrinti įvažą, pėsčiųjų ryšius, konteinerių aptarnavimą ir taikomus STR.
3. Paruošti aikštelės variantus; dabartinis 10 vietų išdėstymas yra pradinė
   palyginimo būsena, 12 ar 14 vietų dar nėra patvirtinta talpa.
4. Pasirinktą rezultatą užbaigti ir išsaugoti sprendimų pagrindimą.
5. Tokiu pačiu būdu tikslinti gretimų zonų kontūrus ir bendras jungtis.

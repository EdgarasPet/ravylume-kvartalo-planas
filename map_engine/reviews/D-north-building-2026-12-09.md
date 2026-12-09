# D etapas — šiaurinis pastatas, parkavimas ir dangų užbaigimas

<!-- D_STATUS_BEGIN -->
**2026-12-09 pakartotinė peržiūra: D pirmas variantas paskelbtas, bet etapas grąžintas kokybės pataisoms.** Subjektyvus šiaurinės dalies vaizdo ir aiškumo vertinimas — apie 6,5/10. Toliau aprašytas 5/5 techninis priėmimas yra istorinis pakeitimų paketo įgyvendinimo faktas; jis nepatvirtina galutinio D zonos dizaino užbaigtumo. [Kokybės peržiūra ir pataisų eilė](D-quality-reassessment-2026-12-09.md).
<!-- D_STATUS_END -->

## Problema ir projektinis sprendinys

Šiaurinėje kvartalo dalyje parkavimo ženklinimas buvo fragmentiškas: vakarinėje eilėje skyrikliai nevienodo ilgio, ties šiauriniu taku paliktos trys trumpos atkarpos. Pastato išpjovoje bei šalia mažojo pastato buvo neužpildytų paviršių, nors jų briaunos jau nubrėžtos. Apytikslio įėjimo žymeklis maišėsi su architektūros grafika.

D kandidatas užbaigia šiuos fragmentus pagal esamas dangų ir pastatų briaunas. Istoriniai pastatų kontūrai ir registro pastabos naudojami kaip brėžinio atramos. **24 vietų išdėstymas, papildomi paviršiai ir nauja ženklinimo geometrija yra D etapo projektas**, o ne ankstesnių išmatuotų vietų inventorizacija.

## Dvi nuoseklios parkavimo eilės

| Eilė | Projektinės vietos | Vienos vietos matmenys | Ženklinimas |
| --- | ---: | --- | --- |
| Vakarinė įstrižoji | 17 | 2,50 × 5,10 m | 18 pilnų skyriklių |
| Šiaurinė ties taku | 7 | 2,50 × 5,10 m | 8 pilni skyrikliai |

Abiem eilėms naudojamos esamos `court-bond` trinkelės ir 0,12 m pločio ženklinimas. Eilių galai aiškiai užbaigti; esamas bortas atlieka galinės ribos vaidmenį. Vakarinės dangos kraštas prisitaiko prie nedidelio esamo borto lūžio, todėl prie jo nelieka atsitiktinio asfalto tarpelio.

Šiaurinė eilė parinkta su 0,15 m atitraukimu nuo vakarinio tiesaus borto galo. Rytuose lieka apie 1,136 m iki jo pabaigos. Toks išdėstymas išlaiko visą laisvą pravažiavimo juostą prieš esamą želdyną.

Rengimo geometrijos patikroje vakarinės eilės priekyje telpa **5,25 m**, šiaurinės — **6,00 m** pločio tiesios laisvos juostos. Nepriklausomai patikrinta, kad net atėmus visus faktinius abiejų eilių dangų poligonus lieka vienas vientisas 1 348,3413 m² pagrindinės aikštelės judėjimo plotas. Tai statinė dangų ir laisvos erdvės patikra; automobilių posūkių kinematika priklauso bendro judėjimo etapui.

## Trys tikslūs paviršių užpildai

Atviros `cc59de5d…` ir `d93c0ae7…` linijos apibrėžia briaunas, todėl baltas plotas pastato išpjovoje užbaigiamas kaip kiemo ir pėsčiųjų paviršius. Pastato stogo kontūras išlieka jo esamose koordinatėse.

| Paviršius | Esama medžiaga | Projektinis plotas |
| --- | --- | ---: |
| Išpjovos kiemo danga | `site-finish-pavement-_234c5c64` | 125,455782 m² |
| Pėsčiųjų juosta palei pastatą | `walkway-bond` | 62,825638 m² |
| Šoninio kiemo danga | `site-finish-pavement-_234c5c64` | 85,2625085 m² |
| **Iš viso** | | **273,5439285 m²** |

Pėsčiųjų juostos gylis ties pastato briaunos galais yra apie 2,244–3,125 m. Šoninio užpildo kontūras remiasi esamu `da1baff8…` fragmentu, kiemo briauna ir mažojo pastato vakarine kraštine. Visi trys poligonai telpa šaltinio 100 m apskritime; išorinis fonas išlieka. Užpildai įterpiami prieš abu pastatus, kad jų kontūrai būtų piešiami virš dangų.

Paviršių rengimo patikroje jų sankirtų plotai su abiejų pastatų kontūrais, esamu kiemu, kitais naujais paviršiais ir už apskritimo ribos lygūs 0 m². Šių paviršių faktinė paskirtis vietoje paliekama aiškiai atskirta nuo projektinio sprendinio.

## Architektūra ir redakcinė anotacija

`door-turgus` priskiriamas redakcinei anotacijai ir galutiniame vaizde paslepiamas atributu `display="none"`. Jo vidinė geometrija, transformacija ir originalus vidinis `<title>` išsaugomi; `data-name` patikslintas kaip anotacijos vardas; šaltinio statusas lieka `needs-verification`. Du violetiniai balkonų objektai lieka architektūros dalimi. Žymeklio sutvarkymas nesukuria naujai patvirtintų durų.

## Pakeitimo apimtis ir išsaugojimas

Bendrame request yra **25 operacijos: 17 `replace_object`, 7 `add_object` ir 1 `set_attributes`**. Keičiama 18 esamų objektų: 17 ženklinimo objektų ir vienos anotacijos išoriniai atributai. Pridedami 7 objektai: dvi parkavimo dangos, dvi papildomo ženklinimo grupės ir trys paviršių užpildai. Esamų objektų ID išsaugomi.

Numatytas išsaugojimas apima A/B/C rezultatus, pastatų, gatvės, takų, želdynų ir bortų kontūrus, bendrus medžiagų aprašus bei abi privalomas darbo zonas. Plataus bendro aikštelės objekto `15b4fdd6…` kontūras ir medžiaga nekeičiami.

<!-- D_PRESERVATION_BEGIN -->
**Nepriklausomas bendro kandidato išsaugojimo auditas — PASS.** Išsaugoti 867 kiti esami objektai, 1 881 kita piešimo figūra ir visi 30 bendrų aprašų. Visi SVG baitai už deklaruotų objektų fragmentų, registras, peržiūros šablonas bei A/B zonų sutartys sutampa su baze. Patikrintos 39 saugomos atramos ir 7 jungtys; C trys pakeisti objektai išlieka tikslūs. [Aprėpties auditas](D-north-building-scope-2026-12-09.json).
<!-- D_PRESERVATION_END -->

## Kandidato tapatybė

| Įrašas | Reikšmė |
| --- | --- |
| Bazinis SVG SHA-256 | `61051f659a7d9f1881d284ed330c91dde2967ed9a7fe1cf47bd02ab66c883bf7` |
| Bendro kandidato SHA-256 | `d36db0d8695713007baf3faaaa38fef329c8a13284c33f3a455717b8d2726236` |
| Request failo SHA-256 | `8418ed4814a348d242f0df0910ebdc5bd36ee657591a7a9c6a80d04b2a84fc86` |
| Draft | `draft-20261209T052508Z-9add85c282694da8` |

<!-- D_APPLY_BEGIN -->
**Pritaikyta:** ledger įvykis `event-20261209T052837Z-9bd898f079f24808`. Pagrindinio SVG SHA-256 `d36db0d8695713007baf3faaaa38fef329c8a13284c33f3a455717b8d2726236`; visi jo baitai sutampa su peržiūrėtu bendru kandidatu. Istorinės komponentų ataskaitos išsaugo savo peržiūros metu turėtą būseną; pritaikymą atskirai fiksuoja `root_application_verification`.
<!-- D_APPLY_END -->

<!-- D_VALIDATION_BEGIN -->
**Vietinės patikros praėjo:** 153 Python testai, 15 peržiūros patikrų grupių, source ir abiejų privalomų zonų validavimas bei publikavimo build. Build turi 892 originalo objektus; jo SVG baitai identiški patikrintam šaltiniui. [Validavimo įrašas](D-north-building-validation-2026-12-09.json).
<!-- D_VALIDATION_END -->

<!-- D_PUBLICATION_BEGIN -->
D įgyvendinimo leidinys `39646e338badf339d9869ea2ae6db437b69fc175` paskelbtas; [GitHub Actions #63](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48237363466) baigėsi sėkmingai. Visi 1,171,973 paskelbto SVG baitai sutampa su patikrintu šaltiniu. Gyvame Chrome sutapo leidinio, žemėlapio ir peržiūros tapatybės, 892 objektų skaičius, 17 + 7 parkavimo vietų metaduomenys, trys užpildų faktūros ir paslėptas redakcinis įėjimo žymeklis. Jo faktinė vieta lieka tikslintina.

[Publikavimo įrodymai](D-north-building-publication-2026-12-09.json) apima [bendrą vaizdą](D-north-building-live-overview-2026-12-09.jpg) ir [detalų vaizdą](D-north-building-live-detail-2026-12-09.jpg). Tai originalios paskelbto puslapio JPEG ekrano nuotraukos.

D priėmimas užbaigtas: **5/5, 100 % šio etapo**. Kitas darbas — **5 etapas (E), Liepojos g. 2, 4 ir 6 gyvenamųjų namų aplinka**. Viso kvartalo procentas ir 9/10 priėmimas nenustatyti.
<!-- D_PUBLICATION_END -->

## Šaltiniai ir peržiūros įrodymai

<!-- D_SOURCE_LINKS_BEGIN -->
- [Geometrija ir komponentų šaltiniai](D-north-building-geometry-2026-12-09.json).
- [Aprėptis ir išsaugojimas](D-north-building-scope-2026-12-09.json).
- [Bendro kandidato vaizdo peržiūros](D-north-building-qa-2026-12-09.json).
- [Pritaikyto šaltinio validavimas](D-north-building-validation-2026-12-09.json).
- [Publikavimo būsena](D-north-building-publication-2026-12-09.json).
- [Tikras Chrome vaizdas prieš D etapą](D-north-building-before-2026-12-09.jpg).
<!-- D_SOURCE_LINKS_END -->

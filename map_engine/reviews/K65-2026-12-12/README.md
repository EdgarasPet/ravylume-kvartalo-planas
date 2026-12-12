# K65 · Kretingos g. 51, šiaurinis fasadas

2026-12-12 · [Atverti abi prieigas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=103.8%2C260.4%2C13.65%2C7.34) · [Palyginti su K64](comparison.jpg) · [Pastato aplinka](context.jpg) · [Dešimt plano vaizdų](views.json)

Išsaugotas pastato kontūras `74f21f99-48dd-4845-bbd0-9ed76a4af49f` ir jo stogo apdaila. Dvigubų matavimo linijų grupė `kretingos51-survey-stairs` palikta paslėpta. Jos vietoje matyti betoninė aikštelė, pakopų briaunos, šoninės sienelės ir dvi dengtos prieigos. Kvartalo riba nepasikeitė.

## Ką rodo šaltiniai

[Klaipėdos dangų sluoksnyje](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer/3) vienas betono kontūras 493194 įeina į dvi 493095 pastato nišas. Šalia eina plytelių takas 493348. Pakopų briaunos ir iškyšų kraštai paimti iš [linijų sluoksnio](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer/0), šoninės ribos iš [topografijos](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer/1).

| Prieiga | Matomi požymiai | Modelio prielaidos |
|---|---|---|
| Vakarinė | Keturių pakopų briaunos 411602–605, plotis apie 1,69 m. Lazerio imčių medianos kyla nuo 13,43 iki 13,99 m pastato link. | 1,00 m simbolinė anga ties plačiąja juosta. Greta yra dar trys 0,31 m ilgio briaunos 411606–608. Jų paskirtis nežinoma, atskiro maršruto nėra. |
| Rytinė | Trys briaunos 411599–601, plotis apie 1,06 m. Aukščiai leidžia spėti, kad čia leidžiamasi. Dvi tolimiausios imtys turi tik po vieną atspindį. | 0,85 m simbolinė anga. Vidinės sienelės storis ir pakopų aikštelės riba apytiksliai. |

Keturiuose [3D atlaso](https://maps.klaipeda.lt/arcgis/rest/services/Klaipeda_3D/SceneServer/layers/0) vaizduose ir papildomame šoniniame vaizde matyti stogelis ir laiptų grupės, bet šešėlis slepia staktas. **Abi angos yra hipotezės.** Paskirtis, varstymas, slenksčių aukščiai ir teisė naudotis nepatvirtinti. [Šaltinių įraše](sources.json) išsaugotos užklausos, koordinatės, kamerų padėtys, pjūviai ir apskaičiuoti įverčiai. Aukščių šaltinis – [Lidar_DR_LT](https://www.geoportal.lt/) © Nacionalinė žemės tarnyba prie Aplinkos ministerijos, 2022, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). RAVYLUME perskaičiavo taškus į vietines koordinates ir apskaičiavo medianas.

## Brėžinys ir maršrutai

Durų ženklas projektuojamas į matomą aikštelės dalį ties stogo briauna. Aplink ženklą paliktas tarpas iki saugomo stogo. Ašis lieka nišos galinėje sienoje. Nukreipus ženklą už aikštelės arba po stogu, publikavimo patikra sustoja.

Kai durys turi `data-landing-ref` ir `data-flight-ref`, tikrinamos abi staktos, niša, nurodyta aikštelė, visa laiptų juosta ir tako tęsinys. [Sankirtos](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.intersection.html) matuojamos per vidurį ir prie abiejų praėjimo kraštų. Kiekvienoje dalyje dar tikrinamas visas tarp pjūvių esantis plotas. Taip aptinkama nutrūkusi jungtis net ten, kur po laiptais nubraižytas ištisinis takas. Papildomai tikrinamos šoninės sienelės ir tai, kad maršrutas nekerta svetimų pakopų.

| Patikra | Vakarai | Rytai |
|---|---|---|
| Kelias per savo laiptus | 1,807 m | 1,370 m |
| Iki kiemo tako `court-north-continuous-apron` | 31,03 m | 33,08 m |
| Be laiptų | Nepatvirtintas | Nepatvirtintas |

Abu maršrutai vietiniai. Iš 15 pėsčiųjų pradžių 11 turi jungtį iki perėjos, keturios baigiasi kieme. Plane yra 15 pėsčiųjų angų ir vieni krovimo vartai. Visos 16 angų susietos su savo atramomis. Patikra nerado naujų klaidų. Išliko trys jau peržiūrėti įrašai. Pietinio sodo borto pratęsimas kirstų taką, po stogeliu persidengia apatinių dangų kraštai, pietinėje aikštelėje po taku lieka žemesnė danga. Visų trijų vietų vaizdai sutampa su K64. Nepasikeitė ir ankstesnių 14 angų įrašai bei maršrutai.

Lyginant 169 pagrindinės dalies ir 100 vakarinės dalies vaizdų naujų fono plyšių neaptikta. Vienoje rytinės dalies iškarpoje `r02c11` išliko 72 fono pikseliai, apie 0,029 m². Šią stogo sandūrą reikės patikrinti atskirai.

Variantas `draft-20261212T155958Z-b656addc0c984fb9` · SVG SHA-256 `217d079875508645a6f5a1a1bee79aad7b431a3d35a7150cc673ac34795a276c`.

**Vizualiai 8/10.** Pakopų kraštai atskirti nuo sienelių, abu įėjimai įskaitomi priartinus. Didžiausia nežinomybė lieka po stogeliu. Šiai vietai labiausiai padėtų žemo rakurso nuotrauka iš kiemo.

## Toliau dabartiniame kvartale

[Likusių penkių kontūrų apžiūra ir 22 kameros](remaining.json). Liepojos g. 2 pietuose keturi vaizdai rodo maždaug 0,88–0,90 m pločio staktą prie metalinės aikštelės. Tai pirmasis K66 darbas. Liepojos g. 4 reikia atskirti kylančią ir žemėjančią dalis. Liepojos g. 6, Liepojos g. 14 ir Kretingos g. 49 prieigas riboja dabartinė iškarpa. Už jos esančių durų į kvartalą neperkeliame.

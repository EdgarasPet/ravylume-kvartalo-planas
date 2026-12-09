# D2 — šiaurinio pastato šaltinio klaidos pataisymas

Data: 2026-12-09. Vieta: Liepojos g. 12, šiaurinis D pastatas ir jo aikštelės.

**Būsena: pritaikyta, paskelbta ir patikrinta gyvoje peržiūroje. D etapas priimtas sutarta apimtimi — subjektyvus visos D dalies balas 9/10.**

## Kodėl ankstesnis variantas buvo klaidingas

Edgaras nurodė tikrinti 3D atlasą, nes tariamas takas virš namo neatitinka realios vietos. Patikrintas savivaldybės realaus miesto 3D modelis, registruota `Ortofoto_2024_WM` iškarpa, oficialus adresas ir atrinkti topografiniai objektai. [Šaltinių paketas](D2-source-2026-12-09/README.md) saugo tikrus atlaso kadrus, užklausas, koordinačių registraciją ir duomenų ribas.

Ankstesnis `north-recess-walk-d-20261209` buvo interpretavimo klaida: tai žemesnis denginio stogas vidinėje U formos pastato dalyje. Importuotas `atlasRoof` yra stogo projekcija; neužpildyta vieta jo viduje savaime nėra atviras žemės paviršius. Todėl ankstesnė užduotis sujungti šią juostą su pėsčiųjų taku atšaukiama kaip neteisinga prielaida.

## Pritaikyta šaltinio korekcija

| Elementas | Pakeitimas ir pagrindas |
| --- | --- |
| Buvusi tariama tako juosta | 62,825638 m² figūra perklasifikuota į žemąjį stogą. Išsaugotas jos kontūras, atskirta nuo atviro kiemo. Tiksli stogo medžiaga ir erdvės po juo naudojimas nepatvirtinti. |
| Vidinis kiemas | Vientisa 552,086314 m² plokščių dangos projekcija pagal ortofoto. Ji uždengia tik vietines nepatvirtintas pagalbines linijas; neprojektuojamas naujas maršrutas. Grafinis siūlių modulis nėra išmatuota statybos specifikacija. |
| L formos sienelė | Išsaugota 3D ir ortofoto matoma aukščių riba. Naujo metrinio brūkšnio centro linija sutampa su ankstesnėmis atramomis; aukštis nematuotas. |
| Rytinė žolė | 38,502979 m² pagal istorinį TOPO objektą 40888, atėmus stogų projekcijas. Žolė nepratęsta iki sienos per visą šešėlį. 2006-04-10 istorinis kontūras nėra dabartinė tiksli inventorizacija. |
| Rytinė smulkesnė danga | 24,371736 m² juosta pagal matomą ortofoto medžiagos kraštą, paliktą apytiksliu. Ji nepratęsta per stogą ir nevadinama patvirtintu viešu praėjimu. |
| Architektūrinės iškyšos | Esami kontūrai išsaugoti, ankstesnis „balkono“ pavadinimas nelaikomas tikros paskirties įrodymu. |

Stogo projekcijos, 17 + 7 ankstesnės projektinės parkavimo vietos, jų ženklinimas ir A/B/C sprendiniai išsaugoti. Projektinis parkavimo išdėstymas šiuo darbu nepaverčiamas realybės inventorizacija ar nauju manevrų patvirtinimu. Atskirame antrame žingsnyje dvi violetinės figūros gavo neutralius pilkus užpildus tiksliai esamais kontūrais, nekeičiant jų nepatvirtintos paskirties.

## Audituotas pritaikymas

- Originalas: `d36db0d8695713007baf3faaaa38fef329c8a13284c33f3a455717b8d2726236`.
- Pagrindinės korekcijos rezultatas: `a2cce98e44423bb688c2ab481b6dd9dd8ce6deefdfba2d4b522b8e77a7069cfd`.
- Draft: `draft-20261209T154435Z-70197d8c409e4074`; įvykis: `event-20261209T154827Z-ec8f8924d3ad4019`.
- [Tikslus request](D2-source-correction-request-2026-12-09.json), [check](D2-source-correction-check-2026-12-09.json), [geometrijos auditas](D2-source-correction-geometry-2026-12-09.json) ir [nepriklausomas auditas](D2-source-correction-independent-2026-12-09.json).

Grafinio užbaigimo draft `draft-20261209T155204Z-693afa350ad0441c`, įvykis `event-20261209T155429Z-dc55322591b54c3d`. Galutinis SVG SHA-256: **`80bd559cf462276cc3402921505b383116a1f14867b2a996d24175a5e1787313`**. Pridėti tik du riboti neutralūs objektai; visi 896 prieš šį žingsnį buvę savininkai liko identiški. [Antro žingsnio request](D2-projection-neutral-request-2026-12-09.json), [geometrijos auditas](D2-projection-neutral-geometry-2026-12-09.json), [check](D2-projection-neutral-check-2026-12-09.json) ir [nepriklausomas galutinis QA](D2-source-correction-final-qa-2026-12-09.json).

Engine ir apsaugos taisyklės nekeistos. Visi 424 seni ekraninio pločio brūkšniai, jų transformacijos, efektai ir santykinė piešimo tvarka išsaugoti. Jų nežinoma aprėptis nebuvo ignoruota. Nauji šaltiniu pagrįsti metriniai paviršiai tiksliai apriboti D vieta ir patikrinti esamais zonų saugikliais. Nepriklausomas auditas nerado esminių šios korekcijos taikymo kliūčių.

## Vaizdo ir kokybės priėmimas

Peržiūrėtas tikras [ankstesnis bendras Chrome vaizdas](D2-before-overview-2026-12-09.jpg), [priartintas Chrome vaizdas](D2-before-close-2026-12-09.jpg), pagrindinės korekcijos bendras D eksportas ir kiemo priartinimas. Eksportai generuoti Inkscape 1.4 su originaliais filtrais ir brūkšniais.

Po pagrindinės korekcijos viso D tarpinis subjektyvus vertinimas buvo **apie 8/10**: realybės klaida ištaisyta, dangos ir L sienelė pagrįstos, tačiau dvi violetinės iškyšos dar nesiderino su pastato grafika. Po jų riboto grafinio suvienodinimo operatorius ir nepriklausomas peržiūrėtojas apžiūrėjo [visą D native vaizdą](D2-reviewed-native-full-D-2026-12-09.jpg), apimantį visą 17 vietų vakarinę eilę ir pastatą. [Peržiūros manifestas](D2-native-review-manifest-2026-12-09.json) susieja vaizdą su tikrintu SVG.

Galutinio kandidato **9/10** pagrįstas konkrečiais pagerėjimais: nebeliko tariamo tako ant stogo, kiemo danga vientisa, L sienelė ir ribota žolės juosta atitinka šaltinius, iškyšos nebelaužo paletės, neatsirado naujų tarpų ar nutrauktų gretimų jungčių. Tai taikoma visai sutartai D apimčiai. Galutinė žemiau aprašyta gyvo vaizdo peržiūra šį priėmimą patvirtino.

## Privalomos vietinės patikros

[Patikrų ataskaita](D2-source-correction-validation-2026-12-09.json): **153 Python testai, 15 peržiūros scenarijų grupių, originalo validacija, abiejų privalomų zonų patikra ir Pages build praėjo.** Patikrų metu source nesikeitė. Sugeneruotas versijuotas SVG baitas į baitą sutampa su tikrintu `planas/map.svg`. Šie techniniai rezultatai registruojami atskirai nuo vizualinio balo.

## Galutinis paskelbto vaizdo priėmimas

Įgyvendinimo commit: [`e444b8c3c211d0d20734deb6c108dda6f75daf2e`](https://github.com/EdgarasPet/ravylume-kvartalo-planas/commit/e444b8c3c211d0d20734deb6c108dda6f75daf2e). [GitHub Actions publikavimas](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48343538213) baigėsi sėkmingai. Viešas versijuotas SVG palygintas baitas į baitą su vietoje patikrintu šaltiniu.

Operatorius pats peržiūrėjo tikrą [visą D Chrome vaizdą](D2-after-full-D-2026-12-09.jpg), apimantį visą 17 vietų vakarinę eilę, šiaurinę 7 vietų eilę ir gretimas jungtis. Atskirai patikrintas [kiemo ir žemojo stogo priartinimas](D2-after-courtyard-2026-12-09.jpg). Abiejuose vaizduose DOM `data-map-hash` sutapo su `80bd559c…`; buvusios tako figūros dabartinis tipas DOM yra `roof`.

**Galutinė išvada: D priimtas, 9/10.** Lyginant su 6,5/10 pradiniu variantu ir 8/10 tarpiniu šaltinio pataisymu, pašalinta esminė stogo / tako interpretavimo klaida ir likęs ryškus paletės nenuoseklumas. Visos D dalies grafika vientisa; esminio likusio tarpo, nutrauktos jungties ar nepagrįsto naujo maršruto nenustatyta. Sąžiningos šaltinių ribos išvardytos toliau ir nepaslepiamos bendru balu. [Pilna publikavimo ir priėmimo ataskaita](D2-source-correction-publication-2026-12-09.json).

Kitas kvartalo etapas — E. Šis priėmimas nėra viso kvartalo įvertinimas ar 100 % baigtumo teiginys.

Ortofoto paslaugos žyma „2024“ ir šaltinių atsisiuntimo data nepaverčiamos teiginiu apie tikslią 2026 m. vietos būklę. Neaiškios konstrukcijų paskirtys, medžiagos, aukščiai ir naudojimo teisės lieka nepatvirtinti. Smulkios stogo įrangos modeliavimas priklauso atskiram kvartalo 9 etapui.

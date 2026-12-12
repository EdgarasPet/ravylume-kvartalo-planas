# K64 · Liepojos g. 12 ir įėjimų apskaita

Kvartalo ribos liko tos pačios. Pastato kontūras, žemesnis kiemo stogas, automobilių vietos ir vakarinės dalies stogo briaunos išsaugotos. Trys nauji durų simboliai naudoja bendrą plano staktos profilį. Angos pažymėtos `needs-verification`. Brėžinys nepatvirtina viešos prieigos ar durų varstymo.

[Prieš ir po](comparison.jpg) · [Kiti kampai ir kvartalas](context.jpg) · [Dešimt plano kadrų](views.json) · [Šaltiniai, matavimai ir rakursai](evidence.json) · [Įėjimų suvestinė](inventory.json)

## Ką leido nustatyti vaizdai

| Vieta | Pagrindas | Plano sprendimas |
| --- | --- | --- |
| Šiaurės vakarai | 2024 m. gatvės vaizdo pastaba `door-turgus`, miesto atlaso stogelis, TOPO 1/189347 ir 3/478899 | Atkurta prieiga po stogeliu. Išlaikyta ankstesnė apytikslė ašies vieta. Šešėlis užstoja abi staktas, todėl 1,60 m plotis scheminis. Pats senasis žymeklis liko paslėptas. |
| Pietvakarinė įduba | Du atlaso rakursai, betoninė aikštelė 3/184173 ir briauna 1/259187 | Matomo rėmo projekcija apie 1,58–1,62 m. Įrašyta 1,50 m scheminė anga. Aikštelės kraštas nukirptas pagal abi pastato sienas. |
| Vidinio kiemo vakarinė siena | Du atlaso rakursai iš rytų. Siaura anga iki dangos | Plotis apie 0,90 m. Vietinis 11,61 m kelias veda į kiemo plokščių vidų. Išėjimo į perėją per stogą arba atitvarą nėra. |

Pirmose dviejose vietose nežinomas slenksčio aukštis. Pasirinkus „Be laiptų“ rodomas paaiškinimas. Įprastas kelias tikrina dangos tęstinumą plane. Miesto atlaso šešėliai ir fotogrametrija neleidžia nustatyti pakopų skaičiaus. Neįrašėme papildomų durų ties vakarine įranga, pietine kolonada ar rytine kiemo niša.

Naudoti [miesto 3D atlasas](https://maps.klaipeda.lt/portal/apps/experiencebuilder/experience/?id=c95ca39425d2479aa717ea91c7f63c01&page=Realistinis-miestas), [topografiniai sluoksniai](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer), [D2 palyginimas](../D2-source-2026-12-09/README.md). Įrodymų rinkinyje yra 27 vietinės 3D kameros ir šešios atlaso naršyklės pozicijos. Vaizdai naudoti palyginimui. Žemėlapyje išliko projekto grafika.

## Kaip pakartoti patikrą

1. Paleisti `python -m map_engine.cli entrances` arba pasirinkti „Patikra“ → „Radiniai“ → „Pastatai be pažymėtų durų“. Rodyklės perkelia prie kito kontūro. Žyma rodo pastatą. Tiksli durų vieta nustatoma iš šaltinių.
2. „Įėjimai“ leidžia priartinti tris Liepojos g. 12 vietas. „Maršrutai“ atskirai tikrina kelią iki perėjos ar kiemo tako. Iš 13 pėsčiųjų pradžių 11 pasiekia perėją, 2 turi tik vietinę jungtį. 5 pradžios neturi patvirtinto kelio be laiptų plane.
3. Leidimo patikra `scripts/audit_district.py` sutikrina kiekvienos iš 14 angų tapatybę, pastatą bei profilį, septynių įėjimo elementų ryšius ir rodomą sąrašą su iš naujo perskaityta geometrija. Įtraukiant patvirtintą angą atnaujinamas saugomų angų sąrašas. Atskiras testas pašalina vienas iš kelių to paties pastato durų atmintyje.

Prieš pataisą durys buvo pažymėtos 3 iš 10 kontūrų, dabar 4. Iš likusių šešių keturi turi bendrų sienų, trys siekia brėžinio ribą, dviem galioja abi sąlygos. Faktinis durų skaičius nežinomas. Pirmiausia tikrinti Kretingos g. 51, kontūrą `74f21f99-48dd-4845-bbd0-9ed76a4af49f` (adresų ID 60150, TOPO 3/493095, šiaurinių laiptų linijos 1/531832–531840 ir 0/411599–411608). Jis neturi bendros sienos ir telpa plane.

**Šios vietos vaizdas · 8/10.** Staktos dera su sienomis ir aikštelėmis. Šiaurinio įėjimo plotį verta pamatuoti pagal vaizdą iš po stogelio.

Patikrintas variantas `draft-20261212T151059Z-c4b6a451a3444aab`. Šeši pakeisti objektai. SVG kontrolinė suma `7cf9a3cab4ad50cc409aefd696a903b54a6bce9546cc89b74e536af3eb3d6b19`. Trys ankstesni dangų ir borto pastebėjimai tebėra tose pačiose kitų kiemų vietose.


Automatinė peržiūra palygino 169 pagrindinės dalies ir 100 vakarų kadrų su K63. Naujų fono plyšių neaptikta. Ties rytinio stogo siluetu liko tas pats 72 pikselių plotas kadre `r02c11`. Stogų sandūrą dar reikia tikslinti. Naršyklėje peržiūrėtos šešios filtro vietos, vietinis maršrutas ir dviejų nežinomų slenksčių pranešimai.

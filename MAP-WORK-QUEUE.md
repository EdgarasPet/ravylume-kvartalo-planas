# RAVYLUME: 2D žemėlapio darbų eilė

Gyvas puslapis: [esamas planas](https://edgaraspet.github.io/ravylume-kvartalo-planas/?vaizdas=mano&darbas=1). Tai šis 2D planas, ne Godot projektas. Pradinis vizualus etalonas V72, `5615226f0f98ac9f62370cd792802546f498bc0f`. Žr. [dizaino taisykles ir šaltinius](PARKING-DNA.md), įskaitant fasado pastabą `df5ce40e5d36a862b2dd6b90d0cb66686659c041`.

| ID | Būsena | Vieta ir užduotis |
| --- | --- | --- |
| K1 | PATIKRINTA | Kretingos g. kiemo jungtys. Tame pačiame vaizde sutikrinti įvažos kraštą, pietinio įstrižo tako žiotis ir rytinio šaligatvio sujungimus. Patvirtintą dangos tarpą ar dvigubą bortą taisyti minimaliai. Jei šios jungtys tvarkingos, užrašyti įrodymą ir pereiti prie K2. |
| K2 | PATIKRINTA | Konteinerių pusė ir techninio pastato prieiga. Patikrinti, kaip gretinasi plokštė, bortas, veja ir kieta danga. Išlaikyti tikrus konteinerių centrus bei techninių durų žymą. |
| K3 | PATIKRINTA | Kretingos g. 51 rytinis šaligatvis, fasado trinkelės ir vejos kraštai. Ieškoti trūkstamų jungčių, nekeisti pastato ar želdyno formos vien dėl simetrijos. |
| K4 | DALINAI BLOKUOTA | Kretingos g. 49/51 laiptinės ir galimas praėjimas. Ieškoti patikimai susiejamo fasado ar pirmo aukšto plano; be šaltinio nebraižyti. Neužlaikyti kitų zonų. |
| K5 | PATIKRINTA | „Maximos“ gretima pėsčiųjų prieiga. Palyginti pakartotinai naudojamas dangas ir patikrinti, ar pataisytas bendras DNR gerai veikia ant kitos formos, nekeičiant patikrintų vietų. |
| K6 | DALINAI PATIKRINTA | Liepojos g. kiemo atliekų aikštelė susieta su savivaldybės įrašu. Kelio ženklo 552 stovas ir šaltinių datos dar derinami. |

Kokybės vartai: išlaikytos pagrįstos ribos, dangos be nepaaiškinamų plyšių/persidengimų, takai ir įvažos jungiasi logiškai, visos pataisos slepiasi kartu su „Mano linijomis“, veikia atlaso palyginimas. Geometrijos testai ir vaizdo patikra yra atskiri. Jei vaizdas ar šaltinis nepasiekiamas, to punkto nevadinti užbaigtu ir neskirti 9/10 vien iš testų.

Po kiekvieno reikšmingo etapo šioje byloje įrašyti, kas tikrai patikrinta, šaltinį, pakeitimą arba blokavimą, bandymų/publikavimo rezultatą ir sekantį ID. Pakeitimus daryti saugiai nuo naujausio `main`, neperrašyti naudotojo pakeitimų; tam pačiam prisijungimui vengti lygiagrečių publikavimų. Ši eilė nėra leidimas plėsti sklypus ar spėti tunelio geometriją.

## Paskutinis patvirtintas taškas

Bandomasis automatinis ciklas baigtas. V73 ir V74 pataisos išleistos tame pačiame puslapyje; K3 ir K5 patikrintos, geometrijos keisti nereikėjo. Kitas ID, atsiradus datuotai fasado nuotraukai arba pirmo aukšto planui: K4. Kretingos g. 49/51 durų ir galimo praėjimo vietos dar nepatvirtintos. Tai nėra viso žemėlapio 9/10 įvertinimas.


### K1: kiemo jungtys, V73

Sulyginus V72 braižinį su vietinio atlaso trasuotu taku, pietinio tako šviesios juostos kraštai baigėsi ≈6–8 cm iki tikrųjų žiočių kampų, palikdami siaurą tamsią siūlę ir netolygų perėjimą. V73 ima tuos pačius du taškus kaip pats takas ir pratęsia jo kryptį 34 cm į jau esamą aikštelės dangą. Naujo tako ar borto nėra. Abu rytinio šaligatvio sujungimai jau turi bendrus aikštelės ir tako galus, todėl jų nekeičiam. Įvaža palikta dėl sėkmingos 301 padėties 2D pravažiavimo patikros.

V73 patikra prieš publikavimą: palyginti V72/V73 tame pačiame naršyklės kadre; sutampa abi pietinio tako kraštinės ir bendra trinkelių faktūra. Paslepiamas per „Mano linijas“, veikia atlaso palyginimas. Geometrijos testai praėjo. Kitas paleidimas pradeda nuo K2 (prieš kitą pakeitimą gali patikrinti, kad Pages rodo šio pakeitimo versiją).


### K2: konteinerių zona ir techninio pastato prieiga, V74

Palygintas vietinis atlasas ir tas pats 2D kadras. Palei vakarinę konteinerių salos pusę sluoksniai dubliavo bortą: jau yra atsektas gatvės bortas, o senas apdailos šablonas vidinėje pusėje dėjo antrą ilgą liniją. Išimta tik dubliuojanti apdailos juosta, išlaikant trumpą pietinį užbaigimą. Jei atsektas bortas nebeatpažįstamas, šablonas senos juostos neliečia.

Šeši konteineriai, jų plokštė ir veja liko identiški. Techninio pastato prieigoje ankstesnė atskirta kieta danga sutampa su matomu paviršiumi; durų žyma liko ant sienos, tikslaus angos pločio nuotrauka nepatvirtina. V73 ir V74 palyginti tame pačiame naršyklės kadre; patikrinta, kad 0 % „Mano linijų“ paslepia pakeitimą. Geometrijos testai praėjo. Toliau K3.


### K3: Kretingos g. 51 rytinis šaligatvis

V74 naršyklės kadrą palyginau su vietiniu atlasu ir jo kontūrų uždanga. Rytinis šaligatvis seka vejos kraštą, šiaurėje užsisuka link bendro tako ir nenutrūksta tikrintoje vidaus atkarpoje. Toliau į pietus vaizdas pasibaigia ties esamu žemėlapio apkirpimu, o ne ties patvirtinta realaus tako pabaiga. Fasado trinkelės ir bendras takas naudoja tą pačią rašto geometriją, jų persidengimas (~23,8 m²) nesudaro dvigubos spalvos ar plyšio. Plona fasado juosta prie vejos nėra pagrindinio tako pakaitalas. Vaizde pakeitimų nedaryta; pridėta tęstinės rytinės atkarpos ir neužlipimo ant pastato regresinė patikra.

### K4: laiptinės ir galimas praėjimas

Papildomai ieškota Kretingos g. 49/51 pirmo aukšto planų ir dokumentų pagal [APVA dokumente nurodytą techninės priežiūros dalyvį](https://modernizuok.apva.lt/doclib/qzs3tseygguz7y94agvtexpksu95bktd#page=5). [Savivaldybės Kretingos g. 49 nuotraukoje](https://www.klaipeda.lt/data/public/uploads/2021/12/modernizavimasataskaita2021.pdf#page=6) matyti durys po žemu stogeliu, bet peržiūrėti šaltiniai nesuteikia patikimos koordinačių atramos ar abiejų galimo praėjimo galų. Nenaudoti šešėlio kaip angos įrodymo. K4 lieka dalinai blokuota, o nepriklausomas K5 gali vykti.


### K5: „Maximos“ vakarinė pėsčiųjų prieiga

Tame pačiame puslapyje atvaizduotas publikuoto V74 plano kadras ties Liepojos g. 10 (centras x=27, z=220, plotis 72 m); sulygintas su registruotu vietiniu atlasu. Palei vakarinį fasadą tikrinta ~34,5 m atkarpa, atskirai ties pietiniu stogeliu patikrintas ištisinis priėjimas iš aikštelės pusės. Brėžinyje kontrolinės atkarpos lieka ant trinkelių, nepatenka į veją, pastatą ar stovėjimo vietas, o apdaila naudoja bendrą trinkelių raštą. Atlaso šešėlis nepatvirtina slenksčių, kampų milimetrų ar nuolydžio. [2024 m. „Maximos“ pranešimas](https://www.maxima.lt/naujienos/klaipedoje-liepojos-gatveje-duris-atvere-naujoji-maxima-parduotuve) patvirtina atnaujintą šaligatvį ir dviračių taką palei Liepojos g., bet ne tikslų įėjimo matmenį. Šiaurinis įėjimas paliktas pažymėtas kaip apytikslis. Naujo tako nepridėta, dangos ir ribos nekeistos; prijungta 2D pėsčiųjų prieigos regresinė patikra. Tai ne nuolydžio ar fizinio prieinamumo auditas.

### K4 papildymas: Kretingos g. 51 šiauriniai laiptai (V75)

Savivaldybės [laiptų ribų sluoksnyje](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer/1) rasti 531832–531840 (2654), [pakopų sluoksnyje](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer/0) 411599–411608 (2683). Sulyginta su aeronuotrauka ir [adresu susieta namo geometrija](https://maps.klaipeda.lt/arcgis/rest/services/Kvartalines_renovacijos_galimybiu_stud_NAUJAS_MIL1/MapServer/2). V75 rodo patvirtintas pakopų ir aikštelių linijas kaip atskirą apdailos detalę po „Mano linijomis“, neperrašo naršyklėje išsaugoto piešinio. Nauja durų anga, danga, aukštis ar nuolydis nenumanomi.

Kretingos g. 49 rytinė prieiga (531851, 411610) yra už esamo 100 m plano ribos; jos neperkeliame į vidų. Vienintelė 2652 praėjimo briauna 411546 yra toliau ties 45–47 numeriais, apie 28 m nuo Nr. 49 ir 55 m nuo Nr. 51 savivaldybės namų kontūrų. Ji neįrodo tunelio prie tiriamų namų. Laiškas nesiųstas. K4 lieka dalinai patikrinta: šiauriniai Nr. 51 laiptai pridėti, o tikslios durų angos ir praėjimas dar nepatvirtinti.

Patikra: naršyklėje atvaizduotos 19 linijų naujame ir seną piešinį turinčiame profilyje bei 430 px vaizde. Senas tako pakeitimas ir ištrynimas išliko, 0 % „Mano linijų“ detalę paslepia.

### K6: Liepojos g. konteineriai ir gyvenamosios zonos ženklas

- [Savivaldybės konteinerių sluoksnio](https://maps.klaipeda.lt/arcgis/rest/services/Miesto_svara_ir_namu_administratoriai/MapServer/5) įrašas **45580**, tipas **12**, žymi požeminę arba pusiau požeminę aikštelę, priskirtą Liepojos g. 2, 4, 6, 8 ir Kretingos g. 51. Pastaboje išvardyti 2 mišrių, 3 pakuočių ir 1 maisto atliekų konteineriai. LKS-94 taškas (319586.1593, 6181140.1758) patenka 1,66 m į esamos `court61-service-strip` ribos vidų ir yra apie 40 m nuo atskiro „Maximos“ konteinerio. Tai patvirtina aikštelės tapatybę ir šešių konteinerių skaičių, bet ne tikslius jų dangčių centrus, frakcijų seką ar įrengimo datą. Gretimas taškas 82934 taip pat telpa toje riboje, tačiau nepatvirtina septinto tos aikštelės modulio. [2026-09-30 miesto atsakymas](https://www.klaipeda.lt/lt/e.miestas/praneskite-apie-problema-mieste/8999/view9647) atskirai patvirtina įrengtą Liepojos g. 4 aikštelę. V75 geometrijos nekeičiam.
- [2026-09-29 miesto atsakymas](https://www.klaipeda.lt/lt/e.miestas/praneskite-apie-problema-mieste/8999/view9650) patvirtina, kad ženklas **552** galiojo Liepojos g. 2, 4, 6, 8 ir 10 zonoje, bet nenurodo stovo ar įrengimo datos. [Aktyviame inventoriuje](https://maps.klaipeda.lt/arcgis/rest/services/Kelio_zenklai/MapServer/0) 552/553 nerasti nei tikslaus kvartalo aprėptyje, nei platesnėje LKS-94 aprėptyje (319400, 6181050 – 319740, 6181300). Rasti trys 2016 m. 303 įrašai (68244, 68247, 68248); [demontuotų ženklų sluoksnyje](https://maps.klaipeda.lt/arcgis/rest/services/Kelio_zenklai_demontuoti/MapServer/0) siauresnėje aprėptyje įrašų nėra. Joks iš šių trijų įrašų neįrodo 552 stovo ar pakeitimo. Užtvaras pranešime pasiūlytas, nepatvirtintas kaip įrengtas. Į V75 ženklą ar užtvarą dėti tik radus datuotą vietos įrodymą; rugsėjo atsakymas savaime nepatvirtina balandžio būklės.

### K4 ir K6 papildymas: rastas kvartalo techninis brėžinys

- [CVP IS pirkimo Nr. 257644 dokumentuose](https://viesiejipirkimai.lt/epps/cft/listContractDocuments.do?resourceId=257644) rastas UAB „Vakarų siluetas“ [VS.17.2.9-TDP-SP brėžinių rinkinys](https://viesiejipirkimai.lt/epps/cft/downloadContractDocument.do?documentId=685622&resourceId=257644). Schemos Nr. 29 sklypo išdėstymas yra PDF 13 psl. (B2, 2/3), dangų planas – 19 psl. (B5, 1/2), 2018-01-03, M 1:500. Legenda skiria esamus įėjimus nuo projektuojamų dangų ir ženklų. Liepojos g. 2 brėžinyje pažymėti vienas vakarinės ir du rytinės pusės įėjimo taškai; Kretingos g. 51 – trys žymos šiaurėje. Tai patikimesnė istorinė įėjimų pusės atrama nei ortofoto šešėlis, bet ne durų pločio, dabartinės angos, paskirties ar prieinamumo patvirtinimas. Liepojos g. 2 rytiniai taškai patenka į tą pačią fasado atkarpą kaip savivaldybės topografinis įrašas 531809; skirtingi stogo ir sienos kontūrai bei 2018 m. siūlyti atskiri odontologijos prieigos darbai neleidžia jų sutapatinti su konkrečiomis dabartinėmis durimis. Rengiant pataisą pirma sulyginti angas, fasado ir dangos briaunas su datuotu fasado kadru; nepaversti šešėlio nauju taku.
- B5 plane 552/553 suplanuoti priešingose vakarinės įvažos iš Liepojos g. pusėse; 552 prie esamos 303 žymos pietinėje pusėje, 553 šiaurinėje. Šaltinis duoda projektines vietas, ne faktinį stovų inventorizavimo tašką. B5 ir V75 atlaso palyginimas rodo tos pačios įvažos sandarą, bet plokštelių numeriai nuotraukoje neįskaitomi. Rugsėjo atsakymas patvirtina tik 552 galiojimą. 2026-10-21 [savivaldybės atsakymas](https://www.klaipeda.lt/lt/e.miestas/praneskite-apie-problema-mieste/8999/view9646) patvirtina atskirą sprendimą dėl sunkvežimių masės ribojimo prie abiejų „Maximos“ įvažų, ne ženklų įrengimą, masės ribą ar stovo vietą. Nei 553, nei naujo masės ženklo kol kas nebraižyti kaip esamo.
- 2018 m. brėžinyje dar matomas ankstesnės parduotuvės kontūras. [Pirkimo paaiškinimų](https://viesiejipirkimai.lt/epps/cft/downloadContractDocument.do?documentId=685558&resourceId=257644) 14 atsakymas nurodo iš II dalies specifikacijos pašalinti punktą dėl jau įrengtų vietų ir šaligatvių ties Liepojos g. 10 įvertinimo. Neperkelti senos parduotuvės ar visos projektinės dangos ant dabartinio plano. 159 vietos – visos rekonstruojamos atkarpos, ne vienos aikštelės skaičius. V75 vaizdas nekeistas.

### K6 papildymas: 2025 m. darbų ir esamų takų sutikrinimas

[2025 m. savivaldybės veiklos ataskaitos](https://www.klaipeda.lt/data/public/uploads/2026/05/3.kmsveiklosataskaita.pdf#page=60) 60 psl. jau įvardija **159 įrengtas ir (ar) atnaujintas vietas** Kretingos g. 27–Liepojos g. 2 atkarpoje; 59 psl. tą atkarpą mini prie įrengto kiemų apšvietimo. Tai atliktų darbų, o ne vien projekto duomenys. [GIS parkavimo įrašas 28](https://maps.klaipeda.lt/arcgis/rest/services/Automobiliu_aik%C5%A1teliu_irengimas/MapServer/0/28) taip pat nurodo 2025 m., bet lauke `Naujos_vietos` rodo 353, šio skirtumo nepaaiškina ir neturi viešai pateiktų priedų. 353 nenaudoti; 159 taikoma visai atkarpai, ne V75 aikštelei.

[„Takai, įvažiavimai“](https://maps.klaipeda.lt/arcgis/rest/services/Ivaz_takai_line/MapServer/0) ašys 33050, 33051 ir 33061 sutikrintos su atlasu. Jos rodo bendrą kiemo tinklą į rytus nuo Liepojos g. 2, bet sustojimų ar jungčių ties jo rytinėmis durimis nerodo (33050 yra apie 4 m nuo B5 istorinių žymų). Ašis 33050 toliau apie 9,3 m kerta Liepojos g. 4 registro kontūrą: tai kandidatas tikrinti praėjimą po pastatu, **ne** įrodymas, kad praėjimas atviras ar kad yra tunelis. [TOPO sluoksniai](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer) šiame ruože papildomų praėjimo ribų 2652 ar tunelio kontūrų 2430/2502 nepateikė. Vakarinė ašis 12388 sutampa su išilginiu taku, nepatvirtina įstrižos jungties prie durų. Be datuoto antžeminio kadro ar išpildomojo plano naujo tako ir angos nepridėta; V75 vaizdas nekeistas.

### K6: Liepojos g. 2 rytinės laiptų aikštelės briauna (V76)

[TOPO objekto 531809](https://maps.klaipeda.lt/arcgis/rest/services/TOPO_sedr/MapServer/1/531809) kodas 2654 žymi išorinę laiptų arba laiptų aikštelės ribą. Žyma atitinka tą pačią rytinio fasado atkarpą, kurią rodo 2018 m. B5 brėžinys. V76 rodo tik išmatuotą maždaug 7,62 m ilgio matomą briaunos liniją ant esamos dangos; pirmieji ~0,23 m nuo stogo pusės nerodomi, kad brūkšnys neužliptų ant registro stogo. Nei pakopos, nei uždara aikštelė, rampa, praėjimas ar durys nepridėti. Šaltinio originalūs LKS-94 taškai saugomi kodo konstantoje. 2021 m. renovacijos ataskaitos 4 psl. nuotraukose neįmanoma patikimai sutikrinti dabartinių angų ar tikslaus nuolydžio. Vakarų jungtis ir Nr. 4 galimas praėjimas lieka atskiros patikros.

Naršyklėje lygintas tas pats V75/V76 kadras, patikrinti mobilus vaizdas, ankstesnio piešinio ištrynimo išsaugojimas, ankstesnės Nr. 51 pakopos ir „Mano linijų“ stiprumas 0–100 %. V76 žyma yra šaltinio apdaila, o ne redaguojamas eksportuojamo piešinio elementas.

# RAVYLUME miesto taisyklės

2026-12-11 · Tyrimas ir diegimo seka · [K32 matavimai ir peržiūros vietos](reviews/K32-2026-12-11/README.md)

## Kodėl ta pati klaida pasikartojo

Šaltinio tikrintuvas ieško fizinės linijos pagal vaidmenį, stilių ir plotį. Naršyklė iki K32 pirmiausia tikrino grupės dydį. Tas pats bortas, įdėtas į vejos grupę, likdavo už ribų. Dar viena forma yra siauras užpildytas plotas. Jo kontūras turi dvi puses ir vidurinės linijos tiesiogiai neduoda. Vien iš spalvos jos išvesti nesaugu. O pastato sieną galima klaidingai palaikyti bortu.

K32 lygina realiai apdorotus naršyklės objektus su šaltinio tikrintuvu. Tikrinami konkretūs anksčiau pataisyti ID, tad prarasto posūkio nepaslepia naujas posūkis kitame rajone. Tikrinamos ir mišrios grupės. Užpildų atranka pagal spalvą preliminari. Nežinomos spalvos ar abiejų tikrintuvų vienodai praleistas objektas gali likti nepastebėtas. Kitas žingsnis yra aiškus fizinis vaidmuo pačiuose duomenyse.

## Kaip iš realybės gauti nuoseklų miestą

1. **Atramos.** Kiekvienas išmatuotas objektas turi stabilų ID, šaltinį, datą, tikslumą ir apsaugotas jungtis. Išlikęs įvažiavimas, durys ir perėja svarbesni už vizualinę simetriją. Atskiriamos patvirtintos, apytikslės ir meniniais tikslais pakoreguotos dalys. Planas dabar laikomas SVG. Nėra pagrindo dubliuoti jo kitoje redaguojamoje duomenų bazėje.
2. **Bendra riba.** [PostGIS Topology](https://postgis.net/docs/Topology.html) aprašo mazgus, briaunas ir plotus. Perimame principą. Viena kryptinė briauna turi pradžią, pabaigą, kairės ir dešinės pusės medžiagas bei perėjimo tipą. Takas ir veja skaito tą pačią kreivę priešingomis kryptimis. Jei bortas užima fizinį plotį, abi jo pusės išvedamos iš tos pačios ašies. Projektuojant susikirtimus atskiriami aukščiai. Vien projekcijos sankirta nereiškia, kad du keliai sujungti.
3. **Generavimas.** [CityEngine CGA](https://doc.arcgis.com/en/cityengine/latest/get-started/get-started-rule-based-modeling.htm) pradeda nuo objekto ir jam tinkamos taisyklės. Mūsų seka būtų gatvės ašis ir profilis → pravažiavimas bei salelės → takai ir įėjimai → vejos → bortai → dangos ir ženklinimas → detalės. Taisyklė gali atsisakyti taikymo ir įvardyti priežastį. Negalima spėti naujų durų, uždaryti tarpo ar sumažinti manevravimo vietos vien dėl lygios linijos.
4. **Matavimas.** [Shapely 2.1.2](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.coverage_invalid_edges.html) leidžia rasti neteisingas gretimų plotų ribas. Vietiniame bandyme dvi stačiakampės dangos bendra 4 m kraštine nesukėlė radinių. Esant 5 cm paieškos ribai 2 cm plyšys pažymėjo abi 4 m kraštines, 50 cm tarpas nebuvo pažymėtas, 1 cm persidengimas buvo aptiktas. 5 cm yra bandymo parametras. Prieš taikant plane reikia atrinkti vieno aukščio, tarpusavyje nesiklojančius paviršius. Šešėlis virš vejos, stogelis virš tako ir ženklas ant asfalto nėra dangų konfliktai.
5. **Detalumas.** [Bendrų ribų supaprastinimas](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.coverage_simplify.html) tinka atitolintam jau suderintų poligonų vaizdui. Jis nepaverčia kampo sklandžiu lanku. Pirmiau reikia teisingos geometrijos. Glodinant tikrinama abiejų galų kryptis, kreivumo kitimas, poslinkis, trumpiausias praėjimas ir savikirtos. Dabartinė 5,5 cm mėginių riba taikoma tik konkrečiam bortų vaizdavimui.
6. **Pakeitimų sklaida.** [ArcGIS topologijos patikra](https://pro.arcgis.com/en/pro-app/latest/help/data/topologies/validating-a-topology.htm) seka pakeistas sritis. [Mapbox pakeitimų rinkiniai](https://docs.mapbox.com/mapbox-tiling-service/guides/incremental-updates/) rodo, kaip atnaujinti didelį rinkinį pagal pakeistus objektus. Vietinis redagavimas apima ankstesnį ir naują plotą, priklausinius bei kaimynus pagal taisyklės veikimo atstumą. Taisyklės versijos pakeitimas apima visus jos naudotojus, taip pat anksčiau netikusius objektus, jei išplėsta atranka. Galutinis rezultatas turi sutapti su pilnu perskaičiavimu. Kol turime vieną kvartalą, saugiau prieš leidimą tikrinti visą planą.
7. **Našumas.** [Mapbox našumo gairės](https://docs.mapbox.com/help/troubleshooting/mapbox-gl-js-performance/) skiria atvaizdavimą ir duomenų bei stilių atnaujinimą. Atskirai matuoti pradinį atidarymą, vilkimo kadrų 95-ąjį procentilį, mastelio keitimą ir taisyklės perskaičiavimą tose pačiose kamerose. K32 auditas vykdomas prieš leidimą, ne kiekvieno vilkimo metu. Pirmiau matuoti ir iškelti brangius perskaičiavimus į paruošimo etapą. Tik išaugus apkrovai lyginti SVG su vektorinėmis plytelėmis. Jų pakraščiuose išsaugoti tuos pačius mazgus ir brūkšnių fazę.
8. **Regresijos.** [JOSM taisyklių patikra](https://josm.openstreetmap.de/wiki/Help/Validator/MapCSSTagChecker) naudoja teigiamus ir neigiamus atvejus. [Playwright](https://playwright.dev/docs/test-snapshots) rekomenduoja lyginti vaizdus vienodoje aplinkoje. Geometrijos testai tikrina metrus, naršyklės patikra tikrina pritaikytą taisyklę, fiksuotos kameros parodo siūles ir sluoksnių tvarką. [Chrome Headless](https://developer.chrome.com/docs/chromium/headless) leidžia nuskaityti vykdyto puslapio DOM. K32 tam nereikia papildomos naršyklės bibliotekos. Etaloninių nuotraukų automatiškai neperrašome.

## Kas vyksta po naujos nuotraukos

- Užrašyti vaizdo vietą, objekto ID ir pradinį rezultatą. Atskirti šaltinio netikslumą nuo taisyklės, sluoksnio, mastelio ar stiliaus klaidos.
- Surasti visus tos pačios paskirties objektus ir skirtingus jų vaizdavimo būdus. Prieš rašant naują taisyklę patikrinti esamą kodą, naujausius techninius šaltinius ir licencijas. Čia pasitelkti projektavimo principai ir jau naudojami įrankiai. Trečiųjų šalių kodo ar žemėlapio duomenų neperkelta.
- Pridėti bent vieną nesėkmės, saugomo atvejo ir pakartotinio taikymo testą. Jei saugumas nežinomas, siųsti į peržiūrą. Įvertinti didžiausią nuokrypį ir gretimus objektus.
- Parengti kandidatą, lyginti prieš ir po, patikrinti visą kvartalą ir skelbti pagal WORKFLOW. Vienodo bendro objektų skaičiaus neužtenka. Kiekvienas prarastas saugomas ID turi paaiškinimą. Nauja išimtis turi priežastį, konkrečius ID ir peržiūros sąlygą.
- K32 prieš leidimą stabdo dingusius saugomus pritaikymus, skirtingas porų trajektorijas, per didelį nurodytą nuokrypį ir naujas neklasifikuotas atrankos skirtumų grupes. 52 atrinkti krypties pokyčiai lieka žmogaus sprendimui. Automatinė atranka neįrodo atitikties vietovei.

## Plėtros bandymai prioriteto tvarka

| Eilė | Bandymas | Sėkmės sąlyga |
| --- | --- | --- |
| 1 | 11 užpildų grupių, pradėti nuo annex-outer-edge0 ir annex-lawn-edge0 | Atskirti bortą, apvadą, lygų perėjimą ir dekorą. Abiejose tako pusėse nelieka tarpų, saugomas įvažiavimas |
| 2 | Du gretimi kvartalai su viena bendra gatve | Pakeitus vieną ribą, abi dangos ir ženklinimas perskaičiuojami vieną kartą. Antras paleidimas nieko nekeičia |
| 3 | Stovėjimo vietos, įėjimai ir perėjos | Telpa visas automobilio kontūras, tikrinama manevravimo trajektorija ir ištisinis pėsčiųjų kelias iki durų |
| 4 | Pastatai ir stogeliai | Tas pats pastato kontūras valdo stogą, atitraukimus ir prieigas. Nežinomos vietos pažymėtos |
| 5 | Didesnė teritorija | Vietinio ir pilno perskaičiavimo rezultatai sutampa. To paties įrenginio matavimai rodo, ar verta keisti atvaizdavimo technologiją |

Ši seka yra plėtros planas. K32 įdiegė naršyklės patikrą ir mišrių grupių apdorojimą. Bendrų ribų modelis, priklausomybių perskaičiavimas ir viso miesto generavimas dar neįdiegti.

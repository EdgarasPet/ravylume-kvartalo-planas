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

K32 įdiegė naršyklės patikrą ir mišrių grupių apdorojimą. K55 prideda bendrų tiesių kraštinių grafą, L – parametrinę gatvės atkarpą. Viso miesto generavimas tebėra plėtros darbas.

## Bendros ribos ir kartotinis naudojimas

Kiekvieno bendrų ribų juodraščio grafą sudarome iš dabartinio SVG. Sutampančios tiesių atkarpų viršūnės jungiamos tik tada, kai sutampa ir visa atkarpa. Taškų artumas nesuteikia teisės pastumti gretimo tako. Kreivių, sudėtinių kontūrų ir transformacijų netiesiname. Neatpažintus elementus rodo `skipped`. Dėl papildomų sluoksnių ir laisvai stovinčių ženklų kandidatą visada vertiname ir naršyklėje.

`topology --remnant-request` parengia pasiūlymą dėl senų šaligatvių likučių. Atrenkami tik pavieniai bent 0,60 m ilgio trikampiai iki 20 mm pločio, visiškai patekę ant važiuojamo paviršiaus. Saugomi objektai, jungtys su bortais ir gretimais takais paliekami. Tai šio brėžinio atrankos parametrai. Prieš pritaikymą reikia patikrinti radinį. Tuščias sąrašas reiškia, kad atitinkančių trikampių nerasta.

```sh
python -m map_engine.cli --output-json .map-work/edges.json topology
python -m map_engine.cli draft .map-work/move.json
```

Pavyzdinė `move.json` užklausa atmintyje tikrinamai vietai

```json
{
  "title": "Bendros ribos bandymas",
  "reason": "Patikrinti, kad kartu pasislinktų veja, takas ir abu borto sluoksniai",
  "shared_moves": [{
    "object_id": "76e19cff-90e4-46bd-85da-134c83015e1a",
    "from": [-20.697, 225.24],
    "to": [-20.712, 225.24]
  }]
}
```

Užklausoje rinktis `shared_moves` arba įprastas `operations`. Vienos viršūnės pakeitimas įtraukiamas į visas susietas figūras. Jei pasikeistų stovėjimo eilės proporcijos, grafas pareikalauja visos eilės perskaičiavimo. Perkeliant visą eilę, kartu perkeliami toje pačioje grupėje esantys atpažinti dažai. Kaimynus prieš ir po pakeitimo atrenkame pagal abu kontūrus ir papildomą 0,2 m juostą. Po vietinės patikros lieka privaloma visa `diff`, `check`, peržiūros, leidimo ir `apply` seka.

[PostGIS topologijos modelis](https://postgis.net/docs/Topology.html) padėjo pasirinkti bendras kraštines. Vietinei paieškai naudojamas [Shapely STRtree](https://shapely.readthedocs.io/en/2.1.2/strtree.html). [Gretimų plotų tikrinimą](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.coverage_invalid_edges.html) taikome vieno aukščio bandomosioms atkarpoms. Esamo kvartalo pastatai, šešėliai ir takai po stogais skirtingo aukščio, todėl jų bendro persidengimo pagal vieną kriterijų netaisome.

[Gatvės modulio parametrai ir pavyzdžiai](reviews/K49-L-2026-12-12/PILOT.md). Norint pakeisti visą skerspjūvį, atkarpą reikia sugeneruoti iš naujo su pakeistais pločiais.

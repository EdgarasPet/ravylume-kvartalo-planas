# RAVYLUME Map Engine 1.0

Ši sistema skirta asistentui tiksliai redaguoti dabartinį 2D kvartalo brėžinį. Edgaras naudojasi tik peržiūra ir pokalbiu. Reikia Python 3.12 arba naujesnio; erdvinėms patikroms naudojama requirements.txt nurodyta Shapely versija. Publikavimo ir peržiūros testams naudojamas Node.js.

## Prieš plečiant taisykles

Vadovaukis [miesto taisyklių tyrimu](CITY-RULES.md). Kiekvienam naujam taisyklės tipui pirmiausia patikrink esamą kodą ir naujausius pirminius šaltinius internete. Užrašyk, ką pritaikei ir ko negalima spręsti automatiškai. Pasikeitus tik duomenims pakanka pakartoti patikras. Po `python scripts/build_pages.py` vykdyk `python scripts/audit_rendered_edges.py` su Chrome arba Chromium. Naujas neklasifikuotas atvejis turi būti ištirtas prieš keičiant lūkesčių failą. Niekada jo negeneruok iš naujo vien tam, kad testai praeitų.

## Kas yra originalas

| Duomenys | Paskirtis |
| --- | --- |
| `planas/map.svg` | Vienintelis geometrijos ir esamo piešinio originalas, koordinatės metrais |
| `map_engine/registry.json` | Semantika, paieškos sinonimai, darbo zonos, medžiagų vaidmenys ir istorinių šaltinių pastabos; be geometrijos kopijos |
| `map_engine/DESIGN-DNA.md` | Galiojančios dizaino taisyklės ir tikslūs kūrimo specifikacijų formatai |
| `map_engine/work.json` | Aktyvi užduotis, kitas žingsnis, checkpoint ir sistemos priėmimo kriterijai |
| `map_engine/ledger.jsonl` | Atsiranda pritaikius pirmą patvirtintą pataisą; išsaugo audituotus pakeistus fragmentus ir atšaukimo duomenis |
| `.map-work/` | Atkuriami indeksai, juodraščiai ir peržiūros; į Git nekeliama |

Pagrindinis adresas: https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/

## 1. Rasti ir suprasti vietą

```bash
python -m map_engine.cli status
python -m map_engine.cli find "mažasis kiemas" --limit 5
python -m map_engine.cli zones
python -m map_engine.cli zones KL-Z001 --check
python -m map_engine.cli zones KL-Z001 --geometry
python -m map_engine.cli context --zone small-courtyard --limit 15
python -m map_engine.cli inspect f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0
python -m map_engine.cli inspect f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0 --geometry
python -m map_engine.cli materials walkway-pavers
```

Paieška supranta lietuviškus vardus su diakritikais ir be jų, ID, sinonimus ir zonas. Pagal nutylėjimą grąžinami riboti rezultatai. `context` atskiria atrinktus objektus nuo artimų bbox kandidatų; kaimynystė savaime nereiškia bendros briaunos ar patvirtinto funkcinio ryšio.

## Darbas su tiksliomis zonomis

Zonos kortelę ir jos projektavimo apribojimus aprašo [ZONES.md](ZONES.md).
`KL-Z001` yra pirmoji tikslų darbo kontūrą turinti zona. Senasis ID
`small-courtyard` ir vardų sinonimai išlieka. B etape įvesta antroji
tiksli zona `KL-Z002` / `maxima-east-parking`. Kitos bbox sritys lieka
paieškos ir kameros langais. `context --zone KL-Z001` ir
`export --zone KL-Z001` naudoja iš gyvo SVG kontūro išvestą aprėptį.

Peržiūros mygtukas „Zonos“ leidžia pasirinkti vietą, priartinti ir parodyti
jos darbo ribą. Nuoroda `#zone=KL-Z001` atveria pasirinktą zoną; kartu pateiktas
galiojantis `#view=` išsaugo konkrečią kamerą. Vartotojas braižymo įrankių neturi.

Zoną keičianti užklausa papildoma `"zone_id": "KL-Z001"`. Tai leidimo
identifikatorius, o ne jo pakaitalas: išsaugomi pastatų/gatvės kontūrai,
konkrečios bendros jungtys ir išorinė darbo riba. Privalomų patikrų rezultatas
nereiškia patvirtintos realios būklės ar statybos normų atitikties.

Chrome peržiūra saugo tikslų kameros rėmą DOM `data-view-box`, o nuorodos `#view=x,y,width,height` išsaugo dalijamą vaizdą. `data-map-hash` leidžia sutikrinti žiūrimą brėžinį su originalu. URL kameros reikšmės suapvalinamos iki 0,00001 m; tai keičia tik kamerą, ne geometriją.

```bash
python -m map_engine.cli context --view-box 58 263 38 38 --limit 15
python -m map_engine.cli context --url "https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=58,263,38,38" --limit 15
python -m map_engine.cli export --zone small-courtyard --output .map-work/reviews/courtyard.svg
```

Eksportas nepakeičia originalo. Dėl stroke/clipping neaiškumo jis išlaiko objektus, kurių dažas galėtų patekti į kadrą, net jei geometrinis bbox nepatenka. Tai gali padidinti peržiūros failą, bet neleidžia netyčia paslėpti vaizdo.

## 2. Parengti tikslų pasiūlymą

`make` palaiko `polygon`, `polyline`, pasuktą `rectangle`, pastato sienos slenkstį `wall-threshold` ir projektinę `parking-row`. Visa specifikacija pateikiama metrais, su aiškiu vardu, šaltiniu ir statusu. Parkavimo eilė privalo turėti pateiktą paprastą kontūrą; netelpant matmenys ar vietų skaičius automatiškai nemažinami. `DESIGN-DNA.md` aprašo visus laukus ir patikros ribas.

```bash
python -m map_engine.cli --output-json .map-work/request.json make .map-work/spec.json
python -m map_engine.cli draft .map-work/request.json
```

Esamo objekto pataisos request:

```json
{
  "title": "Konkrečios vietos peržiūrimas pakeitimas",
  "reason": "Tikslus vartotojo pageidavimas ir duomenų pagrindas",
  "operations": [
    {
      "op": "set_attributes",
      "object_id": "TIKRAS-RASTAS-OBJEKTO-ID",
      "target": [0],
      "attributes": {"fill": "url(#walkway-bond)"}
    }
  ]
}
```

`target` yra pats objektas (`self`), stabilus jo vidinio elemento ID (`svg:<id>`) arba nuliniais indeksais skaičiuojamas vaikų kelias, nustatytas iš `inspect --geometry`. Jis nėra ekrano paspaudimo spėjimas. Leidžiamos operacijos: `set_attributes`, `replace_object`, `add_object`, `remove_object`, `replace_definition`. Atributo `null` reikšmė jį pašalina. Naujai definition reikia `create: true`, pašalinimui `remove: true`.

`add_object` gali turėti `before: "ESAMO-OBJEKTO-ID"` arba `before: "svg:esamas-id"`, kai naują dangą reikia nupiešti po esamais bortais ar kita detale. Nenurodžius `target`, naudojamas tiesioginis nurodyto objekto tėvinis sluoksnis, įskaitant bevardį SVG sluoksnį. Nurodžius `target`, abu objektai privalo priklausyti tam pačiam sluoksniui. Naujas objektas paveldi jo transformacijas ir išvaizdos atributus, todėl juos perskaityk prieš parengdamas koordinates. Įdėti naujo objekto į kitą identifikuotą objektą negalima. Praleidus `before`, išlieka pridėjimas pasirinkto sluoksnio pabaigoje.

Esami objektai išlaiko ID. Nauji objektai turi savo vardą (`data-name`), tipą (`data-kind`), šaltinio aprašą (`data-source`) ir vieną palaikomą statusą (`data-source-status`): `historical-source`, `user-drawing`, `proposal` arba `needs-verification`. Bendros medžiagos, clip ar kitos definition pakeitimo poveikis išvardijamas atskirai. Globalūs CSS stylesheet, animacija ir CSS geometrijos transformacijos neleidžiami; išvaizda keičiama SVG dažymo atributais ir bendrais raštais, todėl koordinačių skaičiavimas lieka aiškus.

## 3. Peržiūrėti ir patikrinti

```bash
python -m map_engine.cli diff draft-TIKRAS-ID
python -m map_engine.cli diff draft-TIKRAS-ID --geometry
python -m map_engine.cli check draft-TIKRAS-ID
```

Draft rezultatas pateikia `candidate.svg`, `diff.json`, `before.svg`, `after.svg` ir `validation.json` kelius. Tikrink tik keičiamą vietą, bendrą vaizdą ir paveiktus priklausomus objektus. Nė viena iš šių komandų neperrašo originalo.

Patikros apima XML/SVG saugą, baigtines koordinates, kreivių ir transformacijų parsavimą, unikalius ID, nuorodas, semantinius metaduomenis, medžiagas, originalo/candidato vientisumą ir deklaruotus užraktus. Jos neįrodo kiekvieno realaus praėjimo, statybos normos ar visų galimų dangų persidengimų. Tokioms sąlygoms reikia konkrečios vietos matavimo ir aiškios vietinės patikros. Šaltinių ribos neištrinamos vien dėl sėkmingo testo.

## 4. Patvirtinti, pritaikyti, paskelbti

Tik po vartotojo aiškaus pritarimo konkrečiam peržiūrėtam draft:

```bash
python -m map_engine.cli approve draft-TIKRAS-ID --reference "TIKRO vartotojo patvirtinimo nuoroda"
python -m map_engine.cli apply draft-TIKRAS-ID
python -m map_engine.cli validate
```

`approve` įrašo operatoriaus liudijimą apie tikrą patvirtinimą. Programa pati nenustato, ar žmogus iš tikrųjų jį pasakė; šios atsakomybės negalima pakeisti išgalvotu tekstu. Source, candidate, request ir policy hash pakeitimas panaikina seno patvirtinimo tinkamumą. Originalas pakeičiamas atominiu failo įrašymu, o durable žurnalas saugo keistus fragmentus.

Į vieną GitHub leidinį įtrauk pakeistą SVG, jo ledger ir darbo checkpoint. CI patikrina naują source ir engine, tik tada paskelbia. Aktyvi peržiūra kas 20 s tikrina jau paskelbtą manifestą. Pasikeitus tik brėžiniui, SVG pakeičiamas po sėkmingo parsisiuntimo ir jo SHA-256 patikros. Pasikeitus pačiai peržiūrai, patikrinama versijuoto HTML žyma bei drobė ir atidaromas naujas puslapis. Abu atvejai išsaugo dabartinę kamerą, įskaitant ką tik atliktą priartinimą. Senesnis publikavimo laikas neatšaukia naujesnio leidinio.

## 5. Atšaukti ir tęsti kitą sesiją

```bash
python -m map_engine.cli history --limit 5
python -m map_engine.cli history event-TIKRAS-ID
python -m map_engine.cli rollback event-TIKRAS-ID --reference "TIKRO vartotojo patvirtinimas atšaukti šį pakeitimą"
python -m map_engine.cli work --task "Trumpas atlikto darbo aprašas" --zone small-courtyard --next "Vienas konkretus kitas žingsnis"
```

Atšaukimas veikia naujame clone, jei į Git įkeltas ledger. Jis atsisako perrašyti vėlesnį neatitinkantį brėžinį. Nutrauktas įrašymas palieka write-ahead įvykį; pirmiausia perskaityk jo būseną, nekartok apply aklai. Kiekvienas atšaukimas irgi yra naujas audituotas pakeitimas.

## Galutinis 9/10 kokybės priėmimas

Privaloma pagal Edgaro 2026-12-09 nurodymą pačiam tikrai įvertinti užbaigiamą rezultatą. Šis priėmimas taikomas braižymo etapo vizualinei ir funkcinei visumai; techninio pakeitimų paketo testai bei publikavimas registruojami atskirai.

1. **Apimtis prieš pataisas.** Įvardyk tvarkomą zoną, jos paveiktas jungtis ir siekiamą rezultatą. Po peržiūros nemažink apimties tam, kad paslėptum rastą trūkumą. Patikrinta viena zona nėra viso kvartalo priėmimas.
2. **Tikras vaizdas.** Pats peržiūrėk dabartinį bendrą ir priartintus vaizdus, jų prieš / po palyginimą. Galutinei būsenai naudok paskelbtą peržiūrą su patikrintu map hash; maketas ar ankstesnė ekrano nuotrauka nėra naujos versijos patvirtinimas.
3. **Vietos logika.** Patikrink esmines takų bei įvažiavimų jungtis, dangų paskirtį, parkavimo ritmą ir tinkamą laisvą erdvę pagal šio etapo apimtį. Prireikus jungtį įrodyk geometrija, o ne vien nepersidengimo testu. Statinė geometrija nepristatoma kaip nepadarytas posūkių modelis.
4. **DNR ir brėžinio švara.** Įvertink medžiagų bei spalvų nuoseklumą, bortų galus, nereikalingus dubliavimus, tarpus, siūles, sluoksnių tvarką ir pastato / kiemo grafikos aiškumą. Esamų kontūrų nekeisk vien dėl gražesnio vaizdo be pagrįsto projektinio sprendinio.
5. **Sąžininga išvada.** Įvardyk likusius konkrečius trūkumus ir tik tada skirk argumentuotą subjektyvų balą iš 10. Aiškiai atskirk patvirtintus duomenis nuo projektinių prielaidų. Balas nėra testų procentas, darbų procentas, realios būklės tikslumo garantija ar statybos normų atitiktis.
6. **Taisyti arba priimti.** Kai balas mažesnis nei 9 arba neišspręstas bent vienas esminis vertinamos vietos trūkumas, etapas lieka atviras ir tęsiamos autorizuotos pataisos. Nepakelk balo vien todėl, kad pasibaigė iteracija. Pakėlimą pagrįsk konkrečiu patikrintu pagerėjimu; esminio trūkumo nepaslepia kitų sričių vidurkis. Jei darbą blokuoja konkretus trūkstamas šaltinis ar prieiga, tai užfiksuok kartu su tikru dabartiniu įvertinimu. 9/10 leidžia aiškiai įvardytus smulkius pasirenkamus patobulinimus — nereikia siekti begalinės 10/10 tobulybės.
7. **Išsaugoti įrodymus.** Peržiūros įraše nurodyk etapą ir apimtį, SVG hash, tikrus bendro bei priartintų vaizdų įrodymus, balą su pagrindimu, likusius trūkumus ir priėmimo būseną. `work.json` bei kvartalo planas turi rodyti tą pačią tikrą būseną. Tik šiam kokybės priėmimui praėjus etapą galima žymėti užbaigtu ir pereiti prie kito.

Ši taisyklė nekeičia galiojančių geometrijos patvirtinimo, saugomų objektų ir publikavimo reikalavimų. D etapo pakartotinė 6,5/10 peržiūra lieka atvira iki realių pataisų ir naujo įvertinimo.

## Sistemos užbaigimo kriterijai

1. Vienas source ir visi esami objektai pasiekiami per katalogą.
2. Pavadinimų, zonų ir kameros paieška grąžina ribotą kontekstą.
3. Galioja vienas medžiagų ir dizaino taisyklių rinkinys.
4. Tikslių figūrų kūrimas pagamina tik patikrinamą pasiūlymą.
5. Draft / diff / check nepaliečia originalo.
6. Pritaikymui būtinas tikslaus draft pritarimas; pasikeitusi bazė atmetama.
7. Atšaukimas atkuria tikslius baitus ir veikia be laikino draft katalogo.
8. Darbų checkpoint ir istorija leidžia tęsti iš aiškios būsenos.
9. CI tikrina šį engine ir šį SVG, o paskelbta peržiūra gauna naują leidinį.
10. Visa eiga išbandyta izoliuotai ir engine parengimo metu pats žemėlapis liko nepakeistas.

100 % reiškia šių Map Engine 1.0 darbo eigos kriterijų įvykdymą. Tolimesnio žemėlapio atkūrimo pažanga vertinama atskirai.

### Įvykdytas Engine 1.0 priėmimas

2026-12-07 visi 10 kriterijų įvykdyti. Priėmimas apėmė 111 Python testų, faktinio peržiūros scenarijaus būsenų testus, originalo validavimą ir visą GitHub Actions publikavimą. Gyvame Chrome patvirtinta paskelbta engine versija, 881 originalo objektas, trys peržiūros mygtukai, priartinimas ir kameros atkūrimas po puslapio perkrovimo. Iš tikros Chrome kameros gautas ribotas CLI kontekstas, sutikrinus to paties SVG hash.

Visa draft → pritarimo patikra → apply → atšaukimo eiga išbandyta izoliuotose kopijose; atšaukimas veikė ir be laikino draft katalogo. Tikras `planas/map.svg` liko baitas į baitą nepakeistas. Konkretūs patikros duomenys ir kita darbo užduotis saugomi `map_engine/work.json`. Naujas žemėlapio pakeitimas toliau vykdomas pagal aukščiau aprašytą eigą.

## K19

Aplinkai reikia Python 3.12 ir numatytos Shapely versijos. Įdiegimas ir patikra projekto šaknyje

    python -m pip install -r requirements.txt
    python -m map_engine.cli quality
    python -m map_engine.cli quality --draft DRAFT_ID
    python -m map_engine.cli --output-json .map-work/joins.json quality --kerb-request
    python -m unittest discover -s tests -p "test_map_*quality.py"

Prieš draft patikrink, ar joins.json turi operacijų. Užklausa parengia tik abipusiai artimiausius nesujungtus dviejų vienodo pločio bortų galus iki 7,5 cm. Kiekvienas galas juda ne daugiau kaip 3,75 cm. Tada taikoma įprasta draft, diff, check, vaizdo peržiūros, approve ir apply eiga. Dideli tarpai, trišakiai, neaiškios dangos ir realios įvažos automatiškai neužpildomi. Naujas saugomos zonos ribas tikrina esama zonų patikra.

Kiekviena pataisos patikra lygina ankstesnį ir siūlomą brėžinį. Rodomi nauji bei išnykę radiniai ir sumažėjusi patikros aprėptis. Pilna leidinio patikra stabdo skelbimą dėl aiškiai deklaruotų vietų kiekio neatitikimo arba atskirų vietų persidengimo. Atskiro vertinimo reikalaujantys radiniai matomi plane pasirinkus **Patikra**. Išvados saugomos quality_reviews.json pagal viso brėžinio SHA-256 ir radinio ID. Žyma nepanaikina radinio ir neatleidžia nuo privalomų patikrų.

### K43–K45 · Viso kvartalo jungtys

`quality --kerb-request` taip pat siūlo trumpą sklandų lanką tarp dviejų tiesių. Keičiamos abi to paties borto linijos kartu. Jeigu keičiama atraminė tiesė, lanko pasiūlymas atidedamas iki kitos patikros. `quality --cycle-request` atskiria siaurą plokščią juostą nuo senos vejos ribos. Anksčiau naudota ašis lieka istoriniam palyginimui. Prieš tvirtinant variantą reikia patikrinti abu nuovažos kraštus.

Įprasta `quality` patikra apima bortų sluoksnius, trumpus posūkius, dviračių tako pjūvius ir brūkšnius, gatvių ženklinimo žingsnį bei perėjų prieigas. Po `python scripts/build_pages.py` paleisti `python scripts/audit_rendered_edges.py`. „Chrome“ palygina tas pačias jungtis prieš bei po vaizdo paruošimo. Ataskaita saugoma `.map-work/rendered-edges.json`. Siūlomų apžiūrėti posūkių sąrašas apima ir sąmoningus kampus.

Prieš skelbiant „GitHub Pages“ tikrinamas brėžinio kontrolinis kodas, privalomos jungtys, mažiausia patikros aprėptis ir visų pastabų vertinimas. Jei keičiama pati schema, pirmiausia palyginti dingusių matavimų vietas ir paskirtį. Tik pagrindus pakeitimą atnaujinti `edge_expectations.json` bei išsaugoti palyginimą. Vertinimas `quality_reviews.json` galioja konkrečiam brėžiniui ir radiniui. Kritinės klaidos pastaba neuždaro.

Atpažinimo ribos

- Bortai tikrinami pagal metrines ašis. Vienas laisvas galas savaime nėra klaida.
- Dangos tikrinamos pagal atpažintus paviršių poligonus, 1,2–18 cm pločio ruožus nuo 65 cm ilgio bei atitrūkusius takus. Sudėtingi kreiviniai paviršiai, nestandartinės kaukės ir nežinomi raštai gali likti neįvertinti.
- Eilės vertinamos pagal įprastą vietinį linijų žingsnį. Ženklinimo fragmentai tikrinami pagal plotą, dubliavimą ir dydį. Tuščias asfaltas savaime nėra vieta automobiliui.
- Įėjimų artumas vertinamas tik pagal atpažintus durų simbolius ir paprastus pastatų kontūrus. Tai neįrodo praėjimo, manevravimo ar norminės atitikties.
- Naujiems objektams naudok aiškius data-kind, data-part, matmenų ir paskirties atributus. Pridėk teigiamą bei neigiamą testą naujai taisyklei. Prieš plėtrą įvertink aprėptį, ne vien radinių skaičių.

## K63 · Tikrinimas braižant ir skelbiant

1. Paleisk `python -m map_engine.cli automate`. Rezultate matysi objektų skaičius, siūlomų taisymų savininkus, peržiūros priežastis ir kameros nuorodas, kai žinoma vieta. Komanda originalo nekeičia.
2. Įprastas `draft` automatiškai prideda aiškius taisymus prie to paties juodraščio. Pažiūrėk `automatic_repairs` ir visą skirtumą. Susijusios kampo pusės taisomos kartu. Atskiras braižytojo nepaliestas objektas neliečiamas.
3. Ankstesnėms klaidoms panaudok `python -m map_engine.cli automate --draft`. Jei taisymų nėra, katalogas nekuriamas. Jei tiksli patikra nurodo vieną privalomą zoną, jos ID parenkamas automatiškai ir dar kartą tikrinamas. Parametras `--zone` nustato tikrinamą ribą. Jis neatrinks mažesnės taisymų grupės. Kelias ribas kertančius pasiūlymus skaidyk pagal savininkus ir peržiūrėk atskirai.
4. Prieš siūlant pataisą ji pakartojama atmintyje. Naujas neatitikimas, likęs taisytinas objektas ar pakitęs saugomas elementas stabdo priėmimą. Tada galioja įprasti `diff`, `check`, vizualinės peržiūros, `approve` ir `apply` žingsniai. Variklio programų kontroliniai kodai taip pat įtraukti į juodraščio tapatybę.
5. Neišsprendžiamą radinį patikrink priartinęs. Tik kai tyčinę išimtį pagrindžia vaizdas ir objekto paskirtis, į `automation_reviews.json` įrašyk to radinio `signature` su konkrečiu paaiškinimu. Pasikeitus radinio objektų geometrijai vertink iš naujo. Bendroji `quality_reviews.json` patikra toliau veikia atskirai.
6. `python -m map_engine.cli automate --check` prieš publikavimą stabdo leidimą dėl likusių pataisų ar neįvertintų radinių. Naršyklės patikra `python scripts/audit_visual_grid.py --max-background 240 --check-new-gaps` palygina fono plyšių vietas abiejuose sektoriuose. Vienintelei peržiūrėtai rytinio stogo sandūrai leistina iki 75 pikselių tik nustatytame lange. Panaikinus tą plyšį, pašalink išimtį. Detalesnis pavyzdys saugomas [K63 apžvalgoje](reviews/K63-2026-12-12/README.md).

Nauja atkūrimo taisyklė turi naudoti patikrinamą šaltinį, grąžinti ribotą operacijų sąrašą ir neaiškius atvejus. Įtrauk ją į `automation.RULES` su teigiamu, saugomos išimties bei pakartotinio vykdymo bandymais. Iš anksto patikrink ir nematomus sluoksnius, svetimų objektų ženklinimą, apkirpimą bei praėjimus.

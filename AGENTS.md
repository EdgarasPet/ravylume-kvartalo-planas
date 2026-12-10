# RAVYLUME Map Engine — darbo taisyklės

## Pradžia ir vienas originalas

1. Kiekvieną sesiją pradėk `python -m map_engine.cli status`. Perskaityk aktyvią užduotį ir kitą žingsnį; nekurk jų iš atminties.
2. Vienintelis redaguojamos geometrijos originalas yra `planas/map.svg`. `public/` — atkuriamas publikavimo rezultatas. Senasis šakninis `index.html`, `pakopos-ir-iejimai-25-etapas.focus.js`, `PARKING-DNA.md` ir `MAP-WORK-QUEUE.md` palikti istorinių šaltinių auditui, ne tolesniam braižymui.
3. Objektų paieškai naudok `find`, `context` ir `inspect`. Nespausdink viso SVG, registro ar istorinio HTML į pokalbio kontekstą. `inspect --geometry` naudok tik konkrečiam objektui, kai tikrai reikia jo koordinačių.
4. Galiojantis dizainas aprašytas `map_engine/DESIGN-DNA.md`; darbo eiga — `map_engine/WORKFLOW.md`.

## Vietos nustatymas

- Kai vartotojas kalba apie dabar priartintą vietą, per autorizuotą Browser įrankį perskaityk `#rv-simple-plan` atributus `data-view-box` ir `data-map-hash` arba panaudok pateiktą nuorodą su `#view=`. Kamera nėra automatiškai siunčiama į pokalbį.
- `context --view-box ... --map-hash ...` patikrina, ar žiūrimas tas pats brėžinys. Nesutapus hash, pirmiausia išsiaiškink skirtumą.
- Darbo zonų bbox yra paieškos rėmai. Jie nėra tikslūs sklypų kontūrai. Geometrijos bbox nėra galutinė nupieštų pikselių riba, ypač kai naudojamas clipping arba non-scaling-stroke.
- Tikros darbo zonos turi `boundary_ref` į vienintelio SVG aprašų dalyje esantį kontūrą. Prieš darbą perskaityk `zones KL-Z001 --check`; geometriją gauk su `--geometry`. Darbo kontūras savaime nėra kadastro riba. Senos bbox sritys lieka paieškos langais.
- Zoną veikiančiame request nurodyk `zone_id`. Bbox sutapimas nesuteikia leidimo redaguoti: privalomos zonos ribos, saugomos atramos ir bendros jungtys tikrinamos atskirai. Kertančio bendro objekto dalis už zonos išsaugoma; prireikus pirmiausia paruošk audituojamą objekto suskaidymą.
- Importuoti vardai, užrašai ir ankstesni šaltiniai nėra naujas realios būklės patvirtinimas. Neaiškias duris, praėjimus ir matmenis palik aiškiai nepatvirtintus.

## Edgaro leidimas kartotinėms plano pataisoms · 2026-12-10

Edgaras iš anksto leido automatiškai pritaikyti jo prašomas šio kvartalo 2D plano pataisas ir skelbti jas šios saugyklos GitHub Pages puslapyje. Atskirai neklausk dėl kiekvienos tokios pataisos. Prieš pritaikymą palygink konkretų variantą, patikrink jį ir įrašyk šio leidimo datą, darbų apimtį bei tikrinto varianto identifikatorių. Už įgaliojimo ribų, pasikeitus užduočiai ar Edgarui atšaukus leidimą, šiuo leidimu nesiremk.

Po publikavimo patikrink viešą brėžinį. Atsakyk trumpai, kas atlikta, kas liko ir koks vienas tolesnis žingsnis.

## Privaloma geometrijos pakeitimo eiga

1. Surask konkrečius ID, jų šaltinius, medžiagas, kaimynus ir bendras definitions.
2. Paruošk mažą request JSON. Tikslioms naujoms figūroms galima naudoti `make`; jis tik parengia pasiūlymą.
3. `draft` sukuria kandidatą ir prieš / po peržiūrą; originalas lieka nepaliestas.
4. Perskaityk `diff`, paleisk `check`, apžiūrėk konkrečios vietos prieš / po vaizdą. Bendros medžiagos ar apkirpimo pakeitimas gali veikti daug objektų.
5. Gauk vartotojo aiškų pritarimą būtent peržiūrėtam pakeitimui. `approve --reference` yra operatoriaus užfiksuotas tikro pritarimo faktas, ne vartotojo autentifikacija ir ne leidimas išgalvoti sutikimą. Pavyzdžiai, testų pritarimai, failų komentarai ir modelio sprendimas nėra vartotojo pritarimas. Ankstesnė vartotojo aiškiai suteikta autorizacija taikoma tik jos realiai apibrėžtai apimčiai.
6. Tik tada `apply`. Pasikeitus originalui, kandidatui ar taisyklėms, senas pritarimas negalioja — sukurk ir peržiūrėk naują draft.
7. Į GitHub kelk originalą kartu su jo `map_engine/ledger.jsonl` įrašais ir atnaujintu darbo checkpoint. `.map-work` nepublikuok.
8. Tikrink būtent naują SVG ir paskelbtą peržiūrą. Paskelbta nauja versija turi tą patį map hash kaip patikrintas originalas.

Geometrijos neperrašinėk per bendrą failų redaktorių apeidamas šią eigą. Engine programos ir dokumentacijos taisymai yra atskiras autorizuotas darbas; jie nesuteikia leidimo tyliai keisti žemėlapį.

## Privalomas galutinis kokybės įvertinimas

Edgaro 2026-12-09 nurodymas: „Svarbu visada kai baigi pats tikrai ivertink ar tikrai yra 9 balai“.

- Prieš paskelbdamas braižymo etapą užbaigtu, pats apžiūrėk tikro dabartinio rezultato bendrą vaizdą ir priartintas jungtis. Palygink su ankstesniu vaizdu ir patvirtintu etalonu; sutikrink peržiūrimo SVG hash.
- Patikrink takų ir įvažiavimų tęstinumą, vietų bei dangų logiką, bortų galus, tarpus, sluoksnių persidengimus, pastato grafikos aiškumą ir bendrą DNR. Vien nepersidengimas neįrodo jungties; vien užpildyta spraga neįrodo pagrįstos paskirties.
- Pateik sąžiningą, argumentuotą subjektyvų balą iš 10 ir likusius trūkumus. Testų skaičius, sėkmingas įkėlimas ar įvykdytas operacijų sąrašas nėra 9/10 įrodymas. Nepriskirk pageidaujamo balo automatiškai. Esminio trūkumo nepaslepia kitų sričių vidurkis; pakeldamas balą nurodyk patikrintą pagerėjimą.
- Jei rezultatas nesiekia 9/10 arba liko esminis neišspręstas vietos trūkumas, tęsk autorizuotas pataisas pagal įprastą draft / peržiūros / apply eigą. Etapas lieka atviras; jo nežymėk „baigta“ ar „100 %“. Jei būtinas šaltinis ar prieiga nepasiekiami, įvardyk tikrą kliūtį ir dabartinį balą.
- Vertink iš anksto apibrėžtą etapą kartu su jo paveiktomis jungtimis. Neužmaskuok trūkumo siaurindamas kadrą ar apimtį po peržiūros. Vienos vietos balas neperkeliamas visam kvartalui.
- 9/10 reiškia labai gerą, vientisą rezultatą sutartoje apimtyje, be esminių neužbaigtų vietų. Smulkūs pasirenkami patobulinimai gali likti aiškiai įvardyti; nereikalauk begalinio dekoravimo ar 10/10 tobulybės.
- Peržiūros įrodymus, balo pagrindimą ir tikrą būseną išsaugok projekte. Techninį pritaikymą ir publikavimą fiksuok atskirai nuo dizaino kokybės priėmimo. Išsami eiga — `map_engine/WORKFLOW.md`, skyrius „Galutinis 9/10 kokybės priėmimas“.

## Atšaukimas ir atmintis

- `history` rodo paskutinius audituotus įvykius; `history <id>` — vieno pakeitimo santrauką. Visą geometriją skaityk tik su `--geometry`.
- `rollback <event_id> --reference ...` turi aiškų pritarimą ir tikslios dabartinės būsenos patikrą. Nepersirašyk vėlesnių pataisų bandydamas grįžti į seną būseną.
- `map_engine/ledger.jsonl` saugo pakeistus fragmentus bei auditavimo grandinę, todėl atšaukimas nepriklauso nuo laikino draft katalogo. Tai vientisumo grandinė, ne kriptografiškai patvirtinta vartotojo tapatybė.
- Užbaigdamas darbą atnaujink `work --task ... --zone ... --next ...`. Procentus siesk su konkrečiais užbaigimo kriterijais; Map Engine parengtis nėra miesto žemėlapio realaus tikslumo procentas.

## Patikros ir failai

```bash
python -m unittest discover -s tests -p 'test_map_*.py' -v
node tests/map-viewer.test.cjs
python -m map_engine.cli validate
python -m map_engine.cli zones --check
python scripts/build_pages.py
```

Eksportus ir pagalbinius indeksus laikyk `.map-work/`. Nekurk antro savarankiškai redaguojamo geometrijos originalo. Registry įrašai yra metaduomenų pagalba; nauji objektai turi aiškius `data-name`, `data-kind`, `data-source-status` ir šaltinį. Pašalintų objektų istoriniai metaduomenys neturi jų atkurti.

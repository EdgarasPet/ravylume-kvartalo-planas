# F nepriklausomos patikros paketas

Galutinis įrodymas yra [final64-independent-replay.json](final64-independent-replay.json): **64/64 trasos, 57/57 tikslios jungtys, 695 108 tikrintos transporto padėtys; pažeidimų nėra.** Priėmimo sprendimas ir praktiniai apribojimai pateikti [judgement.md](judgement.md). Tai visa iš anksto apibrėžta F transporto jungčių apimtis turimo žemėlapio ribose, ne viso kvartalo kokybės ar tikro eismo sertifikatas.

## Atkūrimas

Iš `F-network-model-2026-12-09` katalogo:

```bash
python -m pip install -r reviewer/requirements-review.txt
python reproduce.py --check
python reproduce.py --verify --output /tmp/ravylume-f-replay
```

`--check` patikrina archyvo baitus ir originalių įvesčių ryšius. `--verify` iš naujo atlieka visą tankią geometrijos patikrą; tai gali užtrukti. Vien nešiojamo paketo paruošimas nebuvo priežastis kartoti jau užbaigtas 695 108 patikras. Adapteris naudoja `payload-index.json`: originalių absoliučių kelių tekstai lieka audito istorija, o reikalingi failai randami archyve pagal tikslius SHA.

Paties nepriklausomo tikrintuvo regresijos:

```bash
python reviewer/test_verify_routes.py
```

Užfiksuotos **22 sėkmingos prasmingos regresijos**, įskaitant paskutinę abipusę tuščios atbulinio važiavimo srities semantiką: važiavimas pirmyn leidžiamas, bet net labai trumpa atbulinė atkarpa atmetama. Tikrintuvas neimportuoja paieškos, tinklo sudarymo ar jų susidūrimo funkcijų. Naudota Python 3.12, Shapely 2.2.0 / GEOS 3.14.1; priklausomybės nurodytos `requirements-review.txt`. Jose nėra paieškos vykdomųjų failų ar laikino runtime kopijos.

Tiksli API adapteriui:

```python
bundle = Bundle.from_paths(network_path, model_path, svg_path, geometry_path)
result = verify_set(routes, bundle, manifest, progress=callback)
```

`routes` išlaiko originalius valdymo segmentus ir gauna `_input_file_sha256` iš tikro raw failo. `manifest.scenarios` galima pateikti išspręstus scenarijų objektus. Leidžiama tik nukreipti jų `geometry_file` į išpakuotus tų pačių baitų failus. Skaitinė geometrija, kliūtys, atbulinės sritys, tikslai, tolerancijos, valdymo segmentai ir originalių trasų SHA nesikeičia.

## Kas tikrinama

`verify_routes.py` iš originalių baitų patikrina SVG → geometrijos išklotinės → tinklo → scenarijaus → transporto modelio → trasos grandinę. Iš važiuojamosios geometrijos nepriklausomai atimamos visos užimtos vietos, išskyrus tiksliai įvardytą tikslinę A vietą. Scenarijus gali tik siaurinti šią geometriją. Tikrinamas visas kėbulo / veidrodžių stačiakampis, ne vien jo kampai ar galinės ašies taškas.

Galinė ašis nepriklausomai integruojama pastovaus kreivumo atkarpomis. Didžiausias žingsnis 0,01 m; tarpinių padėčių judesį dengia iš modelio išvestas 0,011 m apgaubimas. Kartu su 0,10 m modeline atsarga ir 0,001 m skaitine šaltinio kreivių paklaida tikrinamas 0,112 m išplėstas stačiakampis. Šie skaičiai nėra vietos geodezinio tikslumo pažadas.

Kiekvienas vairo kreivumo ar važiavimo krypties pakeitimas reikalauja užfiksuoto sustojimo. Tikrinami spinduliai, galutinė kryptis, pavara, tikslios jungtys ir atbulinio važiavimo vieta. Eismo juostos leistinas poligonas bei keturios konkrečios centrinės linijos figūros įtrauktos į faktiškai tikrinamą laisvą plotą.

[recorded-constraint-audit.json](recorded-constraint-audit.json) papildomai susieja užbaigtą replay su 27 tikrais įvažų / išvažų portalais ir 60 sudėtinių trasų dalių ribomis. Jame patvirtinti 38 eismo juostos apriboti atvejai, 12 trasų su atskira pilno kėbulo atbuline sritimi ir 14 A manevrų, kurių visas leistinas plotas yra vietinis A mazgas. Likusiose 38 trasose atbulinių segmentų nėra. Visų 13 A galutinių padėčių kėbulas su 0,10 m atsarga telpa tikroje tikslinės parkavimo vietos figūroje; A1 atveju naudojama `parking-surface`, ne visas prieinamumo rezervas.

## Galutinio skaičiavimo istorija

`final64-first-pass.json` ir `history/verify_routes-before-empty-region-fix.py` išsaugo pirmą užšaldytą galutinio rinkinio rezultatą. 48 patikrintos trasos liko baitais identiškos. Likusias 16 pirmyn važiuojančių trasų iš pradžių sustabdė per griežta prielaida, kad atbulinio važiavimo sritis negali būti tuščia. Pataisa leidžia tuščią sritį kaip aiškų draudimą važiuoti atgal; ji nesuteikia papildomo važiuojamo ploto. Perskaičiuotos tik šios 16 trasų ir 57 jungtys. `complete_final_replay.py` bei galutinė ataskaita tiksliai išsaugo, kurių kodų SHA tikrino kiekvieną trasą.

`a26-final-map-independent.json` yra ankstesnio SVG istorinis A patikrinimas. Jis nepakeičia dabartinio 64 trasų rezultato. `mainstreet-reversing-defect.json` išsaugo atmestus ilgus atbulinius išvažiavimus; jų negalima laikyti priimtais. `history/` esantys v1/v2 apimties dokumentai taip pat aiškiai istoriniai.

## Šaltiniai ir likusios prielaidos

- [vehicle-dimensions.json](vehicle-dimensions.json) atskiria gamintojo gabaritus nuo priimtų posūkių spindulių, RIGID veidrodžių pločio ir galinės ašies iškyšų prielaidų.
- [vehicle-primary-sources.json](vehicle-primary-sources.json) ir `sources/` fiksuoja pirminius Ford / Isuzu šaltinius ir tikrą jų gavimo būseną. Indeksuotas, bet tiesiogiai negautas PDF nevadinamas atsisiųstu.
- [source-connectivity-correction.json](source-connectivity-correction.json) yra galiojanti v3 apimtis: vidinis vakarinis akligatvis lieka atskirtas, o išorinės įstrižos pravažos ryšys su pietine gatve patvirtintas. Abi tikros įvažos įtrauktos į aptarnavimo scenarijus.
- [west-restoration-independent-preservation.json](west-restoration-independent-preservation.json) ir [west-restoration-independent-geometry.json](west-restoration-independent-geometry.json) saugo mažos šaltinio pataisos nepažeidimo įrodymus.
- `w4-improved-arrival.*` išsaugo konstruktyvų A-W4 pagerinimą, nekeičiant vietos, transporto modelio ar atsargos. Ankstesnis rezultatas ir visos reikšmės aptartos priėmimo dokumente.

Krano, atraminių kojų, konteinerių kėlimo darbai, aukščiai, teisinė posūkių tvarka, gyvo eismo konfliktai, maršrutai už šaltinio ribų ir sklandžių autonominio vairavimo kreivių paruošimas nebuvo patvirtinti. Visų transporto priemonių manevrai priklauso nuo nurodytų modelinių matmenų ir laisvo manevravimo ploto.

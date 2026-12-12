# K59 · Kas pasikeitė Liepojos kvartale

[Prieš ir po](pair59.jpg) · [Stogai ir durys](arch59.md) · [Ženklinimas](ZENKLINIMAS.md) · [Patikrintos jungtys](joints.jpg) · [Matavimai](grid.json)

Nuo `4ebc4bf` pritaikytos 39 SVG operacijos dviem etapais. Pirmame buvo 38 operacijos. Peržiūrėtas variantas `draft-20261212T093019Z-4f4cca641ffa4e54`, įrašas `event-20261212T093737Z-4cd1d1a4991346d5`. Pirminio ir pritaikyto brėžinio SHA-256 sumos saugomos matavimuose. Žiūryklė nekeičia originalių takų, stovėjimo vietų, medžių ir pastatų ribų.

## Pakartotinė peržiūra

[Priartinti palyginimai](detail.jpg) · [Keturios kameros](detail.json)

Visų 13 eilučių vaizdai peržiūrėti dalimis, įtartinos vietos dar kartą tikrintos 896 px raiška. [Antrasis variantas](grid.json) įtraukia šiuos du pataisymus.

- `r06c01` pagalbinė apkirpta ištisinės juostos kopija turėjo seną kontūrą. Dėl to 12 cm linija ties įvaža pastorėdavo iki maždaug 21,6 cm. [Ženklinimo generatorius](../../marking_approach.py) tikrina visas tiesiogiai susietas kopijas ir įtraukia jų pataisas į tą pačią užklausą, išsaugodamas apkirpimą. Variantas `draft-20261212T095354Z-1d46bcf7109344db`, vienas veiksmas, įrašas `event-20261212T095645Z-5ad1767068ac4918`.
- `r11c07` dviejų vejų lajos tekstūra dengė vėliau nutiestą įstrižą taką. Dabar kiekvieno pjūvio lapai lieka tame pačiame sluoksnyje kaip jų laja. [Naršyklės patikra](../../../scripts/inspect_rendered_edges.js) aptinka ir trūkstamą lajos dalį, ir lapijos sluoksnį ne savo vietoje.

Pakartotinai generuojant ženklinimą, kelio dangos riba tikrinama SVG tikslumu (0,00001 m). Prie pietinės įvažos skaičiavimuose buvo likusi siauresnė už šį žingsnį vidinė siūlė. Iki jos skaičiuotas 0 m tarpas nuo simbolio, iki matomos ribos toje pačioje bandomoje padėtyje lieka 11,4 cm. Dabar siūlė nekeičia ženklinimo. Pietinėje prieigoje išlaikyta peržiūrėta 3,5 m padėtis nuo įvažos, nes iki punktyro čia lieka apie 75 cm vietoje 33 cm. Tai brėžinio pasirinkimas, vietoje nematuota.

Skirtingose GEOS aplinkose uždarų žiedų apėjimas gali skirtis. Dabar kontūras supaprastinamas tarp išlikusių viršūnių, kurių vieta sutampa su nauju skaičiavimu SVG tikslumu. Senos koordinatės neperkeliamos. [Patikros](../../../tests/test_map_cycle_corridor.py) atskiria skaičiavimo siūlę nuo 5 cm angos, aptinka ir 1 cm poslinkį, papildomą išlinkį bei naują skylę. Leistinos nuokrypių ribos nepakeistos.

## Matomi pakeitimai

| Sritis | Kas pagerėjo | Kaip tikriname |
| --- | --- | --- |
| Veja ir medžiai | Smulkesni trijų vejų raštai. Lapijos šviesa vienodai krinta ant abiejų pietinio tako medžio dalių. | 24 esamų lajų fragmentai ir 7 projektinės lajos. Kiekvienas pakeistas šešėlis turi savo lają ir vejos ribą. Jungčiai reikalingi bent du atskiri tos pačios formos apkirpimai. |
| Pastatai | 11 dangų siūlių raštų, dvi uždangos pagal staktas, vienodi durų rėmai. | Patikrinta 10 pastatų, 71 stogo dalis, 10 durų ir vieni vartai. Tikrinami visų 11 raštų matmenys, kampas bei paletė. |
| Aikštelės | Įstrižose eilėse trinkelės seka ilgesnę kraštinę. 36 rytinių eilių linijų galai sulyginti. | 15 pagrindinių dangų su 12 vietų intarpų. 164 manevrų bandymai modelyje. |
| Gatvė ir dviračiai | Atskirtos dvi sulipusios juostos, sulyginti 6 trikampiai. Mažiausias tarpas nuo dviračio simbolio iki punktyro padidėjo nuo 5,0 iki 26,6 cm. | 46 gatvės brūkšniai, 42 dviračių tako brūkšniai, 125 skerspjūviai ir trys perėjos. |
| Krovos kiemas | Abiejų konteinerių vidinės briaunos ir trys apvalūs dangčiai. | Tikrinama, kad dangčiai būtų ant kiemo dangos ir nesikirstų su konteineriais ar tarpusavyje. |

[Medžiagų generatorius](../../vegetation_materials.py) naudoja bendrą 3,7 m žingsnio vejos raštą. Smulkūs elementai nerodomi judant. [Žiūryklė](../../../planas/index.html) nustato trinkelių orientaciją iš pakankamai ilgų lygiagrečių bei statmenų kraštinių. Jei kryptis neaiški, paliekamas senasis raštas. Pagrindas ir plytelių matmenys paveldimi pagal [SVG raštų taisykles](https://www.w3.org/TR/SVG2/pservers.html#Patterns). [Statmenas linijos galas](https://www.w3.org/TR/SVG2/painting.html#LineCaps) nekeičia ašies ilgio.

## Ką patvirtina vaizdai

[Palyginimo kameros](pic59.json) apima 24 bendro varianto langus. Gatvės brūkšnių pora paimta iš atskiro ženklinimo bandymo, 7 kamera. Papildomai peržiūrėti [12 želdynų vaizdų](veg59split.json) ir [keturios jungtys](joints.json). Visos koordinatės pateiktos metrais, eilės tvarka x, y, plotis ir aukštis.

Krovos aikštelėje lygintos [2024 m. ortofotografija](../F-source-2026-12-09/ortho2024-loading.png), [3D vaizdas](../F-source-2026-12-09/atlas-loading.jpg) ir [ankstesnis matavimas](../F-source-2026-12-09/loading-containers-review.json). Išsaugoti abu konteinerių kontūrai. Vidinės 14 cm šešėlio juostos yra grafikos įvertis. Dangčių centrai apytiksliai. Masteliui naudotas [„Wavin“ Lietuvos katalogas, 283675442, p. 58](https://mediahub.wavin.com/m/3af87ae91f6ca329/original/Katalogas-Wavin-isores-nuoteku-sistemos.pdf#page=58), išorinis skersmuo 790 mm. Dangčių modelis ir paskirtis vietoje nepatvirtinti.

## Pakartojama patikra

Po `python scripts/build_pages.py` paleisti `python scripts/audit_rendered_edges.py`, `python scripts/audit_district.py` ir `python scripts/audit_visual_grid.py --out k59 --max-background 240`. Palyginimui su kitu išsaugotu rinkiniu pridėti `--compare k58`, jei prieš pakeitimus jis buvo sukurtas su `--out k58`.

- Visų 169 langų kameros sutapo. Priartintame naršyklės vaizde tikrinamos aktyvios dangos, raštų nuorodos, lajos, rėmų plotis ir linijų galai. Bandymų kopijoje tyčia pakeitus vejos matomumą, durų plotį ir trinkelių užpildą aptiktos visos trys klaidos.
- Trys vietinėje patikroje gautos [geometrijos pastabos](../../quality_reviews.json) patikrintos iš arti. 0 kadre išorinis bortas lieka vientisas ir nekerta praėjimo. 1 kadre 4 cm persidengimas paslėptas po pietiniu stogeliu. 2 kadre takas uždengia apatinės dangos sandūrą. 3 kadre matyti vientisa pietinė laja.
- Fono aptikimas abiejose versijose parodė tuos pačius 72 pikselius ties [rytinių stogų sandūra](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=130.45,155.8,5.5,5.5). Šešėlis ortofotografijoje neleidžia pagrįsti stogų sujungimo.
- Modelyje patikrinta 10 pėsčiųjų pradžios taškų, iš jų 7 turi patvirtintą kelią be pakopų. Dviejų papildomo pastato durų ir krovos kiemo darbuotojų durų maršrutai be laiptų lieka nepatvirtinti. Manevrų patikra taikoma išbandytoms trajektorijoms. Ji nenustato teisėto vietų skaičiaus.

**Šio etapo vaizdą vertinu 9/10.** Ryškiau atskirtos lajos ir vejos, stogų bei stogelių siūlės dabar vientisos, aikštelių trinkelės lygiagrečios eilėms. Faktinė augalija, apdaila, slenksčių aukščiai ir dalis ženklinimo yra įverčiai. Toliau svarbiausia patikrinti rytinę sandūrą ir nepatvirtintus slenksčius iš įstrižo rakurso.

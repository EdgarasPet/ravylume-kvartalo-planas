# K58 · pietinė kvartalo dalis

Peržiūrėti visi 65 kadrai nuo `r08c00` iki `r12c12`, įskaitant tuščius kampus už kvartalo ribos. Vieno kadro langas yra 18 × 18 m, 896 × 896 px. Kiekvienai eilutei `r = 8…12` ir stulpeliui `c = 0…12` naudota kamera `#view=(-52+16c),(113+16r),18,18`. Persidengiantys langai apima x nuo −52 iki 158, y nuo 241 iki 323.

[Keturi palyginimai prieš ir po](south-pair.jpg) rodo atskirą pietų pasiūlymą. Jo SHA-256 yra `2efe2cb15823ab6c12d10462ee1cc2e82a1c83297bc04b70162c17b6982480ed`. Pagrindas – `1f88556093cd02dea86f1bd12498b199b7220a3909a28b2073a6a39d6aec86ab`. Galutinis bendras kvartalo variantas tikrinamas atskirai.

| Kadrai | Kas patikrinta | Rezultatas |
|---|---|---|
| r08 | Dviračių atšaka, sankryža, „Maximos“ pandusas, stovėjimo eilės ir techninio priestato aplinka | Gatvės dangoje rastos šešios siaurutės vidinės išpjovos, iš viso 0,038586 m². Po jomis pakartota tos pačios gatvės danga. Išorinis kontūras, pravažiavimai ir vietų skaičius išsaugoti. |
| r09 | Įvažos, vejos, Liepojos g. 2 intarpas, Kretingos g. 51 šiauriniai laiptai | Skirtinga intarpo medžiaga pagrįsta [E etapo šaltiniais](../E-residential-source-correction-2026-12-09.md). Senųjų laiptų linijos paliktos. |
| r10 | Gyvenamieji namai, konteinerių aikštelė, rezervuota vieta ir pėsčiųjų jungtis | Ties x 69,84, y 272,32 persidengia po trinkelėmis esantys sluoksniai. Matoma danga vientisa. |
| r11 | Pietiniai takai ir stogai, aikštelės pabaiga | Kretingos g. 51 ir gretimo stogo sandūroje neliko 11,23 m² fono plyšio. [2024 m. ortofotografijoje](../F-source-2026-12-09/ortho2024-f.jpg) ties x 111, y 296 matoma šviesi stogo briauna. Parinkta neutrali grafinė juosta. Jos medžiaga vietoje nepatvirtinta. Ties x 90,46, y 294,59 išorinis bortas nenutrūksta, skersinis tęsinys kirstų taką. |
| r12 | Takų šakos ir Liepojos g. 4–6 fasado sandūra | [TOPO 493314](../E-source-2026-12-09/gis-selected-surfaces.json) plytelių kraštas čia beveik tiesus. Pašalintas trikampis įsikišimas į veją, sulygintos 4,2 m ilgio vejos ir nuogrindos briaunos. Bortelis baigiasi prie vejos. Pirminis trumpas stogo išsikišimas išsaugotas. |

Papildomos kameros, visos 680 × 680 px, yra `28,305,7,7`, `105,290,13.8,13.8`, `68.2,254.5,4,4`, `83,257.2,3,3` ir `15,294,30,30`. Aštuonių operacijų pasiūlymo patikra nerado naujų klaidų. Likę du anksčiau įvertinti signalai aprašyti r10 ir r11. Pakartotinai patikrintos visos 18 pėsčiųjų trasų. Naujas praėjimas po pastatais neįvestas.

**Pietinių sandūrų vaizdas vertinamas 9/10.** Neliko juodo stogų plyšio ir ilgo dangos smaigalio vejoje. Tikslią stogų sandūros apdailą ir galimą įėjimą iš kiemo reikėtų patvirtinti gatvės lygio vaizdu.

## Pakartojama viso kvartalo patikra

```sh
python map_engine/reviews/K58-2026-12-12/k58_south_gaps.py --svg planas/map.svg --min-area 0.001 --limit 0
python map_engine/reviews/K58-2026-12-12/k58_south_test.py
```

`k58_south_gaps.py` skaito visus apvalaus kvartalo SVG užpildus, įskaitant be objektų ID nupieštus daugiakampius. Jis įvertina transformacijas, tiesiogiai pažymėtą matomumą ir paprastas apkirpimo sritis. Nuo apskritimo atimami 25 mm dėl aproksimavimo. JSON pateikia plotą m², rėmą, vidinį tašką ir požymį, ar spraga siekia kraštą. Rezultatai rikiuojami nuo didžiausio. `--limit 0` grąžina visus.

Prieš taikymą iš nurodyto pagrindo paleistas `python map_engine/reviews/K58-2026-12-12/k58_south.py`. Jis parengia tik `.map-work/south58.json`. Prie patikros pridėjus `--proposal .map-work/south58.json`, pakeitimai išbandomi atmintyje. Atskiro pietų pasiūlymo atveju visame kvartale liko 51 geometrinis signalas vietoje 57. Mažiausia iš šešių asfalto išpjovų nesiekė 0,001 m² slenksčio.

Signalus būtina lyginti su naršyklės vaizdu. Tikrintuvas neskaičiuoja kontūrinių linijų dengiamo ploto, raštų skaidrumo, kaukių, CSS ir naršyklės glodinimo. Neatpažintos arba atviros figūros suskaičiuojamos atskirai. Dalis labai siaurų tarpų priartinus yra uždengti bortelių. Trys sintetiniai testai tikrina atranką pagal plotą, apkirpimą, poslinkį, paslėptas figūras ir siaurų vidinių išpjovų atskyrimą.

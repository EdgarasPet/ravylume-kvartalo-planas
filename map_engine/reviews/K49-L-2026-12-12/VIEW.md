# K50, K53, K54 ir K56. Kvartalo peržiūra

Tikrinau `planas/index.html` su SVG `c28467b1d6aa`. Pataisos galioja rodomam brėžiniui, nekeičia originalių koordinačių, angų ar maršrutų.

## K50. Posūkiai ir sandūros

Iš 91 pavienio borto galo rasta viena beveik tiesi pora ties (72,351 m, 153,926 m). Jos galai persidengia 27,2 mm. Peržiūroje betonas tęsiamas tik tarp abipusiai vienintelių tos pačios grupės lygmens kandidatų arčiau nei 30 mm, kai šoninis nuokrypis neviršija 8 mm ir sutampa kryptis. Kita artimiausia pora už 106 mm liko atskira. Išliko 9 T jungtys. Nekeisti įvažiavimų pločiai ir posūkių spinduliai. Tai brėžinio tolerancijos.

## K53 ir K54. Dangos ir augalija

Iš arti matyti tas pats 200 × 100 mm trinkelių raštas ir 4,5° kryptis. Kai trinkelės eilė ekrane nesiekia 3 pikselių, rodoma vientisa tako spalva. Nuo 30 iki 52 pikselių metrui paryškėja siūlės. Iš toli nupiešiami lajų siluetai, iš arti grąžinami lapijos atspalviai.

43 vejų paviršiai naudoja mažą kartojamą žolės raštą. 20 vietinių grupių išlaiko buvusių lajų šešėlius pagal vejos kontūrą ir jo skyles. Anksčiau 240 × 240 m tekstūra iš arti išsiliedavo. Kreivėms ir už pradinės tekstūros ribų esantiems plotams paliekamas senas atvaizdavimas.

## K56. Judėjimas

„Chrome“ be grafinio lango, 760 × 760 CSS pikselių. Kiekvienoje vietoje atlikau 32 serijas po 4 įvykius per kadrą. Matavau intervalus tarp `requestAnimationFrame` iškvietimų, praleidau tris pirmuosius. Lentelėje mediana ir 95-asis procentilis milisekundėmis. Tai vietinis bandymas, jo trukmė priklauso nuo įrenginio ir apkrovos.

| Veiksmas ir vieta | Vaizdo nuorodos dalis | Prieš | Po |
|---|---|---:|---:|
| Mastelis, kvartalas | `#view=-51,114,208,208` | 66,8 / 150,0 | 16,7 / 33,3 |
| Mastelis, kiemas | `#view=61,268,28,28` | 16,8 / 50,1 | 16,7 / 16,8 |
| Mastelis, takas | `#view=64,287,14,14` | 33,3 / 50,0 | 16,7 / 16,9 |
| Mastelis, pervaža | `#view=16,176,19,19` | 50,0 / 83,3 | 16,7 / 16,8 |
| Slinkimas, kvartalas | `#view=-51,114,208,208` | 50,0 / 66,8 | 16,7 / 16,8 |
| Slinkimas, takas | `#view=64,287,14,14` | 17,1 / 33,5 | 16,7 / 16,8 |

Kamera gauna visus poslinkius, ekrane jie sujungiami per vieną kadrą. Po 130 ms ramybės grįžta tekstūros. Bandymas `node tests/map-viewer.test.cjs` patvirtino visas 21 grupę, įskaitant išlaikomą žymeklio vietą, atskiras angas, vejos skylių iškirpimą ir nepakitusius pradinio SVG baitus.

# J etapas. Teritorijos įranga ir orientavimas

[Patikrintas brėžinys](https://github.com/EdgarasPet/ravylume-kvartalo-planas/commit/2cd659c9a663f45d903f5bb9735b4896fab81888) · [Pradinis inventorius](../J-inventorius-2026-12-10.md) · [Įgyvendinimo planas](../../KVARTALO-PLANAS.md)

Pasirinkome vietas, kuriose įranga padeda rasti įėjimą, dviračių stovus arba kelią į stovėjimo aikštelę. Visi 16 objektų turi projektinę žymą `proposal`. Ankstesnių 929 grupių duomenys liko tokie patys. Išėmus du įterpimus iš SVG pabaigos tiksliai atkuriamas I etapo brėžinys.

| Kas pridėta | Kaip parinkta vieta |
| --- | --- |
| 9 apvalūs šviestuvai | Šiltas šviesus centras ir 0,40 m skersmens tamsus gaubtas. Vienas prie mažojo kiemo tako, aštuoni kituose želdynuose ties takų išsišakojimais, laiptais ir posūkiais. |
| 1 šiukšliadėžė | Mažojo kiemo tako rytiniame želdyne. Lyginant su inventoriumi centrą perkėlėme 12,5 cm arčiau tako į (71,475 m, 268,491 m). Tamsi anga atsukta į taką. |
| 3 dviračių stovai | Palei įstrižą šiaurės vakarų fasadą. Tarp gretimų stovų ašių 1,65 m, vieno stovo atramų centrus skiria 0,90 m. |
| 1 suolas | Prie stovų lygiagrečiai fasadui, atsuktas į pėsčiųjų juostą. 1,80 × 0,60 m rėmas ir keturios sėdimosios lentelės. |
| 2 orientaciniai simboliai | Dviračio piktograma ant trinkelių prie stovų ir krypties rodyklė pėstiesiems ties rytine jungtimi. Rodyklės kryptis atitinka taką iki 1,80 m angos. |

## Praėjimai ir ribos

- Prie stovų modeliavome po du 2,00 × 0,70 m dviračius ir papildomus 0,70 m priešais suolą sėdinčio žmogaus kojoms. Greta telpa 2,20 m pločio ir 13,40 m ilgio laisva juosta. Atskirai patikrintas 1,80 m skersmens disko kelias per atvirą prieigą. Tikro įėjimo po stogeliu vieta ir naudojimas lieka nepatvirtinti.
- Mažajame kieme iki 1,80 m pločio jungties nuo šviestuvo lieka 0,81 m, nuo šiukšliadėžės apie 0,22 m. Tarp šiukšliadėžės ir borto yra apie 0,07 m. Įdėklas keliamas aukštyn. Jeigu žmogus tuštindamas užima 0,60 × 1,20 m palei kraštą, laikinai praeiti lieka 1,20 m.
- Aštuoniems šviestuvams už abiejų privalomų zonų ribų skaičiavome po 0,24 m spindulio rezervą. Mažiausias tarpas nuo rezervo iki vejos kontūro apie 1,04 m. Ekrano linijas papildomai vertinome 4 CSS taškų metrui masteliu.
- Visas 16 vietų palyginome su [G etape išsaugotomis](../G-pedestrian-network-2026-12-09/README.md) 26 trajektorijomis, įskaitant jų plotį ir skaičiavimo atsargą. Visų 416 palyginimų tarpai teigiami. Mažiausias tarpas 0,319 m ties šiukšliadėže. Čia naudojamos išsaugotos trajektorijos. Maršrutų paieška iš naujo nevykdyta.

Neturime patvirtintų šulinių, lietaus surinkimo grotelių, nuolydžių ar požeminių tinklų vietų, todėl jų neįbraižėme. Ši peržiūra apima statinį 2D planą. Ji nepatvirtina apšviestumo, dviračių manevrų, tuštinimo vietoje ar atitikties statybos reikalavimams.

## Atkūrimas

Paleisti iš projekto šakninio katalogo naudojant [J leidimą](https://github.com/EdgarasPet/ravylume-kvartalo-planas/tree/2cd659c9a663f45d903f5bb9735b4896fab81888). Patikrų rezultatai spausdinami JSON formatu.

```bash
python map_engine/reviews/J-iranga-2026-12-10/lights.py
python map_engine/reviews/J-iranga-2026-12-10/west.py
python map_engine/reviews/J-iranga-2026-12-10/court.py
```

| Būsena | SVG SHA-256 |
| --- | --- |
| I leidimas | `0111df5bfc8f3b08852cd3039ce2bcff0829cf2b6a98a18c4e7ac5451e1c14e0` |
| Mažasis kiemas KL-Z001 | `ca33cae71d0dd6698df15ac7a07939640f957631b3161a9f78b216f86a22e514` |
| Visi J objektai | `c8511b88b1a384c4b58a1c3d1f9ca521fa88dd9b2a9361b0739bb8804b55dc60` |

Pakeitimus galima atsekti [žurnale](../../ledger.jsonl). Įrašai `event-20261210T082728Z-1f31a482932e42e5` ir `event-20261210T083031Z-0b0e0b90f18a41f4` priklauso atskiroms darbo sritims.

## Paskelbto plano peržiūra ir įvertinimas

2026-12-10 [paskelbimas pavyko](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48505700724). Debesijos „Chrome“ brėžinio ir peržiūros programos kontrolinės sumos bei leidimo identifikatorius sutapo su išbandytomis versijomis. Patikrintas [visas planas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-98.56532%2C114.07452%2C302.88889%2C208&full=1) ir trys vienodo mastelio vaizdai. Nuorodos atveria tą vietą dabartiniame plane.

| Vieta | Vertinimas |
| --- | --- |
| [Šiaurės vakarų fasadas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=21.85043%2C189%2C23.29915%2C16) | Aiškiai matyti vienodi stovai ir laisva juosta prie jų. Dviračio ženklą lengva atskirti nuo rodyklės kitoje pastato pusėje. |
| [Mažasis kiemas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=59.35043%2C261%2C23.29915%2C16) | Abiejų objektų grafika lieka želdynuose, šviesus gaubtas ir tamsi šiukšliadėžės anga atskiriami. |
| [Rytinis takas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=83.35043%2C185%2C23.29915%2C16) | Ženklas lygiagretus takui. Nei jis, nei šviestuvas neužstoja jungties. |

**J etapo vertinimas 9/10.** Įranga padeda suprasti prieigų paskirtį, išlaikytas vienodas mastelis ir praėjimai. Bendrame vaizde smulkios detalės matomos silpnai, priartinus jos įskaitomos. Prie fasado matoma plona šviesi linija tarp tiksliai sutampančių trinkelių kraštų perduota K etapui. Viso kvartalo vaizdą po J vertiname apie 8,7/10.

# K25–K28 · Bendra tako, borto ir vejos riba

Palyginimuose kairėje rodoma ankstesnė versija, dešinėje tikrintas variantas `0b1cc7084c738d4560c882e1d2056724e4a991f9b56351f42013a1b89403b2ac`. Kameros pateiktos views25.json, buvusių viršūnių koordinatės, dangos grupė ir poslinkis metrais pateikti turns25.json.

## Rezultatas

- K25 atviras. Gatvės vingio ties (85.371, 264.727) siūlymas atmestas dėl saugomų abiejų zonų atramų. Rytinė riba ties (140.491, 254.621) taip pat palikta vietoje. Reikia palyginti su ortofotografija. Pirmas ir penktas palyginimai rodo išsaugotas vietas.
- K26–K28. 10 dviračių tako ir 13 vejos kampų. Šių jungčių vaizdas 9/10. Vietoje laužtų briaunų dangas ir abu borto sluoksnius jungia tas pats liestinis lankas. Prie perėjos neliko smailios trinkelių iškyšos. Praėjimai išliko atviri. Vertinimas neapima nepatikrintų pločių ar viso kvartalo. Spinduliai projektiniai.
- Viso etapo vertinimas 8/10. Matomi ir kiti kampai prie atšakų, kur reikės atskirai tikrinti priešingą tako kraštą. Dvi peržiūrėtos mažojo kiemo pastabos lieka tos pačios.

## Pakartojimas

`python -m map_engine.cli quality --turn-request` parengia pasiūlymą. Taikyti tik per įprastą peržiūrą ir zonų patikrą. Kryptys tikrinamos pjūvyje iki 1,5 mm. Pjūvis iki 46 % trumpesnės atkarpos. Apribojimai yra brėžinio heuristika. Bendrai dangai su daug uždarų kontūrų tarp lanko ir ankstesnės ribos išskiriama vietinė detalė, išlaikant tą patį trinkelių raštą.

![Gatvė ties mažuoju kiemu](proof25-0.jpg)
![Dviračių tako vingiai](proof25-1.jpg)
![Perėjos prieigos](proof25-2.jpg)
![Vejos prie pastato](proof25-3.jpg)
![Rytinis pakraštys ir kvartalas](proof25-4.jpg)
![Pietiniai takai](proof25-5.jpg)

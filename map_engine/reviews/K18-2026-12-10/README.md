# K18 · Bortų jungtys ir stovėjimas

2026-12-10. Kairėje K17, dešinėje K18. Kadrų ribos metrais įrašytos views18.json. Peržiūrėta ir artimu masteliu, ir aplinkinių eismo zonų kontekste.

![Vejos posūkis ir nauja vakarinė vieta](proof18-0.jpg)
![Rytinė įvaža](proof18-1.jpg)
![Kiemo posūkiai](proof18-2.jpg)
![Jungčių detalės ir kvartalas](proof18-3.jpg)

## Bendras atvaizdavimo principas

Peržiūros programa vieną kartą įkeliant planą aptinka sutampančius dviejų atvirų betoninio borto linijų galus. 15 cm pagrindą ir 13,4 cm paviršių abipus jungties brėžia viena trajektorija, o siūles išdėsto pagal viso segmento ilgį. Pakeičia tik atitinkamus senus K5 antgalius. Atskiri, per trumpi, persidengiantys priešinga kryptimi ir trišakiai galai nejungiami automatiškai. Atviro įvažiavimo plotis neišvedamas iš tarpo tarp taškų. Originali geometrija saugoma plane, papildoma apdaila taikoma peržiūroje.

Naršyklės patikra su Playwright ir Chrome vykdoma iš projekto šaknies komanda python tests/check_kerb_rendering.py. Vienodo taško, tarpo, trišakio, užlenkto segmento ir kreivės bandymai turi duoti 1, 0, 0, 0, 1. Pakartojus apdorojimą jungtys negali dubliuotis.

## Geometrija ir įrodymai

- [Balt Soldas gaminių lentelė](https://baltsoldas.lt/lt/produkcija/betono-gaminiai/bortai/) nurodo 0,5, 1 ir 3 m spindulių lenktus bortus. Trikampės vejos kraštai sujungti R 0,50 m lanku pagal abiejų tiesių liestines. Rytinės įvažos kampuose išlaikyta 15 cm pločio juosta, vienoje pusėje ilgas perėjimas į šaligatvį, kitoje apie 0,5 m posūkis, be skersinio slenksčio. Konkretaus gaminio naudojimas vietoje nepatvirtintas.
- Mažajame kieme sujungti įvažiavimo, tako ir konteinerių aikštelės kraštai. Pašalinta matoma linija tarp vienodų trinkelių, išlaikyta bendra geometrinė atrama. Pietinio vingio ašis skiria mažiausiai 1,36 m, tarp bortų lieka apie 1,21 m. Į saugomą vakarinę jungtį ateinantis bortas per 1,46 m sklandžiai išlygina 0,119 m poslinkį.
- Pagal K17 patikrą keturios statmenos vietos kirstų esamas trajektorijas. Vakarinėje kišenėje išbandyta viena 6,50 × 2,20 m lygiagreti vieta. 43 archyvinės trajektorijos tikrintos 2,5 cm žingsniu. Mažiausia atsarga 0,308 m. Atskirai modeliuotas 4,50 × 1,80 m automobilio įsukimas atbulomis dviem R 4,2 m lankais. Mažiausia kėbulo atsarga 0,195 m, nevertinti veidrodžiai ir judančios kliūtys. Duomenys pateikti west18verify.json.

## Vertinimas

Šių jungčių vaizdas 9/10. Vejos smaigalio ir dviejų stačių įvažos laiptelių nebeliko, takas ties posūkiu apvestas iš abiejų pusių. Tai brėžinio vertinimas, ne statybos ar eismo atitikties patvirtinimas. Naujos vietos ženklinimą bei projektinius spindulius reikėtų palyginti su naujesniu vietos vaizdu.

## Techninė būsena

Pritaikyta pagal 2026-12-10 leidimą. Publikavimas tikrinamas atskirai pagal viešo leidimo identifikatorių ir SVG kontrolinę sumą.

- draft-20261210T190314Z-26217349c9a5456b · 9 operacijos · 007692a799b92d24fef10b1da1578c820aeef4d23bf784e7b235b060945b6737
- draft-20261210T190836Z-68c82e92c6f94367 · 7 operacijos · 61f3f673abba1cab2127295d27f166649b869af67c5e721212f2af7cd6b1898a

Naršyklės patikros rezultatas {"joints": 187, "retired_caps": 65, "tests": [1, 0, 0, 0, 1]}

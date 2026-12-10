# K16 · Takų ir dangų jungtys, Liepojos g. ženklinimas

Pritaikyta po peržiūros. Originalas ec633b7f, kandidatas 2d344bf4. K15 geometrija patikrinta ir pritaikyta atskiru vėlesniu įrašu. Šioje peržiūroje lyginami K5–K14 ir K16.

## Ką lyginti

- proof16-0.jpg rodo šiaurinę trinkelių eilę, įstrižą ir ilgąją tako kraštines prie P bei salelės sandūrą. Trinkelių kraštas seka esamo bortelio kreivę. Mėlyno kontūro tarp dangų nebelieka.
- proof16-1.jpg rodo šiaurinę sankirtą. Du 0,70 × 0,11 m brūkšniai išdėstyti pagal ašies ilgį maždaug kas 4,14 m. Pietvakariuose pašalinta trumpa atkarpa ir priderintas aikštelės galas.
- proof16-2.jpg rodo penkis 0,60 m kvadratus ir pietinių perėjų ženklinimą. Išlaikytas atskirų grupių ritmas ir kiekis.
- proof16-3.jpg rodo dvi gatvės ženklinimo sekas ir pietinį kiemą. Papildomas brūkšnys dvigubame tarpe apskaičiuotas pagal gretimus taškus. Matmenys pateikti lanes.json.
- proof16-4.jpg ir proof16-5.jpg rodo kraštines, stogų projekcijas ir įėjimą. Matomoms briaunoms nepriskiriama nauja konstrukcinė paskirtis.
- proof16-6.jpg rodo vakarinę įvažą ir bendrą vaizdą. Bortas baigiamas ties skersiniu tako galu. Remtasi plane įrašytu istoriniu įvažos šaltiniu f-west-mouth-source-restoration-20261209. Naujas ortofotografinis matavimas neatliktas.

## Atkūrimas ir ribos

83 operacijos su 81 objektu saugomos k16.json. Peržiūros programos taisyklės yra planas/index.html. Išsaugotos šešios užpildytos poros. 57 pagalbinės poros nerodomos, 8 rodomos kaip masteliniai bortai, 10 kaip želdyno kraštai ir 11 kaip architektūrinės briaunos. Trys atskiri dubliuoti projekcijų sluoksniai rodomi viena neutralia linija. Keturių senų ekrano storio gairių pašalinimo geometrijos tikrintuvas neleido patikimai įvertinti. Jos išsaugotos šaltinyje ir nerodomos peržiūroje. Atidarius vien SVG be peržiūros stilių tos gairės bus matomos.

Naudotas esamas plano 0,15 m borto modulis. Lietuviško [„Betono mozaikos“ katalogo 14 p.](https://www.betonomozaika.lt/downloads/current/BM_gaminiu-katalogas.pdf?id=3751#page=14) „Via“ gaminio matmenys 1000 × 150 × 300 mm. Konkreti gaminio rūšis vietoje, įrengimo aukštis, trinkelių kampų ir ženklinimo padėtis nėra patvirtinti lauko matavimais.

review.json saugo 19 kameros padėčių ir failų kontrolines sumas. Iš projekto šaknies paleisti šio aplanko compare16.py ir audit16.py su kandidato SVG keliu. Palyginimui reikia nepakeisto pradinio plano. Atvaizdavimui naudojamas Chrome, Playwright ir Pillow. Peržiūros failas kuriamas .map-work/K16.html.

Šių grafinių pataisų vertinimas 9/10. Pašalinti kyšantys eskizo kraštai, žymėjimas vientisas, pėsčiųjų praėjimai liko atviri. Ribotumas – dalis sprendimų priklauso nuo peržiūros stilių. Balas netaikomas visam kvartalui ar jo geodeziniam tikslumui.
Galutinis check praėjo be klaidų. Penkiems objektams naudotos konservatyvios apgaubiančios ribos. Praėjo 16 naršyklės patikrų grupių ir 172 iš 173 bendrųjų testų. Vienas simbolinės nuorodos bandymas negalėjo sukurti bandomosios nuorodos dėl Windows teisių (WinError 1314).

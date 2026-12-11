# Liepojos g. dviračių trasa ir šaligatvis

2026-12-11 · K33 · Patikrintas variantas `d1582e70de2f05e99b9bba7807ebad876ae81a8ec71f9ac97b4bb8b34836eb72`. Pagrindas `0b1cc7084c738d4560c882e1d2056724e4a991f9b56351f42013a1b89403b2ac`. Taikytas 2026-12-10 leidimas kartotinėms kvartalo pataisoms. Palyginimuose kairėje rodoma ankstesnė būklė, dešinėje šis pasiūlymas. [12 kamerų](poses33.json) surikiuotos pagal paveikslų eilutes. [Matavimai metrais](metrics33.json) atlikti modelyje.

## Rezultatas

Vizualiai šią trasą vertinu 9/10. Ties išsišakojimu šaligatvis nebesibaigia smailiu pleištu, abi pervažos turi po dvi eiles vienodos formos kvadratų, ties įvaža neliko atskirų trumpų dažų fragmentų. Y jungtyje bendras plotas natūraliai platesnis. Kairioji pervaža baigiasi ties brėžinio riba. Tai vizualinis schemos įvertinimas, teisinė atitiktis ir vietos matmenys nepatvirtinti.

![Atšaka ir pervaža](proof33-0.jpg)
![Tiesė, įvaža ir šaligatvis](proof33-1.jpg)
![Šiaurinė dalis ir posūkis](proof33-2.jpg)
![Kontekstas ir jungtys](proof33-3.jpg)

## Kaip pakartoti

`python -m map_engine.cli quality --cycle-profile` išveda matavimus. `python -m map_engine.cli --output-json .map-work/cycle.json quality --cycle-request` pagal pradines atramas apskaičiuoja siūlomą pakeitimą. Kai operations tuščias, naujo varianto kurti nereikia. Kitu atveju taikoma įprasta draft, diff, check, peržiūros ir patvirtinimo eiga. Testas test_map_cycle_corridor.py prieš skelbimą perskaičiuoja ir sulygina rezultatą. Naujam rajonui reikia įregistruoti jo kontūrus, jungtis ir ženklinimo objektus. Šios trasos identifikatoriai automatiškai nekopijuojami į kitus rajonus.

Ašis nustatoma iš priešingų ribų skerspjūvių, atšakos kryptį apibrėžia kontroliniai taškai. Pėsčiųjų tako patikra švelniai pastumia ašį, jei šalia lieka per mažai vietos. Fiksuotos jungtys išlaikomos. Brėžinio pirminiai kontūrai saugomi perskaičiavimui. Virš jų išvedama nauja danga. Poslinkis nuo išlygintos ašies ribojamas iki 0,55 m dviejose ilgosiose atkarpose. Atšakos šaligatvio pratęsimas per vejos kraštą yra projekto pasiūlymas. Pirminės ortofotografijos šiai korekcijai nėra.

Skerspjūviai kas 0,25 m. Before ir after žymi mažiausią ir didžiausią plotį bei mėginių skaičių. Galuose praleista po 2 m, šaligatvio sujungimai su plačiomis aikštėmis ir neapibrėžti skerspjūviai į minimumą neįeina. 582 išmatuotų šaligatvio vietų minimumas 1,54 m. 1,50 m yra projekto patikros slenkstis. Tai dangos plotis pagal kontūrus, laisvas plotis tarp realių kliūčių netikrintas. Ašies linija tęsiasi per 6,373 m įvažą. 42 brūkšniai ir 33 kvadratai. Liepojos g. trims sekoms išlaikytas 8 arba 4 m žingsnis, pakoreguoti 34 brūkšniai. Ištisinės ašinės linijos ir kitų gatvių režimai neperprojektuoti.

## Kokie duomenys dar būtini

[Via Lietuva taisyklėse](https://vialietuva.lt/wp-content/uploads/2025/02/Taisykles_PDT.pdf#page=27) 95 punkte 2,50 m dvipusio tako variantas priklauso nuo srauto. Čia pasirinkta mažiau kaip 50 dviratininkų per valandą prielaida. [60–63 punktai ir 8–9 lentelės](https://vialietuva.lt/wp-content/uploads/2025/02/Taisykles_PDT.pdf#page=20) sieja spindulį ir paplatinimą su greičiu, pločiu ir kliūtimis. Naudotas bandomasis 20 km/h variantas su iki 5 cm kraštu. Spindulys įvertintas pagal tris taškus kas maždaug 0,8 m. Plotis kreivėse didėja simetriškai iki 2,85 m, taikomas švelnus perėjimas. Septyniose intervalų grupėse mažiau kaip 12 m, todėl paplatinimas apribotas lentelės kraštu. Jų negalima pripažinti patikrintomis 20 km/h kreivėmis. Review_radius_under_12m pateikia pradžią ir pabaigą metrais nuo kiekvienos atkarpos pradžios. Reikia srautų, aukščių, greičių, matomumo ir pervažų statuso patikros. 8,5 cm kontrastinga grafinė juosta ir dviračių piktogramos yra scheminės.

[Horizontaliojo ženklinimo taisyklių](https://e-tar.lt/rs/actualedition/TAR.91891E789689/SEAXoErkBT/) 11 ir 13 punktai naudoti 0,12 m pločiui ir brūkšnių ritmui. Tako ritmas 1 m ir 3 m. Gatvės ritmai 2 m ir 6 m bei 3 m ir 1 m. Pervažų kvadratų kraštinė ir tarpas 0,50 m. Esamos septynios zebro juostos išsaugotos. Du ankstesni rankinės patikros įrašai kitame kieme nepasikeitė.

Briaunų patikroje liepojos-cycle-profile-v1 priskirtas užpildytų paviršių grupei. Pilka skiriamoji juosta suformuota iš dviejų kontūrų skirtumo ir ties pervažomis nutrūksta. Ji nėra iškilus dvigubu potėpiu piešiamas bortas. Geometriją perskaičiuoja atskira dviračių tako patikra.

# L · gatvės atkarpos bandymas

Tai sintetinė atkarpa, skirta bendrų ribų ir pločių patikrai prieš plečiant kvartalą. Esamas planas, registras ir pasiūlymų eilė nesikeičia. Komanda priima tik naujo SVG failo vardą.

```sh
python -m map_engine.street_section --start 0 0 --end 40 0 --bays 6 --output pilot-40.svg
python -m map_engine.street_section --start 10 -4 --end 40 36 --bays 8 --road-width 7 --walk-width 2.4 --bay-width 2.6 --bay-depth 5.1 --driveway-width 6 --output pilot-50.svg
python -m unittest discover -s tests -p test_map_street_section.py
```

[40 m atkarpa](pilot-40.jpg) ir [50 m įstrižas variantas](pilot-50.jpg) peržiūrėti naršyklėje visu SVG masteliu 1000 × 475 ir 700 × 785 px languose.

- Ašies galai žymi gatvės vidurį vietiniais SVG metrais. 40 m bandyme važiuojamoji dalis yra 6,50 m, takas 2 m, šešios vietos po 2,50 × 5 m, įvaža 5 m. Po 10 m palikta vejoms.
- Ties įvaža ir stovėjimo eilės priekiu bortelis nutrūksta. Greta esantys paviršiai dalijasi tiksliai tais pačiais taškais. Pritrūkus vietos atkarpa atmetama. Parametrai yra bandomieji.
- Medžiagos paimtos iš projekto registro, trinkelių raštai sukami pagal ašį. Slenkstis pririštas prie scheminio fasado. Patikra randa vietinį kelią iki šoninio tako.
- Testai apima posūkį, perkėlimą, pločių keitimą, vienos vietos eilę, dangų plotus, dažų ribas, atvirą įvažą ir pasikartojantį rezultatą. Visuose trijuose variantuose rasta po 10 bendrų segmentų. Perkeliant tašką `(0, 3.25)` į `(0, 3.55)` kartu juda gatvės kraštas, takas ir abu bortelio brūkšniai.
- Papildoma `python scripts/audit_district.py` patikra atmintyje sujungia dvi atkarpas ties 40 m riba. Sutampa visi 6,5 m gatvės ir 2 m tako. Naudojant F automobilį ir K48 posūkio modelį, su 4,20 m galinio tilto posūkio spinduliu patikrintos 838 kėbulo padėtys iki visiško įsukimo į įvažą. Tai statinė geometrijos patikra. Eismo taisyklės konkrečioje vietoje, tikri įėjimai ir aukščiai lieka atskiras darbas.

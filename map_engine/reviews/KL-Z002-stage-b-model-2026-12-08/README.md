# B etapo ribotos manevrų patikros įrodymai

Šiame kataloge išsaugoti paieškos šaltiniai ir rastų trajektorijų duomenys.
Tai vienas 4,50 × 1,80 m automobilio modelis su 2,70 m ratų baze ir
4,20 m mažiausiu galinės ašies posūkio spinduliu. Veidrodžiai, realūs
nuolydžiai ir vairo pasukimo greitis nemodeliuoti.

Pasirinktoje 6,00 m naudingo gylio galvoje patikrintas apsisukimas ir
dviejų pirmų stovėjimo vietų atvykimas bei išvykimas, kitas vietas laikant
užimtomis. Pradinių variantų nerasta trasa nėra neįmanomumo įrodymas.
Ši patikra neapima visų 38 vietų, posūkio iš gatvės ar kitų transporto
priemonių ir nėra realios įrengimo atitikties patvirtinimas.

Nepriklausomai atkurti išsaugotas trajektorijas galima iš repo šaknies:

```bash
python3 map_engine/reviews/KL-Z002-stage-b-model-2026-12-08/terminal_verify.py
```

Programa tikrina padėtis ne rečiau kaip kas 0,01 m, išlaikydama
0,10 m kėbulo rezervą ir papildomą 0,011 m tarpinių padėčių apvalkalą.
Ataskaitą ji įrašo šiame kataloge į `terminal-maneuver-review.json`.
Pradinis patikrintas rezultatas išsaugotas
[bendroje manevrų ataskaitoje](../KL-Z002-stage-b-maneuver-2026-12-08.json).

`terminal_search.cpp` ir `bay_search.cpp` išsaugo ribotos paieškos
implementaciją; nepriklausomas atkūrimas vykdomas atskiru Python kodu.
Modelio ribas ir kiekvieno atvejo krypties pakeitimus aprašo ataskaita.

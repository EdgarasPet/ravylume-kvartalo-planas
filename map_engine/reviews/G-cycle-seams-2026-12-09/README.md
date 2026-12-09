# G — šiaurinio dviračių kirtimo grafika

2026-12-09 pritaikyta ribota dviejų šiaurinių dangų sandūrų grafinė pataisa. Vietinis kandidato įvertinimas po root ir dviejų nepriklausomų peržiūrų — **9/10**. Galutinį viso G priėmimą ir gyvo leidinio patikrą seka `work.json` bei atskira G užbaigimo peržiūra.

Pradinis SVG: `c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0`.
Pritaikytas SVG: `bb1e90de7ad2718857cf3a7913dfbbee2de194f62f51625b6ec786a714cb1b98`.
Draft: `draft-20261209T201935Z-c5594ff9bd954b8f`; įvykis: `event-20261209T202351Z-3b605139dd1b413f`.

## Kas pasikeitė

Abi anksčiau dvigubos skersinės linijos dabar skaitomos kaip plonos dangos sandūros. Naudota ribota esamos raudonos dangos grafika su ta pačia globalia faktūra. Du atkuriami plotai — 7,974 ir 7,672 m² — yra tikslioje esamų raudonų paviršių sąjungoje. Jie nepraplečia tako ar fizinio kirtimo. Šeši į juos patenkantys balto ženklinimo poligonai tiksliai atkurti. Šaltinio centrinės linijos išliko, todėl neskelbiama, kad galimas nuleistas bortas išnyko ar jo aukštis patvirtintas.

Visos 912 ankstesnių objektų grupių, 1966 originalūs piešimo lapai, jų santykinė tvarka, 33 definicijos ir visi 424 esami ekrano storio kontūrai nepakeisti. Pridėta viena lokali grafinio atkūrimo grupė ir viena apkirpimo definicija. Seno tikro krašto vidinė grafinė pusė gali suplonėti; jo tiksli padėtis ir išorinė pusė išlieka. Naujos fizinės dangos ar judėjimo srities nekurta.

![Prieš pataisą](before-north.png)

![Pritaikytas vietinis kandidatas](after-north.png)

## Sprendimo pasirinkimas

Tiesioginis senų ekrano storio linijų atributų pakeitimas atmestas esamos zonų patikros: be viewport kontrakto negalima įrodyti jų metrinio dažo apvalkalo. Apsauga nekeista ir neapeita. Pirmas baigtinės dangos variantas su 0,85 m vidiniu rezervu techninę patikrą praėjo, bet **atmestas vizualiai**: likę stori galai priminė siaurą angą. Šie bandymai yra `rejected/`; nė vienas nepritaikytas.

Priimtas atskiras baigtinis sprendinys leidžia tik vietinį vidinės krašto grafikos suplonėjimą, išlaikant visą išorinės ribos padėtį ir tęstinumą. Jis praėjo esamą nepakeistą guard, o paveiktų privalomų A/B zonų nėra. Techninis PASS savaime nebuvo kokybės priėmimas: papildomai peržiūrėti 480, 800 ir 1600 px bendri vaizdai bei artimos jungtys.

## Įrodymai ir ribos

- [Tiksli užklausa](request.json), [pritaikymo įrašas](apply.json), [pakartotinis check](root-check.json).
- [Geometrijos aprėptis](geometry-proof.json), [išsaugojimas ir pikselių palyginimas](preservation-proof.json).
- [Vietinis vizualus vertinimas](visual-review.json), [nepriklausomas geometrijos, ženklinimo ir kokybės auditas](independent-quality-review.json).

Priartinus matomas nedidelis vidinės krašto linijos storio perėjimas atkūrimo pakraštyje. Išorinė riba nenutrūko; tai smulkus grafinis skirtumas. Baigtinė metrinė pataisa negarantuoja seno ekraninio dažo uždengimo savavališkai mažame viewport; vertintas realiai naudojamas mastelių diapazonas. 0,015 m linija yra scheminė grafika, ne borto pločio matavimas. Du atkurti tako ašies dažų fragmentai išlaiko ankstesnį `needs-verification` statusą.

Pietinio kirtimo pikseliai ir visos ankstesnės geometrijos nepakeistos. Platesnio G tinklo pagrindimas saugomas [pėsčiųjų tinklo pakete](../G-pedestrian-network-2026-12-09/README.md); čia pateiktas 9/10 taikomas vietinei pataisai, ne visam kvartalui.

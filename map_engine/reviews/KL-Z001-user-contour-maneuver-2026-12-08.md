# KL-Z001 · naudotojo pažymėtų kraštų varianto manevrų patikra

**PASS — 12 vietų, 24 pilni vidiniai atvykimo ir išvykimo maršrutai.**

Tikslus patikrinto SVG SHA256:
`35eb397c397a4142cf3807a1919b53ddc45d01dc3540c75fbe231029153b8ba0`.

Tai nauja perbraižytų kraštų geometrijos patikra. Ankstesnio 12 vietų
benchmark ir ankstesnių 13 / 14 vietų variantų ataskaitos paliktos istorijoje;
jų trajektorijos ar patogumo įvertinimai šiam variantui automatiškai nepriskirti.
Auditas nekeičia žemėlapio ar registro.

## Tikrinama geometrija

Vietinė U/V sistema: pradžia `(62.759, 271.847)`, posūkis 4,3° pagal laikrodžio
rodyklę, matmenys metrais; U į rytus, V į pietus.

| Grupė | Tikro SVG ribos | Vietų skaičius ir dydis |
|---|---|---|
| W | U4,55–11,05; V6,8–19,3 | 5 × 6,50 × 2,50 m |
| E | U19,49999–25,99999; V6,8–19,3 | 5 × 6,50 × 2,50 m |
| N | U8,19999–17,09999 ir 17,09999–25,99999; V0,7–3,3 | 2 × 8,90 × 2,60 m |

Centrinis tarpas yra **8,44999 m**. Rytinio ir šiaurinio krašto 0,00001 m
skaitinis įtraukimas nekuria papildomos naudojamos erdvės. Šiaurinių vietų
priekyje lieka 3,50 m manevravimo juosta iki šoninių vietų pradžios V6,8.
Už N vietų išlaikoma 0,75 m laisva juosta V−0,05–0,7: ji atrodo kaip bendra
pilka danga, tačiau kėbului šiame audite yra draudžiama.

**Fizinis automobilio kontūras baigiasi V20,2; borto važiuojamasis kraštas
prasideda V20,05.** Tarp šoninių vietų pabaigos V19,3 ir borto lieka 0,75 m.
Toliau atkuriama veja ir paliekama siaura tiesioginė pėsčiųjų jungtis; nei
veja, nei jungtis nenaudojamos automobilio apsisukimui.

Auditas ima būtent pagrindinio grindinio objekto `data-active-footprint-ref`
nurodytą `court-contour-drive-boundary`. Istorinis didesnis grindinio
pagrindas ir naujas bortų redagavimo apvalkalas **nenaudojami kaip leidžiama
manevravimo erdvė**. Papildomas konservatyvus apribojimas ties faktiniu E
vietų galiniu kraštu neleidžia naudotis seno pagrindo iškyša į rytus.

Kiekvienam manevrui visos kitos **11 vietų užimtos visu jų stačiakampiu**.
Iš tikro SVG paimti aptarnavimo grindinys, šiaurinė laisva juosta, šiaurinė
tako jungtis, pietinė veja ir jungtis, galiniai eilių bortai, abu nauji
užpildyti pietiniai bortai ir likęs vakarinis aptarnavimo bortas. Patikrinti
ir visi 10 ratų ribotuvų.

Pagal aiškų naudotojo pažymėtos rytinės juostos pakeitimą senųjų rytinių
takų vidiniai galai U24,2–26 priskirti aikštelei. Išorinės jungčių dalys
U≥26 išsaugotos kaip kliūtys. Ištisinis pėsčiųjų praėjimas per užimtas
naujos E eilės vietas šiuo auditu neteigiamas ir netikrinamas.

## Modelis ir rezultatas

- Kėbulas: **4,5 × 1,8 m**, be veidrodėlių.
- Ratų bazė: 2,7 m; priekinė ir galinė kėbulo iškyšos po 0,9 m.
- Mažiausias galinės ašies trajektorijos spindulys: 4,2 m.
- Kėbulo rezervas visose trasose: **0,10 m į visas puses**.
- Papildomas 0,011 m apvalkalas dengia judėjimą tarp mėginių. Galinė ašis
  juda ne didesniais kaip 0,01 m žingsniais. Didžiausias pagal kreivumą
  apskaičiuotas būtinas papildomas apvalkalas: 0.009562812 m.
- Ratams naudojami atskiri gaubtai; priekinis gaubtas konservatyviai apima
  visus rato pasukimo kampus. Tikrinami visi ratai prieš visus ribotuvus.

| Patikra | Rezultatas |
|---|---:|
| Pilni atvykimai | 12 / 12 PASS |
| Pilni išvykimai | 12 / 12 PASS |
| Patikrintos pozos | 91 642 |
| Kliūčių ir užimtų vietų kirtimai | 0 |
| Aktyvaus automobilio kontūro kirtimai | 0 |
| Ratų kirtimai per ribotuvus | 0 |
| Didžiausias krypties keitimų skaičius | 3 atvykstant; 3 išvykstant |

Tolimiausia į pietus patikrinto kėbulo **su 0,10 m rezervu ir 0,011 m
mėginių apvalkalu** riba yra V19.859995. Iki naujo borto pradžios V20,05
lieka dar 0.190005 m. Šis rodiklis apibūdina pasirinktas modelio
trasas; jis nėra pažadas dėl didesnio automobilio ar kitokio vairavimo.

## Kiekvienos vietos manevrai

Skaičiuojami važiavimo pirmyn / atgal krypties keitimai. Pirmosios pasirinktos
pavaros įjungimas nepridedamas. Atbulinės eigos ilgis lentelėje yra visų
atbulinių atkarpų suma, suapvalinta iki 0,001 m; pilni skaičiai, kreivumai,
atkarpų pabaigos ir kryptys išsaugoti JSON.

| Vieta | Įstatymas į vietą | Atvykimo keitimai | Atbulai atvykstant, m | Išvykimo keitimai | Atbulai išvykstant, m |
|---|---|---:|---:|---:|---:|
| W1 | atbulomis | 1 | 12.247 | 2 | 4.536 |
| W2 | priekiu | 2 | 7.330 | 3 | 16.738 |
| W3 | atbulomis | 3 | 17.607 | 2 | 0.900 |
| W4 | atbulomis | 3 | 19.104 | 0 | 0.000 |
| W5 | atbulomis | 3 | 21.604 | 0 | 0.000 |
| E1 | atbulomis | 1 | 12.247 | 2 | 4.536 |
| E2 | priekiu | 2 | 7.395 | 3 | 16.738 |
| E3 | atbulomis | 3 | 17.607 | 2 | 0.900 |
| E4 | atbulomis | 3 | 19.104 | 0 | 0.000 |
| E5 | atbulomis | 3 | 21.604 | 0 | 0.000 |
| N1 | atbulomis | 1 | 8.797 | 2 | 4.200 |
| N2 | atbulomis | 1 | 17.806 | 0 | 0.000 |

Visi W ir E automobiliai galiausiai statomi **tiksliai ties vietos pločio
centru**. W1, W3–W5 žiūri į rytus; E1, E3–E5 — į vakarus. W2 statoma priekiu
į vakarus, E2 — priekiu į rytus. Pasirinkta orientacija yra patikrinto
manevro pavyzdys, ne privaloma eismo kryptis ar naujas ženklas.

### W2 ir E2 pakeitimas po pietinio ploto grąžinimo vejai

Ankstesniam atbuliniam parkavimui naudota išvykimo trajektorija rėmėsi
pietine erdve maždaug iki V21. Ši erdvė nebepriskiriama aikštelei, todėl
senasis įrodymas nepanaudotas.

Naujame variante iš centro U15,3 atbulomis pasislenkama į parengiamąją
padėtį: W2 atveju **3,00 m į rytus iki U18,3**, E2 atveju **3,05 m į
vakarus iki U12,25**; šiems dviem lankams taikomas R4,2 m. Į vietą sukama
priekiu, o paskutiniame tiesiame privažiavime atliekamas švelnus **0,20 m
poslinkis į pietus dviem R35 m lankais**. Jis užbaigiamas maždaug 0,312 m
tiese. Galutinė galinė ašis yra W2 `(8,50; 10,55)`, E2 `(22,05; 10,55)`:
jokio galutinio 0,20 m poslinkio nuo vietos centro nelieka.

Išvažiuojant šis centravimo judesys tiksliai pakartojamas atbulai, po to
koridoriuje atliekamas apsisukimas. **Abiem šioms vietoms patikrintas
atvykimas turi 2, o išvykimas — 3 krypties keitimus.** Tai apčiuopiamas
mažesnio pietinio asfaltuoto ploto kompromisas; visų manevrų supaprastėjimas
neteigiamas. Kiti žemesnių šoninių vietų atvykimai taip pat turi centrinį
apsisukimą; trečiųjų vietų išvykime yra 0,90 m atbulinis išlygiavimas.

### Šiaurinės vietos

N1 statoma priekiu į rytus, galinė ašis `(9,30; 2,25)`. Po įvažiavimo į
centrą naudojama viena nenutrūkstama atbulinė seka ir R4,2 m parkavimo
lankas. Išvažiuojant pirmyn pasislenkama **1,80 m į rytus dviem R8,4 m
lankais**; ties V14,105 atliekamas vienas trijų punktų apsisukimas. N1
atvykimas turi 1, išvykimas — 2 krypties keitimus.

N2 statoma priekiu į vakarus, galinė ašis `(24,90; 2,25)`. Iš centrinio
koridoriaus atbulomis pasislenkama **2,50 m į rytus nuo U15,3 iki U17,8**
dviem R4,2 m lankais, tada naudojamas **R7,1 m** galinis parkavimo lankas.
Visos šios atbulinės dalys sudaro vieną nenutrūkstamą atbulinę seką.
Iš N2 išvažiuojama vien pirmyn. Kita N vieta abiem atvejais laikoma pilnai
užimta. N automobilių kėbulų vidurio V2,25 padėtis yra 0,25 m į pietus nuo
jų vietų geometrinio vidurio; visas patikrintas apvalkalas lieka leidžiamoje
erdvėje. Galinės padėtys ir kėbulo ribos pateiktos JSON.

## Praktinės ribos

Atvykimas prasideda ties galine ašimi U1,6 / V4,45, išvykimas baigiasi ties
U4,25 / V4,45, automobiliui žiūrint į vakarus. **Posūkis pačioje gatvėje
netikrintas.** Modelis yra vieno mažo greičio automobilio kinematinis
pavyzdys; vairas gali būti persukamas sustojus. Parinktos trasos parodo
įgyvendinamą atvykimą ir išvykimą, bet nėra trumpiausių trajektorijų paieška
ar kasdienio vairavimo patogumo sertifikatas.

Didesni automobiliai, veidrodėliai, aptarnavimo ir avarinės tarnybos, judantys
eismo dalyviai, pėsčiųjų konfliktai, matomumas, nuolydžiai ir sniegas čia
nesimuliuoti. Ribotuvai laikomi pakankamai žemais kėbulo iškyšai virš jų;
realus jų aukštis ir automobilio dugno tarpas nepatvirtinti. Ankstesnio
varianto didesnio kėbulo diagnostika šiam perbraižymui nepriskirta.
Ši 2D geometrijos patikra nėra teisės aktų atitikties, prieinamumo ar
sertifikuotos realaus automobilio trajektorijos patvirtinimas.

## Pakartojimas

Po šio kandidato pritaikymo, iš saugyklos šaknies:

```bash
python map_engine/reviews/KL-Z001-user-contour-maneuver-2026-12-08.py \
  --repo . \
  --candidate planas/map.svg \
  --expected-sha256 35eb397c397a4142cf3807a1919b53ddc45d01dc3540c75fbe231029153b8ba0 \
  --report map_engine/reviews/KL-Z001-user-contour-maneuver-2026-12-08.json
```

Scenarijus rašo tik nurodytą JSON ataskaitą. Jis tikrina tikslų šaltinio hash
ir įrašo savo bei poligonų bibliotekos SHA256. JSON yra visų 24 maršrutų
pilnas skaitinis įrodymas ir faktinių kliūčių ribos.

- Audito scenarijaus SHA256: `89ffd045753224828adda2621e1294067097e68232175e5603cc13e0c5276e7d`.
- Poligonų bibliotekos SHA256: `b437a7eb0978289ae51c66d99b640a8898449fec9b71dc3c225e9ac54622e63f`.

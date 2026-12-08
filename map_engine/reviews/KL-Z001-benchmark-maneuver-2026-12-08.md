# KL-Z001 · 12 vietų patogumo varianto manevrų patikra

**PASS — 12 vietų, 24 pilnos vidinės atvykimo / išvykimo trasos.**

Tikrinamas galutinis SVG SHA256:
`017cfb82556d6d7ac241020479b3abcd18ac0469cb0b28a07657ea8482a28c80`.
Ankstesnių 13 ir 14 vietų variantų įrodymai palikti atskirai istorijoje.
Šio audito metu žemėlapis ir registras nekeisti.

## Tikrinama geometrija

Vietinė U/V sistema: pradžia `(62.759, 271.847)`, posūkis 4,3° pagal laikrodžio
rodyklę, matmenys metrais; U į rytus, V į pietus.

| Grupė | Tikro galutinio SVG ribos | Vietos |
|---|---|---:|
| W | U4,55–10,55; V6,8–19,3 | 5 × 6,0 × 2,5 m |
| E | U18,2–24,2; V6,8–19,3 | 5 × 6,0 × 2,5 m |
| N | U8,2–16,2 ir 16,2–24,2; V0,7–3,3 | 2 × 8,0 × 2,6 m |

Centrinis koridorius yra 7,65 m pločio. Šiaurinių vietų priekyje palikta
3,5 m manevravimo juosta, o už jų — automobiliui draudžiama 0,75 m juosta.
Pietvakarinės eilės pabaiga yra V19,30; iki tikro pietvakarių borto dažo
lieka apie 0,869 m. Įvaža yra be papildomo iškyšulio.

Kiekvienos tikrinamos vietos atveju **visos kitos 11 vietų užimtos visu jų
stačiakampiu**. Iš tikro SVG perskaityti ir kliūtimis laikyti aptarnavimo
grindinys, šiaurinė saugos juosta ir užpildytas kraštas, išoriniai takai,
ribotas W pietinis grindinys, NE tako užbaigimas ir tikri bortų dažo kontūrai.
Įtraukti fiksuotas pietvakarių laužtinis bortas ir centrinis pietų bortas,
kurio šiaurinis dažo kraštas siekia V21,05. Visas automobilio apvalkalas
privalo likti tikrame darbo kontūre.

## Bazinis modelis ir rezultatas

- Kėbulas: 4,5 × 1,8 m, be veidrodėlių.
- Ratų bazė: 2,7 m; priekinė ir galinė iškyšos po 0,9 m.
- Mažiausias galinės ašies trajektorijos spindulys: 4,2 m.
- Kėbulo rezervas visose trasose: 0,10 m į visas puses.
- Papildomas 0,011 m apvalkalas dengia judėjimą tarp mėginių: galinė ašis
  juda ne didesniais kaip 0,01 m žingsniais, o reikalingas tarpinio judėjimo
  priedas apskaičiuojamas iš kiekvieno segmento kreivumo ir kėbulo dydžio.
- Ratų atramoms atskirai tikrinami ratų apvalkalai. Ratai per atramas nekerta.
  Atramos laikomos žemomis, galinčiomis būti po kėbulo iškyša; realus jų aukštis
  ir automobilio dugno tarpas dar nepatvirtinti.

| Patikra | Rezultatas |
|---|---:|
| Pilni atvykimai | 12 / 12 PASS |
| Pilni išvykimai | 12 / 12 PASS |
| Patikrintos pozos | 83 404 |
| Kliūčių ar užimtų vietų kirtimai | 0 |
| Darbo kontūro kirtimai | 0 |
| Ratų kirtimai per atramas | 0 |
| Didžiausias krypties pakeitimų skaičius šoninėse trasose | 3 atvykstant; 2 išvykstant |

Visų šoninių vietų modeliuojamas automobilis statomas per vietos plotį ties
jos centru. Specialių centimetrinių galutinės padėties poslinkių nereikia.
Viršutinių šoninių vietų išvažiavime prieš lygiavimo lanką palikta papildoma
0,5 m tiesi atkarpa į vakarus: automobilis iš pradžių pravažiuoja užimtos N1
vietos kampą, paskui lygiuojasi į įvažą. Krypties perjungimų tai neprideda.

## Šiaurinių vietų manevrų pagerėjimas

| Vieta | Modeliuojama kryptis | Atvykimo krypties pakeitimai | Išvykimo krypties pakeitimai |
|---|---|---:|---:|
| N1 | Priekiu į rytus | 1 | 2 |
| N2 | Priekiu į vakarus | 1 | 0 |

**Abi N vietos pasiekiamos be išankstinio trijų punktų apsisukimo.** Įvažiuojama
į centrinį koridorių, tada vieną kartą perjungiama į atbulinę eigą ir viena
nenutrūkstama seka įstatoma į pasirinktą vietą. N1 naudojamas 4,2 m galinės
ašies lankas, N2 — 6,3 m lankas po atbulinio šoninio pasislinkimo koridoriuje.
Kita N vieta visą laiką laikoma pilnai užimta.

Iš N2 išvažiuojama tik pirmyn, į kairę per šiaurinį pravažiavimą. N1 pirmyn
išvažiuoja į centrinį koridorių; jame atliekamas vienas trijų punktų apsisukimas
ir išvažiuojama į gatvės pusę. Šios orientacijos yra patikrintų manevrų
pavyzdžiai, ne nauji privalomi eismo ženklai. Manevrai nėra optimalaus
vairavimo instrukcijos ar pažadas, kad nereikės važiuoti atbulomis.

## Didesnio kėbulo jautrumo patikra

Papildomai tos pačios parinktos N trasos tikrintos su 4,8 × 1,9 m kėbulu,
paliekant tą pačią 2,7 m ratų bazę, galinės ašies spindulius ir 0,10 m rezervą.
Tai kūno apvalkalo jautrumo bandymas, ne konkretaus didesnio automobilio modelis.
Ilgesnio kėbulo paskutinė tiesi išvykimo atkarpa baigiama 0,35 m anksčiau,
kad kėbulas liktų toje pačioje vidinės įvažos zonoje.

Nepakeistose trasose N1 atvykimas ir N2 išvykimas PASS. N1 apsisukimo apvalkalas
susikerta su užimta E vieta; N2 įvažos lanko apvalkalas susikerta su užimta N1.
Todėl **bazinis 24 trasų PASS nėra visų didesnių automobilių patvirtinimas**.
Jautrumo patikra pakartojama tuo pačiu scenarijumi, pridėjus
`--north-body-check` ir nurodžius atskirą ataskaitos kelią.

Po šio rezultato atlikta tik keturių konkrečių variantų papildoma patikra,
nekeičiant SVG, kėbulo prielaidų ar rezervo:

| Papildomas 4,8 × 1,9 m kėbulo variantas | Rezultatas |
|---|---|
| N1 apsisukimo pradžia pastumta 0,20 m į vakarus; prieš tai du 9 m spindulio lygiavimo lankai | FAIL: rezervas kerta užimtą W eilę |
| N1 apsisukimo pradžia pastumta 0,40 m į pietus | FAIL: rezervas vis dar kerta užimtą E eilę |
| N2 įvažos centras V4,50; galinis parkavimo lankas R6,70 iš U16,40 / V8,95 | Atvykimas ir išvykimas PASS |
| N2 įvažos centras V4,50; galinis parkavimo lankas R7,00 iš U16,10 / V9,25 | Atvykimas ir išvykimas PASS |

N2 variantuose įvažos centras pastumtas 0,05 m į pietus, nes pirminis didesnio
kėbulo konfliktas buvo dar įvažos lanke ties užimta N1. Iš centrinio koridoriaus
naudojami du atbuliniai 4,2 m spindulio pasislinkimo lankai ir nurodytas galinis
parkavimo lankas. Galutinė galinė ašis lieka U23,10 / V2,25, automobilis žiūri
į vakarus. Vienas krypties pakeitimas atvykstant ir išvykimas vien pirmyn
išlieka. Išsaugotas bazinis scenarijus ir JSON nėra pakeisti šiais variantais.

Taigi didesnio kėbulo N2 trasai yra ribotai patikrinta alternatyva, tačiau
N1 išvykimas šiam didesniam kėbului lieka nepatvirtintas. Daugiau variantų
neieškota; visi 12 vietų patvirtinti tik anksčiau aprašytam baziniam modeliui.

## Praktinės ribos

Bazinio atvykimo pradžia yra galinė ašis U1,6 / V4,45. Išvykimas baigiasi ties
U4,25 / V4,45, automobiliui žiūrint į vakarus ir visam kėbului liekant darbo
kontūre. Posūkis pačioje gatvėje netikrintas. Žmonių ir kitų važiuojančių
automobilių konfliktai, matomumas, nuolydžiai, sniegas, veidrodėliai, aptarnavimo
ir avarinės tarnybos nesimuliuoti. Kinematinis modelis leidžia sustojus pakeisti
vairo kampą. Tai nėra teisės aktų atitikties, prieinamumo ar sertifikuotos
realaus automobilio trajektorijos patvirtinimas.

## Pakartojimas

Po galutinio kandidato pritaikymo, iš saugyklos šaknies:

```bash
python map_engine/reviews/KL-Z001-benchmark-maneuver-2026-12-08.py \
  --repo . \
  --candidate planas/map.svg \
  --expected-sha256 017cfb82556d6d7ac241020479b3abcd18ac0469cb0b28a07657ea8482a28c80 \
  --report map_engine/reviews/KL-Z001-benchmark-maneuver-2026-12-08.json
```

Scenarijus nekeičia SVG ar registro. Jis rašo tik nurodytą JSON ataskaitą,
patikrina šaltinio hash ir išsaugo savo bei poligonų bibliotekos hash. JSON
pateikia visas 24 trasas, segmentų ilgius, kreivius, galinės ašies pozas ir
tikrinimo rezultatus.

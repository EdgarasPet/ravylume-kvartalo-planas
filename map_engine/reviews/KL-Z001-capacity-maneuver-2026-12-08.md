# KL-Z001 · 14 vietų varianto vidinių manevrų patikra

**Rezultatas: PASS — 14 vietų, 28 įvažiavimo / išvažiavimo trasos.**

Tikrinamas SVG SHA256:
`acf3ae0b131e8ae43fdf0d5c4dc8c00d9f52fd23894ef62e6e82943c09550518`.
Tai konkretaus 2D varianto ir konkretaus automobilio modelio geometrinis
įgyvendinamumo patikrinimas. Teisinės atitikties, realaus automobilio sertifikavimo
ar eismo patogumo balo jis nesuteikia.

## Tikrintas išdėstymas

Vietinė koordinačių sistema: pradžia `(62.759, 271.847)`, posūkis 4,3° pagal
laikrodžio rodyklę, matmenys metrais; U į rytus, V į pietus.

| Grupė | Tikro SVG ribos U / V | Vietos |
|---|---|---:|
| W | U 6,20001–11,20001; V 6,2–21,2 | 6 × 5,0 × 2,5 m |
| E | U 19,2–24,2; V 6,2–21,2 | 6 × 5,0 × 2,5 m |
| N | U 8,2–15,2 ir 15,2–22,2; V 0,7–2,7 | 2 × 7,0 × 2,0 m |

Šiaurinė 0,75 m juosta V −0,05–0,7 laikoma automobiliui draudžiama.
Centrinis koridorius yra apie 8,0 m, šiaurinis — 3,5 m. Atliekų aikštelės
aptarnavimo paviršius baigiasi ties U4,55.

Kiekvienos tikrinamos vietos atveju **visos kitos 13 vietų užblokuotos visu
vietos stačiakampiu**, todėl trasos nesiremia tuščiomis gretimomis vietomis ar
neįprastai mažu gretimu automobiliu. Iš tikro SVG perskaityti ir tikrinami
šaligatviai, aptarnavimo aikštelė, įvažos susiaurinimo zona, bortai, 0,75 m juosta
ir fiksuotas darbo kontūras. Per šias zonas automobilio kūnas nevažiuoja.

## Modelis ir patikros stiprumas

- Automobilio kūnas 4,5 × 1,8 m, be veidrodėlių.
- Ratų bazė 2,7 m; priekinė ir galinė iškyšos po 0,9 m.
- Mažiausias galinės ašies trajektorijos spindulys 4,2 m.
- Kėbulas visose trasose išplečiamas 0,10 m rezervu.
- Papildomas 0,011 m apvalkalas dengia judėjimą tarp mėginių: galinė ašis juda
  ne didesniais kaip 0,01 m žingsniais, o didžiausias apskaičiuotas būtinas
  tarpinio judėjimo apvalkalas yra 0,009559 m. Todėl rezultatas nėra vien
  atskirų pozų tikrinimas.
- Iš viso patikrintos 102 628 pozos. Galutiniai tikrieji kūno stačiakampiai
  telpa savo vietose; saugos rezervas gali patekti į laisvą pravažiavimą.
- Ratų atramoms atskirai tikrinami ratų apvalkalai: 0,6 × 0,2 m, 1,5 m vėžė.
  Priekinių ratų apvalkalai dengia bet kokį vairo kampą. Ratai per atramas
  nekerta. Atramos laikomos žemomis, galinčiomis būti po iškyša; realus jų
  aukštis ir automobilio dugno tarpas dar nepatvirtinti.

## Kokius manevrus rezultatas įrodo

W1–W2 ir E1–E2 pasiekiamos pravažiavus vietą ir vieną kartą įstatant atbulomis.
Jų išvažiavimui naudojamas vienas trijų punktų apsisukimas centriniame
koridoriuje. Į W3–W6 ir E3–E6 įvažiuojama po vieno trijų punktų apsisukimo,
tada nepertraukiamai važiuojama atbulomis ir įstatoma į vietą. Iš W4–W6 ir
E4–E6 išvažiuojama tik pirmyn. W3 ir E3 išvažiavime lieka vienas 0,95 m
atbulinis lygiavimo pataisymas tuščiame centriniame koridoriuje.

Abi N vietos statomos priekiu į vakarus, gatvės link. Atvykstant atliekamas
vienas trijų punktų apsisukimas, paskui viena nepertraukiama atbulinė seka iki
vietos. Iš abiejų vietų išvažiuojama tik pirmyn. Kita N vieta visą laiką laikoma
pilnai užimta. N1 tiesi atbulinė pasiruošimo atkarpa yra 2,26 m; N2 — 9,26 m,
po jos atliekami du sujungti 5 m spindulio parkavimo lankai. Tai nėra pažadas,
kad visas vietas patogu pasiekti tik važiuojant pirmyn.

| Patikra | Rezultatas |
|---|---:|
| Pilni atvykimai | 14 / 14 PASS |
| Pilni išvykimai | 14 / 14 PASS |
| Daugiausia krypties pakeitimų atvykstant | 3 |
| Daugiausia krypties pakeitimų išvykstant | 2 |
| Kontūro, draudžiamų zonų ar kitų vietų kirtimai | 0 |
| Ratų kirtimai per atramas | 0 |

Trasos yra geometriniai įgyvendinamumo pavyzdžiai, ne optimizuotos vairavimo
instrukcijos. Reversavimas vyksta aikštelės viduje, lėtai, po vieną automobilį;
žmonių judėjimas ar kitų važiuojančių automobilių konfliktai nesimuliuoti.

## Praktinės ribos

Atvykimo patikra prasideda vidinėje įvažoje ties galine ašimi U1,6 / V4,0.
Išvykimas baigiasi ties U4,25 / V3,75, automobiliui žiūrint į vakarus ir visam
kūnui dar esant darbo kontūre. Posūkis pačioje gatvėje netikrintas. Taip pat
netikrinti veidrodėliai, didesni automobiliai, atliekų vežėjai, gaisrinė,
nuolydžiai, matomumas, sniegas, tikri įvažiavimo srautai ir prieinamumo
reikalavimai. Kinematinis modelis leidžia sustojus pakeisti vairo kampą.

## Pakartojimas

Po šio kandidato pritaikymo, iš saugyklos šaknies:

```bash
python map_engine/reviews/KL-Z001-capacity-maneuver-2026-12-08.py \
  --repo . \
  --candidate planas/map.svg \
  --expected-sha256 acf3ae0b131e8ae43fdf0d5c4dc8c00d9f52fd23894ef62e6e82943c09550518 \
  --report map_engine/reviews/KL-Z001-capacity-maneuver-2026-12-08.json
```

Scenarijus nekeičia SVG ar registro. Jis rašo tik nurodytą JSON ataskaitą,
patikrina šaltinio hash ir išsaugo savo bei poligonų bibliotekos hash. JSON
pateikia visas 28 trasas, segmentų ilgius, kreivius, galinės ašies pozas ir
tikrinimo rezultatus.

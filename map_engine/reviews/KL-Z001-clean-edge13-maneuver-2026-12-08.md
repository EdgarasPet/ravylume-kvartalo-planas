# KL-Z001 · sutvarkytų kraštų 13 vietų varianto manevrai

**PASS — 13 vietų, 26 pilnos vidinės atvykimo / išvykimo trasos.**

Tikrinamas SVG SHA256:
`b16f5dfe195af88656f65359e05d4e8f30d0a475afdc66c2baf334e4d6d4be17`.
Tai naujo varianto įrodymas; ankstesnio 14 vietų varianto auditas paliktas
atskirai istorijoje. Žemėlapis šio audito metu nekeistas.

## Tikrinama geometrija

Vietinė U/V sistema: pradžia `(62.759, 271.847)`, posūkis 4,3° pagal laikrodžio
rodyklę, matmenys metrais; U į rytus, V į pietus.

| Grupė | Tikro SVG ribos | Vietos |
|---|---|---:|
| W | U4,55–9,55; V6,2–18,7 | 5 × 5,0 × 2,5 m |
| E | U19,2–24,2; V6,2–21,2 | 6 × 5,0 × 2,5 m |
| N | U10,2–17,2 ir 17,2–24,2; V0,7–2,7 | 2 × 7,0 × 2,0 m |

W eilė tiesiogiai priglunda prie atliekų aikštelės aptarnavimo grindinio,
pasibaigiančio ties U4,55. Įvažos iškyša pašalinta. Centrinis koridorius yra
9,65 m pločio. Šiaurinių vietų priekyje palikta 3,5 m pravažiavimo juosta,
o jų kitoje pusėje — automobiliui draudžiama 0,75 m juosta.

Kiekvienos tikrinamos vietos atveju **kitos 12 vietų užimtos visu vietos
stačiakampiu**. Iš tikro SVG perskaityti ir draudžiamomis kliūtimis laikyti:
aptarnavimo aikštelė, šiaurinė saugos juosta, išoriniai takai, W pietinis
praplatinimas, naujas NE tako užbaigimas ir bortų dažo kontūrai. Atskirai
įtrauktas fiksuotas pietvakarių laužtinis bortas ir centrinis pietų bortas,
kurio šiaurinis dažo kraštas siekia V21,05. Visas automobilio apvalkalas
privalo likti tikrame fiksuotame darbo kontūre.

## Modelis ir rezultatas

- Kėbulas: 4,5 × 1,8 m, be veidrodėlių.
- Ratų bazė: 2,7 m; priekinė ir galinė iškyšos po 0,9 m.
- Mažiausias galinės ašies trajektorijos spindulys: 4,2 m.
- Kėbulo rezervas visose trasose: 0,10 m į visas puses.
- Papildomas 0,011 m apvalkalas matematiškai dengia judėjimą tarp mėginių.
  Galinė ašis juda ne didesniais kaip 0,01 m žingsniais; didžiausias būtinas
  tarpinio judėjimo priedas yra 0,009559 m.
- Ratų atramoms atskirai tikrinami 0,6 × 0,2 m ratų apvalkalai, 1,5 m vėžė.
  Priekinių ratų apvalkalai dengia bet kurį vairo kampą. Ratai per atramas
  nekerta. Atramos laikomos žemomis, galinčiomis būti po kėbulo iškyša;
  realus jų aukštis ir automobilio dugno tarpas dar nepatvirtinti.

| Patikra | Rezultatas |
|---|---:|
| Pilni atvykimai | 13 / 13 PASS |
| Pilni išvykimai | 13 / 13 PASS |
| Patikrintos pozos | 96 954 |
| Daugiausia krypties pakeitimų atvykstant | 3 |
| Daugiausia krypties pakeitimų išvykstant | 2 |
| Kontūro, draudžiamų zonų ar kitų vietų kirtimai | 0 |
| Ratų kirtimai per atramas | 0 |

Galutiniai kūno stačiakampiai telpa savo vietose. W vietų galinė ašis yra
ties U5,80, E — U22,95. E6 maršruto pavyzdyje automobilio centras parinktas
5 cm šiauriau vietos vidurio, V19,90 vietoje V19,95: taip išlaikomas visas
saugos ir tęstinio judėjimo apvalkalas ties tikru centriniu pietų bortu.
Vietos matmenys, ženklinimas ir bortas dėl šio manevro nepakeisti.

## Naudojimas ir praktinės ribos

W1–W2 ir E1–E2 pasiekiamos pravažiavus vietą ir įstatant atbulomis. Jų
išvažiavimui naudojamas vienas trijų punktų apsisukimas centriniame koridoriuje.
Žemesnių šoninių vietų atvykimo trasos naudoja vieną trijų punktų apsisukimą,
paskui nepertraukiamą atbulinį įstatymą. W3 ir E3 išvykime yra vienas trumpas
0,95 m atbulinis lygiavimo pataisymas. Iš W4–W5 ir E4–E6 išvažiuojama tik pirmyn.

Abi N vietos naudojamos priekiu į vakarus, gatvės link. Atvykstant atliekamas
vienas trijų punktų apsisukimas ir atbulinis parkavimas; išvykstama tik pirmyn.
Tiesi atbulinė pasiruošimo atkarpa N1 yra 4,26 m, N2 — 11,26 m; po jos seka
du sujungti 5 m spindulio parkavimo lankai. Kita N vieta visą laiką laikoma
pilnai užimta. Tai geometriniai įgyvendinamumo pavyzdžiai, ne optimizuotos
vairavimo instrukcijos ar pažadas, kad visos vietos pasiekiamos vienu judesiu.

Atvykimo patikra prasideda vidinėje įvažoje ties galine ašimi U1,6 / V4,0.
Išvykimas baigiasi ties U4,25 / V3,75, automobiliui žiūrint į vakarus ir visam
kūnui dar esant darbo kontūre. Posūkis gatvėje netikrintas. Taip pat netikrinti
žmonių bei kitų judančių automobilių srautai, matomumas, nuolydžiai, sniegas,
veidrodėliai, didesni automobiliai, atliekų surinkimo ir avarinės tarnybos.
Kinematinis modelis leidžia sustojus pakeisti vairo kampą.

Ši patikra nėra teisės aktų atitikties, prieinamumo ar sertifikuotos realaus
automobilio trajektorijos patvirtinimas. 13 vietų pasirinkimas išlaiko dvi
7 m šiaurines vietas; trumpesnių 6–6,5 m vietų 14 vietų alternatyvoms per
ribotą patikrą nebuvo rastos tinkamos paprastų manevrų sekos. Tai nėra visų
įmanomų 14 vietų schemų matematinio neįmanomumo įrodymas.

## Pakartojimas

Po šio kandidato pritaikymo, iš saugyklos šaknies:

```bash
python map_engine/reviews/KL-Z001-clean-edge13-maneuver-2026-12-08.py \
  --repo . \
  --candidate planas/map.svg \
  --expected-sha256 b16f5dfe195af88656f65359e05d4e8f30d0a475afdc66c2baf334e4d6d4be17 \
  --report map_engine/reviews/KL-Z001-clean-edge13-maneuver-2026-12-08.json
```

Scenarijus nekeičia SVG ar registro. Jis rašo tik nurodytą JSON ataskaitą,
patikrina šaltinio hash ir išsaugo savo bei poligonų bibliotekos hash. JSON
pateikia visas 26 trasas, segmentų ilgius, kreivius, galinės ašies pozas ir
tikrinimo rezultatus.

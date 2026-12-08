# KL-Z001 — vientisi aikštelės kraštai

## Naujas pavedimas

2026-12-08 Edgaras atmetė paskelbto 14 vietų varianto tris konkrečias
detales: tamsią juostą tarp konteinerių grindinio ir parkavimo, trinkelių
iškyšą įvažiavime ir laiptuotą dešinįjį kraštą. Paprašyta šią pačią zoną
sutvarkyti vientisai. Ankstesnis pavedimas užbaigti darbą, paskelbti jį
ir pateikti tikrą ekrano nuotrauką lieka galioti.

Pasirinktas **13 įprastų vietų pasiūlymas: 5 vakaruose, 6 rytuose ir
2 išilginės šiaurėje**. Tai vienu mažiau už atmetamą variantą. Vakarinė
eilė iš tikrųjų perkeliama iki konteinerių grindinio, o ne uždažomas
prie jos likęs pravažiavimas. Įvažiavimo grįsta iškyša ir visi šeši jos
bortų elementai pašalinami. Naujas šiaurės rytų tako užpildas sujungia
šiaurinės eilės galą ir rytinio tako kraštą viena U = 24,20 m linija.

## Dabartinė geometrija

Vietinis rėmas: pradžia `[62.759, 271.847]`, posūkis 4,3°; U į rytus,
V į pietus. Tikslus geometrijos šaltinis yra SVG, ne ši santrauka.

| Dalis | Sprendimas |
| --- | --- |
| Vakarinė eilė | 5 × 2,50 × 5,00 m; U 4,55–9,55, V 6,20–18,70 |
| Rytinė eilė | 6 × 2,50 × 5,00 m; U 19,20–24,20, V 6,20–21,20 |
| Šiaurinė eilė | 2 × 7,00 × 2,00 m; U 10,20–24,20, V 0,70–2,70 |
| Centrinė manevravimo erdvė | 9,65 m tarp statmenų eilių |
| Juosta prie išilginių vietų | 3,50 m tarp V 2,70 ir 6,20 |
| Šiaurinis laisvas pakraštys | 0,75 m, V −0,05–0,70 |
| Konteinerių grindinio galas | U = 4,55 m, tiesiogiai prigludęs prie parkavimo |
| Įvažiavimas | Vientisa pravažiavimo danga, be buvusios iškyšos ir jos bortų |
| Dešinysis kraštas | Viena U = 24,20 m linija, be buvusio plataus pravažiavimo iškirpimo |
| Vakarinės eilės pietinis galas | Sujungtas su esamu taku; iki seno vejos borto dažo lieka apie 1,47 m |

Ankstesnis 3,50 m vidinės įvažos susiaurinimo teiginys nebegalioja.
3,50 m čia aprašo tik šiaurinę manevravimo juostą. Abiejų statmenų eilių
šiauriniai galai sulygiuoti. Konteineriai naudojami iš gatvės pusės;
už jų nebekuriamas atskiras tamsus koridorius.

Šiaurės rytų tako užpildas apribotas ta pačia darbo riba ir 0,156 m
atstumu nuo tikro techninio pastato pietinio stogo krašto. Tai išsaugo
esamą konservatyviai vertinamą stogo apvadą. Pastatas neperdažomas,
zonos apsaugos ir skaitinė tolerancija nekeičiamos.

## Kodėl pasirinkta 13 vietų

Priglaudus vakarines vietas prie konteinerių, šešių vietų eilė ties
ankstesniu pietiniu galu kirstų esamą vejos bortą. Pastūmus ją į šiaurę
ir išlaikius laisvą pietinio galo pakraštį, suspaudžiama įvažos geometrija.
Patikrintos ribotos alternatyvos su trumpesnėmis viršutinėmis vietomis
nepateikė tinkamo visų vietų manevro. Todėl papildoma vieta nepaliekama
vien dėl skaičiaus. Tai nėra įrodymas, kad jokia kita 14 vietų schema
šioje teritorijoje matematiškai neįmanoma.

Kraštinių vietų laisvas pakraštys vertinamas pagal
[STR 2.06.04:2014 aktualios redakcijos 31 lentelę](https://e-tar.lt/rs/actualedition/TAR.4DB4BDB4B44C/AauRyLmbZG/).
Šiame variante bent 0,60 m rezervas paliekamas darbo kontūro viduje;
nepasikliaujama prielaida, kad galima naudoti veją už jo ar ignoruoti bortą.

## Išsaugojimas ir patikros

Pradinio, vartotojo atmesto 14 vietų SVG SHA-256:
`acf3ae0b131e8ae43fdf0d5c4dc8c00d9f52fd23894ef62e6e82943c09550518`.
Pasirinkto 13 vietų kandidato SHA-256:
`b16f5dfe195af88656f65359e05d4e8f30d0a475afdc66c2baf334e4d6d4be17`.

Darbo kontūras, 28 saugomos nuorodos, penkios išorinės jungtys, pastatai,
gatvė, išoriniai takai ir visi šeši konteineriai saugomi. Senas vidinio
tako pagrindas lieka tiksliai nepajudintas ir neperdažytas; nauja danga
dedama tik darbo kontūre. Ankstesnių variantų peržiūros ir įrodymai
paliekami kaip istorija, jų skaičiai naujam rezultatui neperrašomi.

Konkretūs išsaugojimo rezultatai ir ribos pateikti
[atskiroje šio varianto peržiūroje](KL-Z001-clean-edges-preservation-2026-12-08.json).
Manevrų modelis tikrina vieno aprašyto lengvojo automobilio atvykimą ir
išvykimą prie visų 13 vietų, kitas vietas laikant užimtomis. Jis nevertina
visų transporto priemonių, sunkvežimių, gaisrinės ar realaus reljefo.
Manevrų rezultatas — **26 iš 26 trasų PASS**; modelio kūnas 4,50 × 1,80 m,
0,10 m saugos rezervas. Kai kurioms vietoms reikia atbulinio važiavimo ir
pasitaisymo; daugiausia trys krypties pakeitimai atvykstant ir du išvykstant.
Detalės ir atkuriamas scenarijus pateikti
[manevrų apraše](KL-Z001-clean-edge13-maneuver-2026-12-08.md).

Pritaikymo įvykis: `event-20261208T082703Z-ab897e2c8da1464f`.
Po pritaikymo praėjo 153 Python testai, 15 peržiūros testų grupių,
originalo bei zonų patikros ir publikavimo surinkimas. Originalo hash
sutampa su peržiūrėtu kandidatu. Publikavimo ir tikros naršyklės ekrano
nuotraukos duomenys įrašomi į `map_engine/work.json`.

## Neuždaryti realios vietos klausimai

Tai sąlyginis 2D projektinis pasiūlymas. Prieinamų vietų poreikis ir teisinga
vieta visame objekte lieka neišspręsti; vidinio kiemo paskirtis nesuteikia
automatinės išimties. Taip pat dar nepatvirtinti darbo kontūro ir sklypų
santykis, oficialus adresas, gatvės pusės pėsčiųjų sauga, konteinerių
aptarnavimas, gaisrinės prieiga, aukščiai, nuolydžiai ir tinklai.

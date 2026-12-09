# Nepriklausomas galutinis F priėmimas

**Sprendimas: priimta, 9/10 sutarta F apimtimi.** Peržiūrėta visa iš anksto nustatyta transporto jungčių sistema turimo kvartalo ribose: tikros pagrindinės įvažos, A/B jungtys ir aklini galai, šiaurinės eilės, vidinis vakarų akligatvis, atskira vakarų įvaža, krovos bei konteinerių prieigos ir tikri šaltinio krašte besitęsiantys keliai. Balas netaikomas visam kvartalui ar kasdienio vairavimo patogumui.

Kanoninis SVG: `c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0`. Nepriklausomas [galutinis replay](final64-independent-replay.json) ir [apribojimų auditas](recorded-constraint-audit.json) siejami su tuo pačiu SVG, originaliu tinklu ir modeliais. 64 iš 64 trasų ir 57 iš 57 tikslių jungčių patikrintos 695 108 pilno transporto apvalkalo padėtimis. Nėra išėjimo už leistino ploto, praleistų reikalaujamų trasų ar atbulinės srities pažeidimų.

## Kodėl priėmimas pagrįstas

Pradžioje buvusios esminės klaidos pašalintos konkrečiai. Vienas nupieštas krovos konteineris pakeistas dviejų šaltinyje matomų konstrukcijų interpretacija su konservatyviais modelio apvalkalais. Klaidingas vakarų įvažos borto vaizdas pataisytas ribotu šaltinio dangos atkūrimu, išsaugant originalių objektų ir saugomų zonų geometriją. Šiaurinė automobilinė įvaža modelyje atkurta tik tiksliame šaltiniais paremtame kirtime per dviračių / pėsčiųjų juostą.

Atšaukta klaidinga visos šiaurinės ir pietinės dalies nesujungimo išvada. Tikras vidinis vakarų akligatvis nebuvo paverstas keliu per laiptus; atskirai patvirtinta išorinė įstrižoji pravaža į pietinę gatvę. LCV ir RIGID pasiekia aptarnavimo vietas iš abiejų tikrų įvažų. Bendri išvažiavimai galioja tik sutampant tiksliai pasiektai aptarnavimo padėčiai. Pietinis šaltinio kraštas nėra vaizduojamas kaip fizinis akligatvis.

Senos trasos, kurios šimtus metrų važiavo atbulomis ir pasiekdavo Liepojos gatvę neteisinga pavara, atmestos. Dabartinės trasos turi tikrą pirmyn išvažiuojantį gatvės segmentą ir vietinį viso kėbulo atbulinio manevro apribojimą. Eismo juostos poligonas ir keturios centrinės linijos figūros vykdomos realiame laisvo ploto skaičiavime. 27 reikalaujami įvažų / išvažų portalai ir 60 sudėtinių trasų ribų sutikrinti su nepriklausomai integruotomis padėtimis. Maršrutų pavadinimai nebuvo laikomi įvažos įrodymu.

A-W4 pagerinimas gautas ne mažinant automobilį ar atsargą: bendras kelias sutrumpėjo nuo 50,89 iki 40,01 m, bendras atbulinis kelias nuo 38,26 iki 23,30 m, ilgiausia atbulinė atkarpa iki 21,98 m, vairo pakeitimų sustojimai nuo 51 iki 11. Galutinė vieta liko ta pati. Visos 13 A padėčių telpa savo tikslinėse parkavimo dangose; A1 užvažiavimas ant prieinamumo rezervo nebuvo panaudotas kaip parkavimo vietos pakaitalas.

Nepriklausomai apžiūrėti viso tinklo bei FRONT_E, WEST_INNER, CAR krovos išvažiavimo, LCV/RIGID atbulinio krovos privažiavimo, šiaurinės įvažos ir A-W4 vaizdai. Juose matomos jungtys atitinka šaltinio dangų logiką; išlaikyti laiptai, sienelės, želdiniai ir užimtų vietų kliūtys. Atskiro esminio neužbaigto F mazgo nepastebėta.

## Praktinės manevrų ribos

| Manevras | Bendras kelias | Atbulomis iš viso / ilgiausia atkarpa | Krypties pakeitimai | Praktinė išvada |
| --- | ---: | ---: | ---: | --- |
| Priekinės eilės rytinis galas | 144,63 m | 5,72 / 3,08 m | 6 | Vietinis kelių judesių apsisukimas užimtoje aikštelėje. Reikalauja lėto manevravimo; nėra vieno tolygaus lanko. |
| Vidinis vakarų akligatvis | 150,67 m | 18,03 / 11,00 m | 4 | Apsisukama tikrame pravažiavime, nesiremiant pėsčiųjų / laiptų mazgu pietuose. |
| CAR krovos išvažiavimas | 279,38 m | 28,59 / 28,59 m | 2 | Ilgas vietinis atbulinis išvažiavimas iš krovos kiemo iki vietinės gatvės; toliau pirmyn. 279,38 m apima visą maršrutą iki galutinio gatvės taško. |
| LCV krovos privažiavimas iš pietų | 136,26 m | 25,42 / 25,42 m | 1 | Atbulomis statomas galas į šiaurinę krovos prieigą, kabina į pietus; išvykstama pirmyn. |
| RIGID krovos privažiavimas iš pietų | 137,07 m | 25,70 / 25,70 m | 1 | Tas pats šaltinio kryptį atitinkantis aptarnavimo principas su didesniu modeliu. |
| A-W4 atvykimas | 40,01 m | 23,30 / 21,98 m | 3 | Viršutiniame pravažiavime pasiruošiama ir vietiškai atbulomis pasiekiama paskutinė vieta. |

FRONT_E visoje 144,63 m trasoje yra 39 kreivumo pakeitimų sustojimai, WEST_INNER – 43, CAR krovos išvažiavime – 52. Tai diskretūs kinematiniai liudijimai, kuriuose leidžiama sustojus pasukti vairą; jie nėra parengti kaip tolygūs vairavimo scenarijai. Šie skaičiai sąmoningai išsaugoti ir neslepiami vien geometriniu PASS.

Vietiniai atbuliniai manevrai turi vykti esant laisvam jų apvalkalo plotui. Kelių punktų apsisukimas nėra įrodymas, kad paprastesnis manevras neįmanomas; pateiktos trasos liudija egzistuojantį sprendinį, o ne optimalumą. Ilgas CAR atbulinis išvažiavimas į vietinę gatvę yra reikšmingas naudojimo apribojimas, kurį būtina įvertinti prieš tikrą eksploatavimo sprendimą. F uždavinys – patikrinti konkrečių modelių pravažiavimą su užimtomis vietomis – įvykdytas; sklandaus gyvo eismo ar vairavimo komforto įvertinimas tuo nepakeičiamas.

## Likusios aiškios prielaidos

LCV ir RIGID tikrinami su pilno ilgio konservatyviu veidrodžių stačiakampiu. RIGID 2,80 m plotis ir mažiausi galinės ašies spinduliai yra modelinės prielaidos. CAR išlaiko ankstesnį 4,50 × 1,80 m modelį be papildomų veidrodžių. Gamintojo specifikacijų ir prielaidų skirtumai pateikti `vehicle-dimensions.json` bei `vehicle-primary-sources.json`.

Konteinerių 0,25 m projekcijos priedas yra jautrumo atsarga apytikrei 3D nuotraukos projekcijai, ne išmatuotos paklaidos pasiskirstymas. Modelis patvirtina privažiavimą ir sustojimą, bet ne konkretaus atliekų vežėjo krano, kėlimo sijos ar atraminių kojų darbą. Aukščiai, dangų laikomoji galia, durų atidarymas, pėsčiųjų konfliktų valdymas, eismo pirmumas ir kelionė už turimo šaltinio krašto netikrinti.

Šios ribos buvo deklaruotos transporto modelių ir F patikros apimtyje; jos nenaudotos po rezultato sumažinti reikalaujamų jungčių skaičių. **9/10 yra subjektyvus visos sutartos F pataisos ir patikros kokybės įvertinimas. Visam kvartalui balas neskiriamas.**

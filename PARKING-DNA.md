# RAVYLUME aikštelių etalonas

Pirmas objektas: mažasis kiemas, Liepojos g. 10. Projektas aplink atlaso kontūrą, ne statybos brėžinys ar eismo normų patikra.

| Kas bendra | Kas atkeliauja iš vietos |
| --- | --- |
| Pilka pravažiavimo ir vietų danga, balti dažai, vienodi vejos bei bortelio atspalviai | Tikras aikštelės, vejos, takų ir įvažos kontūras |
| Vieta projektuojama 2,50 × 5,00 m, dažai 0,10 m | Eilių kryptis, atramos linijos, vietų skaičius, kliūtys |
| Tarp eilių bent 7 m šiame šablone; patikra atmeta per siaurą variantą | Manevravimo poreikis, konteinerių vieta ir rezervas |
| „Matmenys“ rodo projektinius pločius | Datuoti atlaso ar ortofotografijos duomenys atskirai nuo pasiūlymo |

## Kitas objektas
1. Iš atlaso užfiksuoti LKS-94 kontūrą, įvažos sujungimo taškus, želdynus ir kliūtis. Žymėti, kas nematuota.
2. Apibrėžti vietinę ašį ir objektui sukurti profilį analogišką `SMALL_COURT`: pasukimas, abiejų eilių užpakalinės briaunos, pradžia, vietų skaičiai ir pasirinktinė įvaža bei aptarnavimo rezervas. Šablonas automatiškai braižo, bet pats neparenka skaičiaus ar kontūro.
3. Naudoti `parkingLayout(profile)`, išlaikyti atlaso variantą atskiru sluoksniu. Pridėti vietos testą: dangos ir linijos telpa, neįlenda į veją ar aptarnavimo zoną, laisva manevravimo juosta.
4. Prieš skelbiant patikrinti 2D planą naršyklėje. Jei perkeliama į 3D arba statoma realybėje, tikrinti aukščius, sukimąsi ir prieinamumą atskirai.

`node tests/parking-dna.test.cjs` patikrina mažąjį kiemą, nepriklausomą pasuktą profilį ir atmetamą per siaurą profilį.

## Įvažos ir manevro patikra
V69 rodo skirtingą trinkelių klojimo kryptį vietose ir pravažiavime. Šviesios juostos yra lygūs paviršių sujungimai. Pietinis sujungimas yra esamo įstrižo tako gale, ne naujas takas per aikštelę. Konteinerių salos bortelis eina tik gatvės ir pietiniu kraštu; prieiga nuo aikštelės lieka atvira.

Paspaudus „Matmenys“, punktyru rodoma **4,60 × 1,85 m** automobilio trajektorija iš gatvės per įvažą į aikštelės vidurį. Testas tikrina 301 padėtį pagal 2D kelią, kontūrą, stovėjimo eiles ir aptarnavimo salą. Tai nėra didesnių transporto priemonių, 3D nuolydžio ar visų parkavimo manevrų patvirtinimas.

## V70: projektuojama, ne kopijuojama
Mažojo kiemo projektas yra **24,00 × 24,00 m**, su dviem vienodomis **6 + 6** eilėmis, 7,20 m juosta manevrui, 3,80 m įvaža ir šešiais vienodo žingsnio konteineriais. Želdynų kraštai, salos borteliai, dangų siūlės ir ženklinimas išvedami ta pačia vietine ašimi. Pietinis 2,28 m platus dangos sujungimas jungiasi prie esamo įstrižo tako. Sena projekcija ir automobiliai saugomi peržiūrai; naujoji geometrija išsaugoma kaip projektuojami poligonai, ne kaip pakoreguotas atlasas.

Testas tikrina keturias 24 m kraštines ir statmenumą, naują planą prieš gretimų pastatų kontūrus, konteinerių salos ribas, vienodą konteinerių žingsnį bei 301 automobilio padėtį nuo gatvės. Tai 2D projektas žaidimui, ne 3D ar statybinė patikra.

## V71: kontūras yra riba
V70 kvadratas paliktas tik kaip ankstesnio sprendimo testas: jis netelpa į atsektą kiemo dangą. Nauja versija nekeičia dešiniojo želdyno, jo šaligatvių ar pietinio tako. Vietų geometriją šablonas pirmiausia bando sutalpinti į esamą kontūrą: išlaiko ašį, vietų matmenis ir tarpą, o prireikus patraukia eiles nuo krašto nedideliu žingsniu. Jei netelpa, projektas atmetamas, o ne pakeičiama veja. Naršyklėje pasiūlymas dar ir apribotas esamos dangos kontūru; visi jo paviršiai reaguoja į „Mano linijų“ ryškumą kaip įprasti brėžiniai.

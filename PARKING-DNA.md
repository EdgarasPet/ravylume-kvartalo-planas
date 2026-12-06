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

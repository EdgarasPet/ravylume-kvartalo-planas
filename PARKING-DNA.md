> **Istorinis dokumentas.** Toliau dirbama per [Map Engine](map_engine/WORKFLOW.md). Galiojančios taisyklės yra [DESIGN-DNA](map_engine/DESIGN-DNA.md), aktyvi užduotis — [work.json](map_engine/work.json). Šio failo ankstesni variantai nėra naujo brėžinio instrukcijos.

# RAVYLUME aikštelių etalonas

Pirmas objektas: mažasis kiemas, Liepojos g. 10. Projektas aplink atlaso kontūrą, ne statybos brėžinys ar eismo normų patikra.

## Galiojantis mažojo kiemo profilis

| Matmuo | Taikymas plane |
| --- | --- |
| 5 vakarinės ir 6 rytinės vietos | 11 projektuojamų vietų esamos dangos ribose |
| 2,50 × 5,00 m | Vienos vietos projektinis plotis ir gylis |
| 8,38 m | Šio kiemo tarpas tarp eilių. Bendrojo šablono mažiausia vertė yra 7,00 m |
| 0,12 m | Šio kiemo ženklinimo plotis. Bendrojo šablono numatytoji vertė yra 0,10 m |
| 4,60 × 1,85 m | Manevro teste naudojamo automobilio gabaritai |

Įgyvendinimą apibrėžia `SMALL_COURT`, apdailą – `COURT_FINISH`, bendrąsias reikšmes – `PARKING_DNA`. Ankstesnė 24 × 24 m schema saugoma regresijos patikrai. Kito kiemo eilių skaičius ir ašis nustatomi pagal tos vietos matavimus.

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

## V72: Kretingos g. kiemo etalonas pagal šaltinius

| Vieta | Ką pavyko atskirti |
| --- | --- |
| Liepojos g. 2T, į šiaurę nuo mažosios aikštelės | [Savivaldybės adresų sluoksnio](https://maps.klaipeda.lt/arcgis/rest/services/Adresai/MapServer/0) taškas yra prie techninio pastato, ne prie durų. Naudota ankstesnė `081E37ED_06` fasado žyma; brūkšnys lygiuotas ties esama siena. Angos plotis scheminis. |
| Tarp vejos ir techninio pastato | Vietiniame atlase matoma kieta danga. Buvęs ištisas vejos poligonas padalintas pagal matomą perėjimą, išlaikant visą išorinį kontūrą; vidinė riba apytikslė. |
| Kretingos g. 51, rytinis daugiabutis | Adresas sutampa su savivaldybės adresų tašku ir minimas [Liepojos g. 10 projektiniuose pasiūlymuose](https://www.klaipeda.lt/data/public/uploads/2022/07/projektiniai-pasiulymai-1-1.pdf#page=14). Esamas takas palei kiemo fasadą bei kita pastato pusė išlaikyti. Projektiniai pasiūlymai nėra šio namo įėjimų inventorizacija. |
| Kretingos g. 49, į pietryčius | Savivaldybės adresų sluoksnio taškas; taško neprilyginame laiptinės durims. |
| Laiptinių durys, požeminė jungtis ar arka | Rasti šaltiniai nepatvirtino tikslios vietos, abiejų galų ar lygio. Nieko neįrašyta kaip tikras praėjimas; tikrinti fasadų nuotrauka ar pirmo aukšto / rūsio planu. |

Bendra taisyklė kitam kiemui: identifikuoti pastatą adreso tašku, taką lyginti su antžemine danga, o durų ženklą dėti ant fasado tik turint atskirą angos šaltinį. Adreso taškas, stogo kontūras ir šešėlis nėra durų arba tunelio įrodymas. Ploną stogo krašto akcentą piešiame tik poligono viduje: jis nėra nauja konstrukcija. Aikštelės 11 vietų liko savo matmenų; nuskaitymui iš toliau sustiprintas dangų kontrastas ir ženklinimas. Balai už 3D geometriją arba žaidėjo maršrutą šioje 2D patikroje neskiriami.

### Kretingos g. 49 fasado šaltinis

[Klaipėdos modernizavimo ataskaitos 6 puslapyje](https://www.klaipeda.lt/data/public/uploads/2021/12/modernizavimasataskaita2021.pdf#page=6) yra dvi namo nuotraukos. Stambesniame kadre matyti durys po žemu stogeliu fasado įduboje. Tai tinka kaip architektūrinis etalonas (vertikalios rausvų plytų juostos, pilkos horizontalios plokštumos, žemas tiesus stogelis), bet nuotraukoje nėra patikimos atramos tiksliam durų taškui perkelti. Šešėliuota anga kitame kadre savaime neįrodo skersinio praėjimo ar požeminio tunelio. [APVA dokumente](https://modernizuok.apva.lt/doclib/qzs3tseygguz7y94agvtexpksu95bktd#page=5) nurodytas projektuotojas „Progresyvūs projektai“ – konkretus raktas ieškoti pirmo aukšto brėžinio. Žemėlapio geometrija dėl šio šaltinio nekeista.

# COURTYARD-DNA — siūlomas kiemų projektavimo standartas

**Statusas: siūlomas projektavimo standartas.** Aktualus KL-Z001 pavyzdys —
pagrindiniame SVG įgyvendinta **13 vietų schema: 4 įprastos vakaruose,
8 rytuose ir viena A tipo rezervacija**. Šis dokumentas saugo darbo
principus; jis nesuteikia 9/10 balo ir nėra statybos, prieinamumo ar teisės
aktų atitikties patvirtinimas. Dabartinio rezultato įrodymai ir sąlygos
pateikiami [13 vietų peržiūroje](../reviews/KL-Z001-concept13-2026-12-08.md),
o galiojantys parametrai — [DESIGN-DNA.md](../DESIGN-DNA.md).
[12 vietų dangų kontūro variantas](../reviews/KL-Z001-user-contour-2026-12-08.md)
pagal naudotojo `5195.jpg` žymas ir
[ankstesnis 12 vietų etalono variantas](../reviews/KL-Z001-benchmark-2026-12-08.md)
lieka istoriniai palyginimai.

## Bendras pagrindas

Kiekvienas kiemas turi savo tikrą darbo kontūrą, išsaugomas atramas ir
jungtis. Brėžinio geometrijos šaltinis yra `planas/map.svg`; registras
aprašo paskirtį, nuorodas ir sprendimų pagrindą. Bbox nėra darbo riba.
Aplinkinių pastatų, gatvių ar saugomų takų nekeisti vien dėl to, kad taip
lengviau sutalpinti pasirinktą vietų skaičių. Nežinomą kadastrinę ar realios
dangos ribą palikti aiškiai nepatvirtintą.

Naudoti tris bendras esamo projekto dangas. Jų raštai tęsiami tomis pačiomis
pasaulio koordinatėmis; viename kieme nekuriami atsitiktiniai artimų spalvų
ar skirtingo mastelio pakaitalai.

| Paskirtis | SVG medžiaga |
| --- | --- |
| Automobilio stovėjimo paviršius | `court-bond` |
| Važiavimo ir manevravimo paviršius | `court-weave` |
| Takai, reikalinga prieiga ir išlipimo grindinys | `walkway-bond` |

Medžiaga padeda perskaityti paskirtį. Ji pati neįrodo tako saugumo, leidžiamo
judėjimo, reikiamo pločio ar fizinio dangos lygumo. Esami išoriniai želdynai
ir jų medžiagos nuo šios trijų kietų dangų paletės nepriklauso.

## Kompozicija ir funkcija

1. **Sulyginti prasmingas briaunas.** Vienodo vaidmens eilių žingsnis, viršus
   ir apačia turi sutapti, kai tai leidžia kontūras. Atviras kraštas turi
   baigtis ties tikra jungtimi ar apgalvota dangos riba. Poslinkis priimtinas
   tik turint funkcinę priežastį, kurios negalima išspręsti paprasčiau.
2. **Kiekvienam likučiui skirti paskirtį.** Nenaudojamos siauros asfalto
   juostos, atskiri grindinio lopiniai ir tarpai iki esamų bortų užbaigiami
   pagal tikrą geometriją. Jų nenaikinti uždažant saugomą kraštą arba
   užstatant reikalingą laisvą pakraštį.
3. **Atskirai tikrinti tris plotus.** Automobilio vieta, durų atidarymo ar
   išlipimo pakraštys ir manevro apvalkalas turi atskirus matmenis bei
   įrodymus. Bendra lygi danga galima, bet stovintis automobilis ar bortas
   negali panaikinti deklaruojamo laisvo ploto.
4. **Grįsti tik reikalingą prieigą.** Grindinys turi vesti į tikrą taką,
   įėjimą, konteinerių naudojimo pusę ar kitą apibrėžtą tikslą. Vengti plačių
   tuščių plotų, kurių vienintelė paskirtis — užpildyti piešinį. Perteklius
   netampa prasmingas vien pakeitus jo spalvą. Nauja sala ar dekoratyvus
   bortas nėra numatytasis likutinio ploto sprendimas.
5. **Tikrinant jungtis žiūrėti toliau už jų ID.** Nepajudintas tako galas
   gali atsiremti į naują stovintį automobilį. Vertinti visą tęsinį, jo
   siauriausią vietą ir realius vartotojus. Durų pakraštys nepervadinamas
   pilnaverčiu pėsčiųjų taku, o maža laisva juosta — važiavimo juosta.
6. **Palikti praktinę atsargą.** Reikalaujamas laisvas pakraštys ir atsarga
   iki tikro borto yra atskiri dydžiai. Nesiremti vos kelių centimetrų
   likučiu, kai nedidelis vietų žingsnio pakeitimas suteikia aiškų rezervą
   neprarandant vietos. Matuoti iki artimiausios faktinės kliūties briaunos;
   matematiniam kontūrui pritaikyta tolerancija nėra statybos atsarga.

## Patikra prieš kokybės balą

Prieš skiriant balą reikia konkretaus kandidato, jo kontrolinės sumos ir
įrodymų, kad darbo riba, saugomos atramos bei jungtys išliko, o vietų
skaičius ir matmenys atitinka tikrą SVG. Prieš ir po vaizdai lyginami vienodu
masteliu, įskaitant briaunas prie konteinerių, šiaurines vietas ir pietinius
eilių galus.

Manevro patikra turi rodyti pasirinktų realistiškų transporto modelių
įvažiavimą, parkavimą ir išvažiavimą, kai kitos vietos užimtos. Tikrinamas
kėbulo ir ratų apvalkalas, saugomi bortai, persijungimai tarp judėjimo
krypčių ir ribotos vietos. Vien laisvas stačiakampis ar graži trajektorijos
ašis nėra manevro įrodymas. Modelio dydžiai, prielaidos ir nepatikrinti
transporto tipai įrašomi peržiūroje.

Kokybės vertinimas turi paaiškinti kompoziciją, vietų patogumą, manevrus,
jungčių veikimą ir likutinės erdvės paskirtį. 9/10 yra tikrinamas tikslas;
baigtas piešinys ar iš anksto pasirinktas vietų skaičius tokio balo
nesuteikia. Vietoje nepatvirtinti aukščiai, nuolydžiai, prieinamumas,
gaisrinė prieiga ir aptarnavimas lieka atvirais klausimais. Projektinio
vaizdo įvertinimas neturi būti pateikiamas kaip jų patvirtinimas.

## Aktualūs KL-Z001 piloto parametrai — 13 vietų

2026-12-08 pagal naudotojo pateiktą konkrečią koncepciją pritaikytas
4 + 8 + A išdėstymas. Vietinis rėmas prasideda `[62.759, 271.847]`, jo
posūkis 4,3°; U didėja į rytus, V į pietus. Tikslūs kontūrai skaitomi iš
`planas/map.svg`, o ne atkuriami vien iš šios parametrų lentelės.

| Pasirinktas parametras | Dabartinis projektinis sprendinys |
| --- | --- |
| Vietų išdėstymas | 4 įprastos vakaruose + 8 rytuose + 1 A rezervacija = 13 |
| Įprastos statmenos vietos | 5,10 m gylis × 2,50 m plotis; iš viso 12 |
| Vakarinė įprastų vietų eilė | U8,00–13,10; V10,05–20,05 |
| Rytinė įprastų vietų eilė | U19,10–24,20; V0,05–20,05 |
| Centrinis pravažiavimas | U13,10–19,10; 6,00 m |
| A automobilio dalis | U7,90–13,10; V6,60–10,00; 5,20 × 3,40 m |
| Visas A rezervas | U4,90–13,10; V5,10–10,00; 8,20 × 4,90 m |
| A išlipimo erdvė | Šoninė 1,50 m, galinė 3,00 m; galinė dalijasi erdve su pėsčiųjų maršrutu |
| Vakarinis takas už įprastų vietų | U6,05–7,85; 1,80 m |
| Rytinis takas už galinio borto | U24,35–26,15; V0,00–20,20; 1,80 m |
| Galiniai bortai | Vakaruose U7,85–8,00, rytuose U24,20–24,35; už automobilio stačiakampių |
| Pietinis vietų kraštas | V20,05; 0,15 m bortas iki V20,20, toliau veja ir konkrečios takų jungtys |
| Vietų ženklinimas | 0,12 m tarpusavio skirtukai; be papildomų baltų galinių linijų ir ratų ribotuvų |
| Šiaurinės lygiagrečios vietos | Pašalintos; dvi papildomos įprastos vietos yra rytinės eilės tęsinyje po techniniu pastatu |

Vakarinis takas jungia saugomą šiaurinę prieigą, A galinį rezervą,
keturių vietų eilę ir seną pietinį įstrižą taką. Ties įvaža jo danga
tęstinė; vien ši danga nepatvirtina pėsčiųjų prioriteto ar aukščių.
K48 vakarinis 1,80 m takas prie aikštelės kampo pereina į tiesią
įstrižainę iki esamo pietinio išėjimo. Abu kraštai tęsiasi viena kryptimi
per V23 ribą. Anga palei kontūrą yra 2,220 m. Skersai tako tarp bortų
ašių yra 1,453 m, tarp vidinių kraštų apie 1,303 m. Tai projektinė jungtis.

Rytinis takas atkuria laisvą šiaurės rytų ir vidurinės rytinės jungčių
tęsinį už parkavimo vietų. Jo pietinis posūkis jungiasi su matomu išoriniu
taku virš saugomo `e851…` borto, nekirsdamas jo dažo apvalkalo. Ankstesnio
12 vietų varianto nepatvirtintas vidinis rytinių jungčių tęsinys nėra dabartinės
schemos sąlyga. Per 13 vietų perkėlimą išsaugoti šeši konteineriai ir jų
platforma, keturi projektiniai medžiai, pastatai, pagrindinė gatvė, visos
24 to etapo saugomos atramos ir penkių deklaruotų jungčių geometrija.

13 vietų varianto `zone-kl-z001-13-space-walk-envelope-20261208` redagavimo
apvalkalas apima 597,022184427 m². Prie ankstesnio darbo apvalkalo pridėta
9,191101600 m² konkretaus rytinio pėsčiųjų tako dažo. Pirminė zona,
ankstesnis bortų redagavimo apvalkalas ir deklaruotas fizinės aikštelės
kontūras išlieka; tai nėra parkavimo arba kadastrinės teritorijos plėtra.
Aprėpties ir saugomų elementų įrodymai pateikti
[aprėpties audite](../reviews/KL-Z001-concept13-scope-2026-12-08.json) ir
[išsaugojimo patikroje](../reviews/KL-Z001-concept13-preservation-2026-12-08.json).

Atskiras šios koncepcijos modelis patikrino 26 atvykimo ir išvykimo
maršrutus vienam 4,50 × 1,80 m kėbului su 0,10 m rezervu, laikant kitas
vietas užimtomis. Kai kuriuose atvykimuose reikia trijų krypties pakeitimų.
Modelis prasideda aikštelės viduje: posūkis iš gatvės, mikroautobusai ir
aptarnavimo transportas nepatikrinti. Jo taikymo ribos aprašytos dabartinėje
peržiūroje. A rezervacijos poreikis visame objekte, tinkama vieta prie
aptarnaujamo įėjimo ir visas prieinamas maršrutas taip pat nepatvirtinti.
Ankstesnių variantų manevrai, plotai ir kokybės balai čia automatiškai
neperkeliami.

## A etapas — platesnė mažojo kiemo aplinka

2026-12-08 pagrindiniame SVG pritaikyti keturi šiauriniai želdynai,
viengubi jų bortai, vietinės techninio pastato prieigos sandūros ir trys
siūlomi medžiai. Esamas 4 + 8 + A parkavimas ir jo parametrai išsaugoti.
Naudojami esami vejos, takų ir medžių vaizdavimo aprašai; nauja bendra
medžiagų paletė nekuriama. **A etapas paskelbtas; vieši SVG baitai ir gyvas Chrome vaizdas patikrinti.**

Aktualus darbo apvalkalas
`zone-kl-z001-stage-a-edit-envelope-20261208` apima
765,1513469744325 m²; prie ankstesnės aprėpties pridėta
168,1291625472428 m². Senos ribos išsaugotos. Keturios 0,02 m techninės
kontūro jungtys reikalingos redagavimo aprėpčiai sujungti; jos nėra
fiziniai takai ir nekuria naujos dangos. Šis padidėjimas nereiškia
parkavimo arba kadastrinės teritorijos plėtros.

`d140…` pirmos pietinės borto atkarpos geometrija ir dažymas išsaugoti.
Antroje atkarpoje pakeista tik pabaiga iki antrojo želdyno krašto.
Po pritaikymo viso d140 objekto apsauga atkurta. Galutinai saugomos
26 atramos — ankstesnės 24 ir du pirmos atkarpos dažymo elementai — bei
dviejų pastatų užimami plotai. Šešios privalomos politikos ir penkios
deklaruotos jungtys išliko.

Etapo rezultatas ir priėmimo būsena pateikiami
[A etapo peržiūroje](../reviews/KL-Z001-stage-a-surroundings-2026-12-08.md),
[aprėpties audite](../reviews/KL-Z001-stage-a-scope-2026-12-08.json) ir
[išsaugojimo patikroje](../reviews/KL-Z001-stage-a-preservation-2026-12-08.json).
Pritaikymas originale nėra viešo paskelbimo patvirtinimas; tikrą patikrų
ir paskelbimo būseną registruoja `work.json`.

## Istorinis 12 vietų variantas pagal naudotojo dangų žymas

Toliau išsaugoti ankstesnio 5 + 5 + 2 varianto parametrai ir jo priėmimo
sąlygos. Jie aprašo to etapo sprendimą, o ne dabartinį 4 + 8 + A išdėstymą.

| Pasirinktas parametras | Istorinis 12 vietų pasiūlymas |
| --- | --- |
| Vietų išdėstymas | 5 vakaruose + 5 rytuose + 2 šiaurėje = 12 |
| Statmenos vietos | 6,50 m gylis × 2,50 m plotis |
| Išilginės vietos | 8,90 m ilgis × 2,60 m plotis |
| Centrinė manevravimo erdvė | 8,45 m |
| Juosta prie šiaurinių vietų | 3,50 m |
| Šiaurinis laisvas pakraštys | 0,75 m, bendros `court-weave` dangos |
| Kraštinių statmenų vietų išlipimo pakraštis | 0,60 m, tikrinamas pagal kliūčių kraštus |
| Šoninių eilių pradžia ir pabaiga | Vietinio rėmo V = 6,80–19,30 m |
| Pagrindinės aikštelės pietinis kraštas | V = 20,20 m; toliau atkuriama veja |
| Rytinis eilės kraštas | U = 26,00 m, įtraukiant naudotojo pažymėtą vidinį takelį |

Tame etape fizinės aikštelės plotas sumažintas 55,6897 m², iki V = 20,20 m.
Pradinis `zone-kl-z001-boundary` aprašas nepakeistas. Atskiras redagavimo
apvalkalas `zone-kl-z001-kerb-edit-envelope-20261208` apima papildomus
3,24458 m² tik senų bortų dažui tiksliai nukirpti; šio skirtumo negalima
vadinti parkavimo plėtra. Jis įvestas vaizdo nekeičiančiu aprašo įvykiu ir
registro nuorodos pakeitimu, išlaikant visas šešias privalomas politikas.

To etapo 24 saugomos atramos reiškė 22 nepakeistas atramas ir dvi
apkarpytas bei vėl apsaugotas bortų grupes. Išliko `c826…` vakarinė
aptarnavimo dalis ir `e851…` išorinis tęsinys; senas vejos rėmas pašalintas.
Tikslūs objektų ID bei audito eiga pateikti piloto peržiūroje.

Tame variante apatinis horizontalus takas pakeistas veja. Seną įstrižą
taką su aikštelės centrine erdve jungė trumpa lenkta grindinio juosta,
išlaikant seną angą.
Apie 1,56 m jos projektinis plotis paremtas skersai krypties pamatuota
esamo tako geometrija. Angos ilgis palei kontūrą nėra tako plotis, o esamo
tako matmuo savaime neįrodo prieinamumo reikalavimų atitikties.

Rytinės vidinės juostos paskirtis tame etape pakeista aiškiu naudotojo
pavedimu. EN ir EM išorinės jungtys išliko, bet jų buvęs laisvas tęsinys per
naują parkavimo eilę nebuvo patvirtintas. Šis pasikeitimas turi būti matomas
to etapo darbų apimtyje ir peržiūros sąlygose; jo negalima paslėpti teiginiu, kad tie patys
jungčių ID reiškia nepakitusius pėsčiųjų maršrutus. Išorinių takų ir viso
objekto prieinamo maršruto vertinimas lieka atskiras klausimas.

Ankstesnis piloto žingsnio sumažinimas 0,05 m sutrumpino penkių vietų eilę
0,25 m ir parodė praktinės atsargos vertę. Tame 12 vietų variante galutinė
atsarga skaičiuota iš naujos pietinės dangos ir bortų geometrijos;
ankstesnio varianto laisvo tarpo skaičius automatiškai neperkeliamas.
Taip pat iš naujo vertinami manevrai ir kompozicija — ankstesnis balas
nėra naujos versijos patvirtinimas.

## Taikymo ribos

Abiejų variantų skaičiai priklauso KL-Z001 kontūrui ir konkrečiam naudotojo
pasirinktam pasiūlymui. Jie nėra universalūs teisės aktų minimumai,
programos numatytieji dydžiai ar
į kitas zonas kopijuotina geometrija. Naujam kiemui pirmiausia nustatomas jo
kontūras, paskirtis, taikomi reikalavimai ir veikiantys ryšiai; tik tada
parenkami matmenys bei talpa. Prieinamų vietų poreikis sprendžiamas pagal
visą aptarnaujamą objektą; šio piloto nepatvirtinta lokacija nesukuria
bendros išimties.

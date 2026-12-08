# COURTYARD-DNA — siūlomas kiemų projektavimo standartas

**Statusas: siūlomas projektavimo standartas.** Aktualus KL-Z001 pavyzdys —
12 vietų pasiūlymas pagal naujas naudotojo `5195.jpg` dangų žymas. Šis
dokumentas saugo darbo principus; jis nesuteikia 9/10 balo ir nėra statybos,
prieinamumo ar teisės aktų atitikties patvirtinimas. Dabartinio rezultato
įrodymai ir sąlygos pateikiami
[piloto dangų ribų peržiūroje](../reviews/KL-Z001-user-contour-2026-12-08.md).
[Ankstesnis 12 vietų etalono variantas](../reviews/KL-Z001-benchmark-2026-12-08.md)
lieka istorinis palyginimas.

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

## KL-Z001 piloto parametrai pagal naudotojo dangų žymas

| Pasirinktas parametras | Dabartinis pasiūlymas |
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

Fizinės aikštelės plotas sumažintas 55,6897 m², iki V = 20,20 m.
Pradinis `zone-kl-z001-boundary` aprašas nepakeistas. Atskiras redagavimo
apvalkalas `zone-kl-z001-kerb-edit-envelope-20261208` apima papildomus
3,24458 m² tik senų bortų dažui tiksliai nukirpti; šio skirtumo negalima
vadinti parkavimo plėtra. Jis įvestas vaizdo nekeičiančiu aprašo įvykiu ir
registro nuorodos pakeitimu, išlaikant visas šešias privalomas politikas.

Dabartinės 24 saugomos atramos reiškia 22 nepakeistas atramas ir dvi
apkarpytas bei vėl apsaugotas bortų grupes. Išliko `c826…` vakarinė
aptarnavimo dalis ir `e851…` išorinis tęsinys; senas vejos rėmas pašalintas.
Tikslūs objektų ID bei audito eiga pateikti piloto peržiūroje.

Apatinis horizontalus takas pakeistas veja. Seną įstrižą taką su aikštelės
centrine erdve jungia trumpa lenkta grindinio juosta, išlaikant seną angą.
Apie 1,56 m jos projektinis plotis paremtas skersai krypties pamatuota
esamo tako geometrija. Angos ilgis palei kontūrą nėra tako plotis, o esamo
tako matmuo savaime neįrodo prieinamumo reikalavimų atitikties.

Rytinės vidinės juostos paskirtis pakeista aiškiu naudotojo pavedimu.
EN ir EM išorinės jungtys lieka, bet jų buvęs laisvas tęsinys per naują
parkavimo eilę nepatvirtinamas. Šis pasikeitimas turi būti matomas darbų
apimtyje ir peržiūros sąlygose; jo negalima paslėpti teiginiu, kad tie patys
jungčių ID reiškia nepakitusius pėsčiųjų maršrutus. Išorinių takų ir viso
objekto prieinamo maršruto vertinimas lieka atskiras klausimas.

Ankstesnis piloto žingsnio sumažinimas 0,05 m sutrumpino penkių vietų eilę
0,25 m ir parodė praktinės atsargos vertę. Dabartiniame variante galutinė
atsarga skaičiuojama iš naujos pietinės dangos ir bortų geometrijos;
ankstesnio varianto laisvo tarpo skaičius automatiškai neperkeliamas.
Taip pat iš naujo vertinami manevrai ir kompozicija — ankstesnis balas
nėra naujos versijos patvirtinimas.

Šie skaičiai priklauso KL-Z001 kontūrui ir naudotojo pasirinktam pasiūlymui.
Jie nėra universalūs teisės aktų minimumai, programos numatytieji dydžiai ar
į kitas zonas kopijuotina geometrija. Naujam kiemui pirmiausia nustatomas jo
kontūras, paskirtis, taikomi reikalavimai ir veikiantys ryšiai; tik tada
parenkami matmenys bei talpa. Prieinamų vietų poreikis sprendžiamas pagal
visą aptarnaujamą objektą; šio piloto nepatvirtinta lokacija nesukuria
bendros išimties.

# K60 · Liepojos kvartalo želdiniai

**29 medžių lajos, 8 rūšys, 10 esamų lajų grupių.** Ties perėja dviejose vejose vėl matoma lazeriu užfiksuota augmenija. Šiauriniame trikampyje penkių artimų įrašų lajos paliktos kaip bendra grupė. Pietiniame sklypelyje išskirta viena laja. Nepakeisti takai, asfaltas, bortai, stovėjimo vietos ir pastatų kontūrai.

[Perėja ir mišrūs želdynai](pair.jpg) · [Priartinti vaizdai](detail.jpg) · [Visas kvartalas ir rytinė pieva](context.jpg) · [Kameros metrais](poses.json)

## Kodėl matyti 29 atskiros lajos

[Savivaldybės inventorizacija ir geodeziniai taškai](sources.md) palyginti su [2024 m. ortofotografija ir įstrižais vaizdais](ortho.md). Į inventorių pateko ir krūmai. Duomenų amžius skiriasi, 47 įrašai be datos, 13 pažymėti 2010 m. Įrašo rūšis apibūdina inventorizavimo metą. Dabartinei būklei patvirtinti reikėtų naujesnio vaizdo iš gatvės.

| Sprendimas | Įrašai | Priežastis |
| --- | ---: | --- |
| Atskirai vaizduojami | 29 | Abi vietos toje pačioje lajoje ir vejoje, yra tinkami aukščio duomenys |
| Sutampa keli taškai | 10 | Negalima vienareikšmiškai parinkti poros |
| Trūksta poros | 15 | Iki 1 m nėra geodezinio atitikmens |
| Netinkama vieta | 2 | 38898 patenka ant dangos, 39691 iki kvartalo krašto lieka apie 4 cm |
| Neaiškus aukštis | 3 | 38732, 38736 ir 38737 galėjo uždengti kaimyninės lajos |
| Reti lazerio atspindžiai | 1 | 37395 trūksta duomenų lajos kraštui |

Atskirai išskirti 7 karpotieji beržai, 7 mažalapės liepos, 5 platanalapiai klevai, 4 juodalksniai, 3 paprastosios pušys, po vieną baltalksnį, paprastąją ievą ir paprastąjį ąžuolą. Likusioms vietoms išlaikyta turima bendroji lapija. Nr. 38737 atveju net atmetus gretimam kamienui artimesnius taškus liko 19,1 m aukščio įvertis, o inventoriuje įrašyta 14 m. Atskiros lajos šiam medžiui nepriskyrėme.

## Kaip atkartoti

1. [Importas](../../tree_inventory.py) filtruoja 100 m spindulį. [Vietos patikra](../../tree_support.py) tikrina faktinę dangų eilę, takus, kliūtis, lajos kontūrą ir jo matomą dalį. Centras turi būti bent 20 cm nuo tos dalies ribos.
2. [Lazerio duomenys](../../tree_lidar.py) skaitomi dalimis su [laspy](https://laspy.readthedocs.io/en/latest/basic.html). Vietinės žemės aukštį duoda 2 klasės taškų mediana 7 m spinduliu. Iš 5 klasės taškų iki 1,6 m nuo kamieno imamas 95-asis aukščio procentilis. Svetimiems kamienams artimesni taškai atmetami. 24 kryptimis ieškoma ištisinės lapijos. Aukščio skirtumo riba yra didesnė iš dviejų reikšmių, 4 m arba 50 % inventoriaus aukščio. Jei kitas kamienas patenka į centrinį 1,6 m diską, taikome 30 % vietoje 50 %.
3. [Lajos piešinys](../../tree_crowns.py) siaurėja prieš pirmą tako, vejos ar pačios lajos kraštą. Kamieno vieta lieka fiksuota. Dvigubas kirpimas naršyklėje saugo gretimas dangas ir vejos skyles. Priartinus matyti šakų grupės, judinant žemėlapį smulkus sluoksnis paslepiamas. Naršyklė nesiunčia užklausų inventoriui ir neskaito lazerio failo.
4. [Kvartalo auditas](../../../scripts/audit_district.py) po naujo braižymo tikrina, ar kiekvienas centras tebeturi atramą savo vejoje. [Naršyklės patikra](../../../scripts/inspect_rendered_edges.js) aptinka pasikartojantį medį, trūkstamą piešinį ir nesutampančius kirpimo kontūrus.

Metodas remiasi [individualių lajų atskyrimo principais](https://r-lidar.github.io/lidRbook/itd.html). Kamienų atramos paimtos iš inventoriaus. [Pušies](https://www.woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/scots-pine) ir [beržo](https://www.woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/silver-birch) siluetai padėjo parinkti skirtingus lapijos piešinius. Spalvos, šešėliai, lajos pločio santykiai ir atskirų susiliejusių šakų ribos yra meninė interpretacija. Visi atrankos slenksčiai yra projekto sprendimai.

**Lidar_DR_LT © Nacionalinė žemės tarnyba prie Aplinkos ministerijos, 2022.** [Geoportal.lt](https://www.geoportal.lt/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Lapas 23/56, vietinis failas `23_56_20.laz`. RAVYLUME apskaičiavo santykinius aukščius bei spindulius ir sukūrė stilizuotas 2D lajas. Pirminės savivaldybės ištraukos ir taškų debesis į saugyklą neįtraukti.

```bash
python -m pip install -r requirements.txt laspy==2.7.0 lazrs==0.9.0
python -m map_engine.tree_inventory --refresh
python -m map_engine.tree_crowns 23_56_20.laz --sha256 35799abbefff6f94ab5b0edc71ebe799be9717a29f325675e1c4e55097ada8cf --restore-lawn ac6f9c10-9018-4ee2-9651-768fe5895e15 --restore-lawn 43466834-7500-42a7-b627-f7fef4fc1f41
python -m unittest discover -s tests -p 'test_map_tree*.py' -v
```

Naudojant tą pačią imtį ir K60 planą, pakartotinis generavimas turi grąžinti 0 operacijų. Atsiradus skirtumų, `.map-work/trees-request.json` peržiūrimas pagal [pakeitimų tvarką](../../WORKFLOW.md). Abi atvertos vejos pasirinktos po atskiros peržiūros. Pasikeitus kitos vietos augmenijai, tokią veją pirmiausia reikia patikrinti.

## Kas pagerėjo po pirmo bandymo

[Perėjos laja iš arti](crossing.jpg). Pirmajame variante bendra lapija trikampyje beveik susiliejo su veja. Dabar 0,6 m gardelėse skaičiuojamas 90-asis aukščio procentilis, reikia bent trijų aukštos augmenijos atspindžių vienai gardelei. Trys uždari kontūrai rodo, kur iškyla tankiausia aukšta lapija. Jų forma priklauso nuo matavimų toje pačioje vejos dalyje. Atskiro kamieno toks piešinys nežymi.

Prie gatvės esančio juodalksnio 29370 lapija anksčiau baigdavosi tiesiu pjūviu. Dabar spinduliai sutrumpėja prieš grindinio ribą, o šešėlis lieka vejoje. Ties beržu prie konteinerių matomas laisvas įstrižas takas. Skirtingos formos ir tonai padeda atskirti pušis nuo greta augančių lapuočių. [Priartintuose vaizduose](detail.jpg) palikta mišri lapija rytinėje pievoje ten, kur keli aukščiai nesutampa.

## Patikros ir būsena

- Pradžia `90944ec`. Pirmoji pataisa `draft-20261212T113041Z-4d8fecceda1e4da3`, įvykis `event-20261212T113602Z-bfa9bea9439e4724`. Antroji pataisa `draft-20261212T114154Z-50cb72ae5859458a`, įvykis `event-20261212T114523Z-4146446a7f2942cd`. Galutinio SVG SHA-256 `a685dcb1f4d3585a1dce94342e411e3ec3c74ee84280620ec21d47f6cb72e258`.
- [Matavimai](grid.json). 169 vienodos 18 × 18 m kameros lygintos su K59. 12 porų pateikta apžvalgai ir detalei, dar vienas rakursas skirtas perėjos lajų aukščiui. 44 lajos ir lapijos sluoksnių poros naršyklėje apima ir to paties kontūro pjūvius atskirose vejose. Atskirai patikrinti 29 individualūs piešiniai.
- 21 želdinių testas ir 25 žiūryklės bandymų grupės. Pakartotinis generavimas su tais pačiais duomenimis davė 0 operacijų. Brėžinio patikroje papildomų geometrinių pastabų neatsirado. [Trys K59 sandūros](../K59-2026-12-12/README.md) lieka peržiūrėtos. Rytinio stogo vieta `r02c11` turi tuos pačius 72 fono pikselius, jos nelietėme.

**K60 želdinių vaizdo įvertis – 9/10.** Šios apimties vietinę peržiūrą priimu. Ties perėja aiškiai skiriasi dvi vejos, takas ir lapijos aukštis, prie pietinio tako ir gatvės neliko staiga nukirstų individualių lajų. Persidengiančių medžių ribos ir spalvos apytikslės. Viso miesto tikslumas ir dabartinė 31 likusio inventoriaus įrašo būklė neįvertinti. Viešos versijos būsena tikrinama atskirai per „GitHub Pages“.

**Toliau** verta patikrinti inventoriaus įrašą 38898 pagal naują vaizdą iš gatvės. Taškas sutampa su geodeziniu įrašu, bet patenka ant tako. Kol neaišku, ar toje vietoje yra medžio duobė ir kur eina vejos kraštas, kamieno į šalį neperkeliame.

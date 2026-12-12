# K63 · Plano taisyklės braižant ir skelbiant

[Visas kvartalas](overview.jpg) · [Dvi sandūros prieš ir po](comparison.jpg) · [Kiemo bandymas](experiment.jpg) · [Dviejų posūkių bandymas](corridor.jpg) · [Kameros metrais](views.json)

## Tikrintas pakeitimas

Edgaro 2026-12-10 leidimas kartotinėms šio kvartalo pataisoms ir publikavimui. 2026-12-12 tikrinta K63 peržiūros programa ir variklis. K62 atskaitos versija yra `741d92f77058d0c0ebca8d81a5d571496566c232`. Šiame etape originalus brėžinys ir geometrijos žurnalas nesikeitė. Bandymų kopijų pakeitimai nepatenka į viešą planą.

- Brėžinio SHA-256 `24f202f3d7a24224206c88ecdd1aa2ea15916ab08760cc35ac425348b77c214c`.
- K63 peržiūros SHA-256 `1d3874a40f5914ca4d297f96ddf5e216a70c0c79dff7544a362f343fb58823d3`.
- Viešą versiją identifikuoja [versijos įrašas](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/version.json) ir atitinkamo įkėlimo [publikavimo eiga](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/workflows/pages.yml). Projektiniai matmenys remiasi K62 ir kvartalo pavyzdžiais. Naujų vietos matavimų šiame etape nebuvo.

## Ką parodė peržiūra

1. Bortų paieška anksčiau atmesdavo ir sluoksnius už pradinio apskritimo. Patikra dabar atsižvelgia į kiekvieno objekto apkirpimą. Dvi skirtingų sluoksnių sandūros prie dviračių tako išryškėjo maždaug 5,5 ir 5,7 cm atstumu. Peržiūroje betono paviršiai sueina į bendrą kampą prie pervažos, o tolesniame ruože matomas kraštas per 0,85 m tolygiai pereina nuo 134 iki maždaug 85 mm. Užtikrintas atviras išvažiavimas. Šie matmenys apibūdina piešinį.
2. Priartinus pirmą ir antrą `details` kadrus nebeliko trikampės išpjovos ir išsikišusio borto galo. Trinkelės ir brūkšniai tęsiasi ta pačia kryptimi. Trečiame kadre per taką pratęstas bortas užtvertų praėjimą. Ketvirtame liko rytinių stogų sandūra. Jos forma tikslintina prieš keičiant pastatų kontūrus.
3. **Dviejų taisytų jungčių vizualinis vertinimas 9/10.** Išlaikyta vientisa pervaža ir skirtingo pločio apvadų perėjimas. Kitas tikslinimas būtų palyginti pervažą su gatvės vaizdu. Visam kvartalui šis balas netaikomas.

## Patikrų aprėptis

- Naujas tikrintuvas nagrinėjo 288 bortų linijas, 14 įprastų stovėjimo eilių, 11 stogų raštų ir 3 233 bendras atkarpas. Dvi sandūros ir vienas pėsčiųjų praėjimas įvertinti su objektų kontroliniais kodais. Neliko siūlomų operacijų ir neįvertintų šios patikros radinių. Atskira kokybės patikra pateikė 0 klaidų ir 3 anksčiau įvertintas pastabas, įskaitant tą patį praėjimą.
- Gretimuose 169 kvartalo ir 100 vakarų sektoriaus kadruose neatsirado naujų fono plyšių. Senasis 72 pikselių plotas ties rytinio stogo siluetu liko K62 ribose. Ši patikra aptinka atvirą foną. Netinkamai priskirtą ištisinę dangą reikia tikrinti geometriškai ir vizualiai.
- [Bandomojo juodraščio duomenys](parking.json). Kopijoje iš abiejų mažojo kiemo eilių pašalinta po skiriamąją liniją. Nustatyta `small-courtyard` zona, abi linijos atkurtos ir juodraštis praėjo patikrą. Pakartojus gauta 0 pataisų. Kai dviem 5 cm patrumpintiems bortams gretimi objektai buvo saugomi, automatinis perkėlimas sulaikytas. Nepažymėti ir neapsaugoti bandomieji kampai tikrinti atskirai.
- [Tako bandymas](corridor.jpg) atliktas su [aprašo pavyzdžiu](../../DESIGN-DNA.md), kameromis `[-2,-12,44,44]` ir `[11,-4,14,14]`. Pašalintas brūkšnys atkurtas identiškai. Abu takai posūkyje išlaiko projektinį plotį su 3 mm bandymo tolerancija. Tyčinė 3 m anga nebuvo uždaryta. Naujasis profilis paruoštas tolesniam braižymui. Dabartinių takų į jį neperkėlėme. Esamos patikros apima 125 dviračių tako pjūvius, 42 jo brūkšnius, 46 gatvės brūkšnius ir 3 perėjas.
- Iš 14 tikrinamų eilių tik 2 senosios turi pakankamus duomenis automatiškai atkurti vidines linijas. Kitas žingsnis – patikrinti likusių 12 eilių atramas ir atviras įvažas, tuomet susieti patikimas eiles su profiliu. Lieka tikslinti SW 11–19 manevrų ribas ir tris maršrutus be laiptų.

## Techninis pagrindas

Pakartotinai naudojami K62 lankai, esamas stovėjimo tinklelis, stogo raštų generatorius, darbų zonų tikrinimas ir juodraščių eiga. [Shapely lygiagrečių kreivių](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.offset_curve.html) rezultatą tikriname pagal kryptį, vientisumą ir plotį. [Struktūrinis geometrijos palyginimas](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.equals_exact.html) naudojamas eilių atramoms. [Automatinio pritraukimo ribos](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.snap.html) svarbios ties angomis. [Topologijos tikrinimo darbo eiga](https://doc.esri.com/en/arcgis-pro/latest/help/data/topologies/validating-a-topology.html) padėjo atskirti tikrinimą nuo konkrečių leidžiamų taisymų. Naujų priklausomybių neprireikė.

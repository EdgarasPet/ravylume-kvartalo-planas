# KL-Z001 — dangų ribų pataisos nepriklausoma peržiūra

**Rezultatas: PASS.** Peržiūrėtas jau pritaikytas originalas `35eb397c397a4142cf3807a1919b53ddc45d01dc3540c75fbe231029153b8ba0` ir to paties kandidato vaizdas. Naujų privalomai taisytinų vaizdo ar šios patikros apimties geometrijos radinių nenustatyta. Publikavimas ir gyvo puslapio ekrano nuotrauka tikrinami atskirai.

## Kas dabar matoma

Pagal Edgaro pažymėtą vaizdą apatinė buvusi aikštelės ir horizontalaus tako juosta pakeista esamos vejos medžiaga. Senasis stačiakampis bortų apvadas nebekerta vejos. Dešinė stovėjimo eilė užima buvusį vidinį takelį; išoriniai takai ir želdynai lieka matomi. Viršutinį kraštą sujungia bendra pilka danga. Pašalintas mažas šviesus EN likutis, o šiaurės rytuose už U26 išsaugota tako danga.

Abi šoninės eilės sulygintos: po penkias 2,50 × 6,50 m vietas, nuo V6,80 iki V19,30. Šiaurėje yra dvi 2,60 × 8,90 m išilginės vietos. Iš viso — 12 vietų; tarp šoninių eilių 8,45 m. Iki naujo pietinio borto artimo krašto lieka 0,75 m. Nauja trumpa pėsčiųjų jungtis kerta veją ir susijungia su esamu įstrižu taku.

Atkurta bendroji vejos figūra užima 55.689686 m²; tiesioginė pietinė jungtis — 4.806623 m². Liekantis vejos plotas šioje figūroje — 50.883063 m².

## Išsaugota ir aiškiai pakeista

| Patikra | Faktinis rezultatas |
|---|---|
| Nepakeistos atramos | 22/22: tikslūs XML fragmentai ir paveldėta geometrija, dažai, transformacijos, efektai |
| Papildomai patrumpinti bortai | 2 grupės: išsaugotos konkrečios vakarinė ir išorinė rytinė dalys; po apply abi vėl apsaugotos |
| Dabartinės saugomos atramos | 24 |
| Išorinių jungčių nuorodų geometrija | 5/5, tikslūs fragmentai išsaugoti |
| Konteineriai | 6 konteineriai, 24/24 figūros ir visas aptarnavimo grindinio objektas nepakeisti |
| Istorinė darbo riba | Originalus fragmentas baitas į baitą nepakitęs |
| Ankstesnės definitions / patterns | 25/25 ir 13/13 baitas į baitą nepakitę |
| Naujos definitions | Tik nematomas bortų redagavimo apvalkalas ir aktyvios aikštelės kontūras |
| Bendros politikos | Visos 6 ir `required` enforcement išsaugoti |
| Kitos esamos grupės | 874 nepakeistos; 8 pakeistos pagal šį request, 1 nauja vejos grupė, 0 pašalintų |

Senos rytinio ir pietinio tako figūros bei du vidiniai pietinio borto leafai palikti su savo ID ir koordinatėmis, aiškiai išjungus jų `fill` / `stroke`. Tai palaiko bendrų jungčių stabilias nuorodas; jie nebėra matomos kliūtys.

Rytinių EN/EM takų išorinė geometrija išsaugota, tačiau jų buvusi vidinė U24,2–26 dalis pakeista į parkavimo ir manevravimo paviršių. **Ši peržiūra netvirtina, kad išliko ankstesnis laisvas pėsčiųjų praėjimas per stovėjimo eilę.**

## Redagavimo riba ir fizinė aikštelė

Seni išoriniai bortai kerta istorinę ribą per pusę savo linijos pločio. Rytinis bortas dar tęsiasi daugiau kaip 6 m už jos. Todėl neutraliu Engine įvykiu `event-20261208T113711Z-198fc6ccbf8a433c` pirmiausia pridėtas nematomas siauras jų redagavimo apvalkalas. Patikrinta, kad šis žingsnis nepakeitė nė vieno iš 1846 piešimo įrašų.

Apvalkalas prideda tik 3.24457765 m² redagavimo aprėpties. Originali istorinė riba palikta, o fizinis aikštelės kontūras sutrumpintas ties V20,20. Tai nėra parkavimo teritorijos plėtra ar kadastro patvirtinimas. Iš 113 pakeistų piešimo leafų tik keturi šių dviejų bortų stroke apvalkalai prieš ir po pakeitimo kerta istorinę ribą; visa kita pakeista danga telpa originaliame kontūre.

Vakarinis bortas paliktas nuo ankstesnės pradžios iki U4,55. Rytiniame palikta originali išorinė tąsa nuo `(87.144773, 294.291632)`, išlaikant plotį, spalvas ir brūkšniavimo fazę (`stroke-dashoffset = +0.615238832832`). Tai atitinka [SVG brūkšniavimo pradžios apibrėžimą](https://www.w3.org/TR/SVG2/painting.html#StrokeDashoffsetProperty). Pjūviuose sąmoningai suformuoti tiesūs galai; pašalintas seno įeinančio kampo dažas nėra vadinamas nepakitusiu pikselis į pikselį.

Galutinė geometrija pritaikyta įvykiu `event-20261208T114028Z-7f3c446475b4439d`. Audito ataskaita atskirai užfiksuoja laikiną 22 atramų apimtį, patvirtintą policy hash ir galutinį 24 atramų registro hash. Tai operatoriaus užfiksuotas esamo konkretaus vartotojo pavedimo taikymas, ne vartotojo autentifikacija ar naujas išgalvotas sutikimas.

## Patikros ir ribos

Nepriklausomai atkurta abiejų Engine įvykių ankstesnė būsena iš durable ledger fragmentų, patikrinti jų hash, tikslūs source ir peržiūros piešimo įrašai, visų saugomų objektų fragmentai ir visas paveldėtas dažas. Pakartota esama zonos patikra taikymo metu galiojusia siaura apimtimi, taip pat validuotas dabartinis žemėlapis. Nei source, nei registry, nei Engine taisyklės šios peržiūros metu neredaguoti.

Privalomi to paties originalo vartai taip pat praėjo: **153 Python testai** (20,052 s), **15 peržiūros testų grupių**, source ir zonų validacija bei build. Peržiūros hash: `32995ae27b4c67128b7586cc8bd9dc41f8f8bfba113540bac5f5a41ea4341c61`. Esamas piloto ploto testas patikslintas, kad atskirai tikrintų nepakeistą istorinį plotą (584,58650518 m²), redagavimo aprėpties prieaugį (3,24457765 m²) ir sumažintą aktyvios aikštelės apvalkalą (528,89681885 m²). Po pataisos iš naujo praėjo visi 153 testai; validatoriaus kodas nekeistas. Šie rezultatai patikrinti pagal išsaugotus vykdymo žurnalus ir galutinį build manifestą.

Manevrų įrodymai pateikiami atskiroje to paties hash ataskaitoje. 0,75 m šiaurinis ruožas nėra atskira važiavimo juosta. Reali riba, aukščiai, nuolydžiai, prieinamumas, atliekų aptarnavimas ir normų atitiktis lieka nepatvirtinti. Ankstesnio varianto subjektyvus kokybės balas šiam variantui automatiškai neperkeliamas.

Mašininiai įrodymai: `KL-Z001-user-contour-preservation-2026-12-08.json` ir `KL-Z001-user-contour-scope-2026-12-08.json`.

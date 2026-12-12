# K52 ir K57 · pastatai, įėjimai ir pėsčiųjų ryšiai

Patikrinta K48 geometrija `c28467b1d6aac31db1ea8cce0b505d2cb990085aa160983c91bb1a9bbc8f94cf`.
Palyginti [atlaso bendras vaizdas](../D2-source-2026-12-09/atlas-overview.jpg), [įstrižas vaizdas](../D2-source-2026-12-09/atlas-oblique.jpg), [kamera](../D2-source-2026-12-09/atlas-camera.txt), [2024 m. ortofotografija](../E-source-2026-12-09/ortho2024-e.png) ir [ankstesnė stogų apžiūra](../I-stogai-2026-12-10.md). Šių šaltinių nepakanka naujoms durims, tiksliam slenksčių aukščiui ar naujai perėjai pagrįsti. Matomų stogų formos išsaugotos. Techninės detalės tebėra scheminės.

- Iš 10 pastatų kontūrų neišlenda nė viena iš 71 tikrintos stogo detalės. 12 papildomų sluoksnių turi bendrą kraštą su pastatu. Abu „Maximos“ stogeliai dengia visą atitinkamų stumdomųjų durų plotį iki tako pradžios.
- Iš 10 pėsčiųjų įėjimų 9 trasos pasiekia pažymėtą perėją. Viena (`door-081E37ED`) baigiasi kiemo take. Krovininiai vartai į skaičių neįtraukti.
- Pakartotinai patikrinta 18 išvestų trasų su 0,30 m spindulio judėjimo zona. Be pagrindinių trasų, 7 variantai aplenkia laiptus, vienas alternatyvus variantas veda per laiptus. Tai geometrinė plano patikra.
- Maršrutas be laiptų nepatvirtintas prie `roof-ce1-access-east-door`, `roof-ce1-access-west-door` ir `service-yard-staff-door`. Kitas žingsnis – patikrinti rytinio priestato slenksčius ir išėjimą iš įdubos gatvės lygio nuotraukoje.

## Kaip pakartoti

```sh
python -m map_engine.building_quality
python -m unittest discover -s tests -p test_map_building_quality.py
```

Jau parengtą tos pačios SVG versijos kokybės ataskaitą galima perduoti su `--quality`. Patikra palygina failo SHA-256, durų pradžios taškus, laiptus, pandusus, laisvą plotį ir maršrutų galus su faktiškai nupieštomis dangomis.

[Pastatų apžvalga](building-overview.jpg) ir [įėjimai bei pandusas](building-openings.jpg). 800 × 800 px, statmenai iš viršaus. Kiekvienoje eilutėje pateiktos keturios iškarpos iš kairės į dešinę. Adreso formatas `#view=x,y,w,h`, čia `h=w`, matmenys metrais.

| Vaizdas | x, y, w | x, y, w | x, y, w | x, y, w |
|---|---|---|---|---|
| Apžvalga 1 | -50,115,214 | 57,125,85 | 11,165,95 | 53,229,83 |
| Apžvalga 2 | -12,260,70 | 21,191,40 | 68,220,38 | 91,253,47 |
| Apžvalga 3 | 65,258,37 | 34,219,43 | -9,260,41 | 94,144,42 |
| Įėjimai 1 | 82.1912,225.2165,8 | 68.0623,238.1715,8 | 84.801,192.6008,8 | 87.734,192.796,8 |
| Įėjimai 2 | 87.2561,205.6367,8 | 86.8905,211.1291,8 | 80.657,263.925,8 | 57.0682,225.961,8 |
| Įėjimai 3 | 19.3144,236.045,8 | 23.928,200.022,8 | 59.802,226.1431,8 | 12,231,20 |

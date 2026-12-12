# K59 · Stogų ir įėjimų grafinė apdaila

Peržiūrėta 10 pastatų, 11 angų ir dvi pagrindinės įėjimų uždangos. [Palyginimas](arch59pair.jpg) rodo atskiro stogų ir angų varianto rezultatą. [24 kameros](arch59post.json) pateiktos metrais, kiekvienas kadras yra 720 × 720 px. 0–9 pozicijos apima pastatus, 10–20 angas. 21 yra rytų sandūra ties brėžinio kraštu, 22 krovos kiemas ir 23 šiaurinė prieiga.

- Pagrindas yra K58, SHA-256 `e064d2ea67e922419577f9cea919d551064f5d754f11a70a46331cf73e7b98b7`. Atskiras 15 operacijų SVG variantas turi SHA-256 `05144f6ba5fc295285cf4ddbb7b98ff134b61ecbb2cb0dd77c2b51e418a44701`. Jo prieigų ir darbo zonų ribos išsaugotos. Bendras visų sluoksnių rezultatas tikrinamas atskirai.
- Anksčiau siūlių linijos gulėjo ant kartojamo rašto krašto, todėl dalį storio prarasdavo. Pagal [SVG 2 raštų apkirpimo taisykles](https://www.w3.org/TR/SVG2/pservers.html#Patterns) visos 11 stogų dangų dabar turi viduje telpančias siūlės bei šviesos juosteles. Išsaugoti pagrindiniai atspalviai, pasukimas, mastelis ir ankstesnės grūdelio detalės.
- Įėjimo stogelio siūlių ašys sutampa su abiem staktomis ir durų centru. Žingsnis išvestas iš vienos varčios pločio. Šiaurėje tai 1,39 m, pietuose 1,07 m. Šie skaičiai galioja grafikai. Siūlių kryptis ir medžiaga yra įverčiai.
- Durys naudoja vienodą staktos apdailą ir išsaugo savo angų paskirtį. Stumdomų durų rodyklės lieka lauko pusėje. Dengtos angos punktyras abiejuose galuose baigiasi pilnu brūkšniu. Faktiniai slenksčių aukščiai nenustatyti.
- Rytų išpjova ties (132,35, 157,45) yra prie pat apskritimo ribos. [D2 ortofotografijoje](../D2-source-2026-12-09/ortho2024-north-d.png) ši vieta atitinka maždaug (1287, 489) pikselį, į rytus nuo šviesios stogo briaunos. Matomas tamsus šešėlis. Stogų tarpo apdaila iš viršaus neįžiūrima. Ribas išsaugojome.

`python -m map_engine.architecture_finish` parengia pasiūlymą pagal naujausią SVG. Pakartotinai patikrinus kandidatą gauta nulis operacijų. Automatiniai testai tikrina siūlių plotį, mastelį, pasukimą, įėjimų atitiktį, neaiškių jungčių atmetimą ir naujausio brėžinio atitiktį.

Šio sluoksnio vaizdą vertinu **9/10**. Stogų plokštumos geriau atskiriamos, stogelių siūlės susietos su angomis, jų nekerta dvipusės rodyklės. Abejotinus slenksčius ir rytų sandūrą reikėtų patikrinti papildomais įstrižais vaizdais.

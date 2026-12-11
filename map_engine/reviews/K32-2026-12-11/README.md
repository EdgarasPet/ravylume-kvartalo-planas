# K32 · Taisyklių aprėptis

2026-12-10 leidimas taikomas kvartalo plano peržiūrai ir publikavimui. Lyginama su 08f9bef. Peržiūros identifikatorius `99afcedf7489e38b04f99d594cfa4d8f1f70ef086989e01bc3a3d141cafb7079`, nepakitęs SVG `0b1cc7084c738d4560c882e1d2056724e4a991f9b56351f42013a1b89403b2ac`.

[Mažasis kiemas](proof32-0.jpg) ir [Liepojos g. 2](proof32-1.jpg). Kairėje ankstesnė versija, dešinėje nauja. [Kameros metrais](poses32.json) pateiktos eilėmis. Dviem grupėms skiriu 8,5/10. Mišriose grupėse atpažintos trys bortų poros, panaikintos dvigubos siūlės prie vejos, išlaikytas praėjimas. Pirminiai spinduliai ir įvažiavimai neperprojektuoti. Šis vertinimas netaikomas visam kvartalui.

## Pakartojamas bandymas

Po `python scripts/build_pages.py` paleisti `python scripts/audit_rendered_edges.py`. Naudojama vietinė Chrome arba Chromium naršyklė. Bandymo kopija sustabdoma iškart po prepareDrawing, vartotojo puslapyje papildomas kodas nevykdomas. Rezultatas `.map-work/rendered-edges.json`. Tikrinamas naršyklės SVG medis, ne kiekvieno pikselio spalva.

Iš 975 grupių šaltinio linijų tikrintuvas apima 262, naršyklės porų taisyklė 261. Sutapimas padidėjo nuo 258 iki 260. Tai objektų ID, ne atkarpų skaičius. Dvi grupės turi atskirai pieštą kontūrą ir siauresnę liniją (court-concrete-north, stage-b-north-walk-curbs). Viena istorinio sujungimo grupė island-kerb-joint-16 aptinkama tik peržiūroje. 11 užpildų grupių yra kandidatai tirti atskirai. Spalva neįrodo, kad ten fiziškai yra bortas.

Neigiamas bandymas laikinoje kopijoje pakeitus 1,5 m ribą į 3 m aptiko 91374cab ir e4dee12d kaip prarastus lankus. Patikrintoje versijoje išliko visi 5 lankai ir 9 glodintos taškų sekos. 5,5 cm riba taikoma glodinimo mėginiams. Tai projekto vaizdinė tolerancija.

## Peržiūros eilė

Sutampantys dviejų skirtingų grupių galai, krypties pokytis tarp 5° ir 55°, imant iki 4,5 cm į abi puses. Šie slenksčiai skirti atrankai. Galimas tyčinis kampas. Neliečiamos atviros vietos. Nesutampantys galai, vidinės viršūnės ir sankryžos į šį sąrašą nepatenka. Nuorodos rodo dabartinį planą.

- [54.01°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=11.378,306.072,6,4) · 4bf45c09-864e-49a7-b97e-ff46ba22f50c ↔ 7a352a6c-bf94-4615-94ec-2d0a8a3aca32
- [51.62°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=46.91,177.742,6,4) · 7da79535-828f-42f1-a63c-361d40f3ed71 ↔ db8f9e03-e603-4f2f-a1b7-09198684a31a
- [49.88°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=78.151,143.099,6,4) · 8c780abd-360a-42c8-8907-cfb3e1e94351 ↔ adad15e3-7e0a-44bb-94c4-b4ecf2b1235f
- [47.82°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=26.604,310.772,6,4) · 641e2630-c840-4254-b064-7e9fa8a01431 ↔ f4d8e3be-6e22-49cd-8a77-c52319be42cf
- [46.57°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=10.477,263.126,6,4) · db014926-763c-407f-83b4-09dd09501c2e ↔ fab73808-9d78-4ff1-ab5f-9eeb58f3d247
- [45.32°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=8.554,300.831,6,4) · 8af3c4e6-3834-4e4a-a7e0-d82dfa0b3cb3 ↔ aca719a2-a8ea-4dd1-ac3c-f1c9532f3799
- [45.16°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=9.922,296.842,6,4) · 60949968-ab3e-4e08-8c84-8acaa342158d ↔ a7da81ee-2e4a-4cc1-8a53-90120664439b
- [44.9°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=13.356,306.316,6,4) · 769d45fa-28a9-41e9-99f7-791ce0d1cffc ↔ 94e2d480-bab0-4621-95ab-0ec2efb67fa9
- [44.27°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=91.437,193.937,6,4) · 161d38cf-bd60-4e94-ace0-9d7a17491f85 ↔ 6277648c-12e6-4eb2-ad1c-34c0c6bd593e
- [39.71°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=6.768,220.205,6,4) · 2b0699e7-7efa-4f17-b898-a59b875efd61 ↔ 2fae2fcd-ebd8-4a62-b36b-d4cc665fd3a1
- [39.07°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=97.025,131.038,6,4) · 22c8f110-f154-4a13-ab3f-6d01c487ce45 ↔ 56458585-04bb-4bd2-9724-ede048fb3cdf
- [35.09°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=43.317,175.269,6,4) · 7d7cf078-47ac-4f80-8fdd-0ea1be64b1e0 ↔ db8f9e03-e603-4f2f-a1b7-09198684a31a
- [32.01°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=99.572,134.444,6,4) · a819d00f-32ff-492d-90b1-15271d57ee11 ↔ ff419974-ad49-4cb4-80d4-698637edb83e
- [31.99°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=46.75,279.848,6,4) · 13afb239-35f4-4fc7-bc29-c457cb32758d ↔ a216ac63-15b2-4545-a104-4d7e59eb1093
- [30.85°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-19.27,233.527,6,4) · 5fd0728a-4b95-4923-ba88-cccb7627f35b ↔ ae2e1fd3-df66-4568-b9e8-67043f4aa217
- [30.61°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=128.81,186.4,6,4) · 40a07b5e-9a72-4d3d-9046-7796c71cc2fc ↔ 815371ff-5532-4c0f-b6e7-103e551953de
- [29.64°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-11.159,236.083,6,4) · b635cdb3-27f4-4af6-9dbf-be81be6b71da ↔ d61e5b3c-6788-4ee4-bb20-c44496f92a82
- [28.84°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-34.132,200.29,6,4) · 4c854f6f-6e7c-4bfb-a1b5-cc9bce89bcc3 ↔ 88b1e5ed-0765-45dc-96ee-fade27e35de1
- [28.83°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=72.381,118.762,6,4) · 36feebe4-58ce-432f-8b2d-a8ffe9b1b880 ↔ e7c29103-8698-465b-9ccf-97031c0183dd
- [28.27°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=16.887,204.173,6,4) · 8dbc8e6c-9817-480d-a36e-6c1f34bea568 ↔ de7ad722-389f-4089-a96e-03e9dbacf27d
- [26.4°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=129.181,181.529,6,4) · c4d6949f-a62f-4a3f-87ba-6ef2f1cc1e90 ↔ f9c05129-294c-43b0-b9db-5c5180d95228
- [25.84°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=36.874,185.419,6,4) · 870d495e-9f70-4a79-8ecc-8c9ec22c081c ↔ d3c6fbd5-9866-45c9-b89b-1056f6f22654
- [25.06°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=97.522,256.535,6,4) · 1f7ff3d2-fe91-465e-bfdc-7b564b46a10d ↔ cbc2efda-0b2b-4ae9-b18e-0f9c7fd63397
- [23.94°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=82.371,262.727,6,4) · 093c739f-36e8-4d51-833f-8f65e72f4bfa ↔ 56941c8e-908d-4f1d-aa82-f150eddc2672
- [20.03°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-26.569,203.691,6,4) · 88b1e5ed-0765-45dc-96ee-fade27e35de1 ↔ e45a8a90-2609-42db-be1e-4e385bc14928
- [19.61°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-22.532,223.816,6,4) · 48e20c78-f7a2-4733-a223-2f3bf1a3bbc2 ↔ ddab1d8f-bebf-4abf-b874-a7a4215319aa
- [19.43°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=90.69,292.873,6,4) · cbae0ed4-fc14-4aa6-9ee7-259735161c2d ↔ e8517428-9246-4f66-be03-84ab83ce01e8
- [18.52°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-24.383,222.824,6,4) · 15f5ba89-78a6-4ae8-a71d-87c5c936c3be ↔ c32b4604-e687-4370-96ff-fb71c3149cb5
- [18.33°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=17.264,205.429,6,4) · 8dbc8e6c-9817-480d-a36e-6c1f34bea568 ↔ d4ddfe62-aeca-47ef-b05d-f0b770aebced
- [14.98°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=60.152,132.393,6,4) · 5f38c947-4cf8-4d1a-a9e6-c2fd236903b9 ↔ 9dea3cee-4034-44b6-9ea6-a05d91fd6b42
- [13.71°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=93.904,296.738,6,4) · a40d54ad-1f6b-441e-9260-9f88ef94f5a2 ↔ cbae0ed4-fc14-4aa6-9ee7-259735161c2d
- [13.03°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-42.027,246.224,6,4) · aa2a7064-e9ab-4546-b195-690e17df79e0 ↔ c79cd2c7-1966-45f3-9319-c2c6f430f775
- [11.21°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-34.627,240.078,6,4) · 37a08716-9fe9-4381-9745-f2f2dcca9a8e ↔ 7039e1da-8952-466e-815f-c1e9993fa6db
- [11.04°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-23.697,223.24,6,4) · 5d002ecd-2cf7-4ae9-8f02-2e5f78861771 ↔ b545c656-db06-4d1b-adfe-b227e92a9836
- [10.68°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-40.169,239.366,6,4) · 51857c32-220c-40eb-8c92-1de8ad9e82b0 ↔ 84438312-2bb3-4597-a2bf-5382fc8fe424
- [10.56°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=20.787,176.222,6,4) · 7daaf726-5f26-46be-ad50-1da5a41c9397 ↔ 9f47688e-3132-4b64-ab23-5189e4dda817
- [10.26°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-41.921,244.423,6,4) · 37f7da48-9af4-4537-90ce-86d806a494bf ↔ c79cd2c7-1966-45f3-9319-c2c6f430f775
- [10.04°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-15.421,239.928,6,4) · ac0b9df2-e04c-4323-b1ef-f1e080551c17 ↔ c42fbb7f-9cd3-41c5-85e3-3d39c8fe981c
- [9.73°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-10.122,253.691,6,4) · 7fbb4b96-ba32-4b33-b5d7-cb5f99250ae6 ↔ ec4d4d8b-1143-4e7f-aee0-443573806f9e
- [9.37°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-34.346,244.461,6,4) · 77d60bab-857c-4485-b215-0211a2611e23 ↔ becc107e-dc03-4371-b876-6372e9abd23d
- [9.25°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-34.433,242.922,6,4) · 4532f9c0-1e69-40a2-95b1-e471dcc1ae13 ↔ 62d52943-29fc-49a9-8c7b-bcf2975b7a17
- [8.11°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-33.373,242.392,6,4) · 0cbf9873-241c-4b87-8b6d-549b4cef19ae ↔ 4532f9c0-1e69-40a2-95b1-e471dcc1ae13
- [7.59°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-25.576,229.929,6,4) · 1ade34f8-b932-4d80-9d0d-705b22f6a606 ↔ c32b4604-e687-4370-96ff-fb71c3149cb5
- [7.45°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=139.604,251.505,6,4) · 665d99c2-74fc-40cc-8378-1906cc8a00e0 ↔ 7bc530da-483e-4a4d-8825-df2ba82f4e6d
- [7.23°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=-23.165,233.279,6,4) · 1ade34f8-b932-4d80-9d0d-705b22f6a606 ↔ 5fd0728a-4b95-4923-ba88-cccb7627f35b
- [6.82°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=123.039,266.297,6,4) · 0fd7d141-4485-4122-8fd8-653b0c4f4c3d ↔ 476531a7-1889-41a4-ae74-9796eb01e738
- [6.67°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=34.204,185.02,6,4) · 870d495e-9f70-4a79-8ecc-8c9ec22c081c ↔ de7ad722-389f-4089-a96e-03e9dbacf27d
- [6.6°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=45.974,279.287,6,4) · 13afb239-35f4-4fc7-bc29-c457cb32758d ↔ 6305bdcb-374d-4a3c-acd2-44ba3c4e5fb2
- [6.17°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=17.637,188.181,6,4) · 899bb3ca-7db7-43a7-a84a-3a10ce68a5ac ↔ e640e8dc-9dd7-4bfd-bfd6-887f9b0bc461
- [5.83°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=137.491,252.621,6,4) · 435bcb76-4f00-4638-95bd-1c9bfa3df805 ↔ e6a9d183-13ec-4b73-a61e-bd25df43d2c2
- [5.37°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=59.926,159.367,6,4) · 5690dc5a-6f54-452a-a120-c7693de76c3b ↔ 6e5d99b8-8c90-4985-8026-51c0693d9d99
- [5.25°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view=49.211,142.516,6,4) · 2bd6b587-6e81-4f26-8bbe-bf14b0295851 ↔ 36feebe4-58ce-432f-8b2d-a8ffe9b1b880

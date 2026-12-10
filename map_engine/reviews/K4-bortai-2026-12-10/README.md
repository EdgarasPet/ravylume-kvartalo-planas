# K4 · 83 borteliai

2026-12-10. [Peržiūrėtas palyginimas](palyginimas.webp) ir [operacijos](proposal.json).
Juodraštis `draft-20261210T154110Z-d5d20ed0b47646c7`. Prieš K4 naudotas K3b failas `55c94cebe6d90a1dbbadf59699814c1fce87b1a5b2df0f0fe1ad76542c3e05c6`.
Patikrinta K4 versija `0b574b03cf71185163452ae96b1b27f03b0c5ec6dede38418e1c1e61caee8b2e`.

Išsaugoti 166 kelių koordinatės, užpildai, sluoksnių eilė, 37 saugomi objektai ir septynios jungtys. Trijų saugomų bortų grafika nekeičiama. Mažojo kiemo grafinis etalonas taikomas 0,150 m pagrindui ir 0,134 m paviršiui su 0,018 m siūle kas metrą. Tai plano sutartiniai dydžiai. Vietoje gaminio ir jo matmenų nepatvirtinome.

## Senos grafikos ribos

Ankstesnių 5,4 ir 3,1 px linijų plotis priklausė nuo ekrano. Esant bent 3 CSS px/m, tikrinamas visas senasis kontūras su iki 0,90 m spinduliu. Labiau atitolinus seno kontūro aprėptis nėra apribota metrais. Ties 2 px/m du seni išoriniai brūkšniai galėjo uždengti rytinės zonos kraštą. Jų centrų atstumai iki ribos yra 0,921 ir 0,925 m. K4 naujo išorinio brūkšnio kraštas lieka bent už 0,846 m. Mažajame kieme atstumas iki naujo brūkšnio viršija 40 m.

Registro leidimas apima tik nurodytą failų porą ir tikslų atšaukimą. Visi nauji metriniai brūkšniai tikrinami įprastai. Patikrintos abi keitimo kryptys ir tikslus ankstesnio failo atkūrimas. Istorinis preview.py skirtas paleisti iš K3b versijos su pirminiu pasiūlymu LF formatu.

## Peržiūra

[Paskelbta versija](https://github.com/EdgarasPet/ravylume-kvartalo-planas/actions/runs/48585167136) · c67e7cd · [šeši vaizdai](live.jpg) · [tako jungtis](live-jungtis.jpg).

Viešas SVG sutampa su K4 pagal SHA-256. Chrome 1050 × 740. Viešo ir vietinio plano šeši kadrai sutapo baitas į baitą. Kameros pagal vaizdų eilę nuo viršaus kairėje, x, y, plotis, aukštis

    -94.687568,114.07,295.135135,208
    33.493243,154,61.013514,43
    -13.331081,228,49.662162,35
    58.547297,188,97.905405,69
    83.195946,188,15.608108,11
    5.398649,252,75.202703,53

83 bortelių mastelio pakeitimas vertinamas 9/10. Bendrame vaizde sumažėjo juodų rėmų aplink želdynus ir vietų eiles, priartinus matosi betoninių dalių ritmas. Perėjos prieiga, takai, įvažos ir vietų ženklinimas liko laisvi. Smulkus trūkumas – šviesių trinkelių ir betono kontrastas. Visas kvartalas 8,7/10. K lieka atviras. Prie P rodyklės įstrižo tako kraštai vis dar skirtingi. Chrome patikra ties (524,266) identifikavo saugomą maxima-east-parking bortą `161d38cf-bd60-4e94-ace0-9d7a17491f85` su 5,4 ir 3,1 px kontūrais. Jo keitimas reikalauja atskiros peržiūros.

GitHub Linux patikros praėjo. Vietoje 172 iš 173 Python testų praėjo, vieną simbolinės nuorodos testą sustabdė Windows teisės (1314). Visos 16 peržiūros programos patikrų grupių praėjo.

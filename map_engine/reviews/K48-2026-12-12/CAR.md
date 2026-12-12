# K48 · D aikštelės automobilių manevrai

Į tris eiles plane telpa 21, 8 ir 6 statmenos 2,50 × 5,10 m vietos. [Patikros rezultatai](parking48-both-verify.json) apima 18 vietinių įvažiavimų ir išvažiavimų. Patikrintos keturios vietos vakariniame eilės gale ir visos 14 vietų šiaurės rytuose. Likusių 17 vakarinės eilės vietų manevrai čia atskirai nemodeliuoti.

## Kas patikrinta

- Pagal [F archyvą](../F-network-model-2026-12-09/README.md) atkurti 64 maršrutai ir 57 jų jungtys. Patikrintos galinės pozos ir susikirtimai su trimis K48 eilėmis. Šešiems pakeistiems maršrutams papildomai tikrinta visa laisva danga ir atbulinės eigos ribos.
- Patikrinta, ar maršrutų ir visų 18 manevrų metu išplėstas kėbulas neįsiterpia į taką tarp eilių (`k48-liepojos-approach`). Ataskaitos `expanded_body_gap` reikšmės rodo likusį tarpą jau pridėjus kėbulo atsargą.
- Ankstesnė bandomoji sustojimo vieta `D_W_N` pateko į naują eilę. Atvykimo pabaiga ir išvykimo pradžia kartu perkeltos 3,109 m į pravažiavimą, kryptis išlaikyta. [Pakeistos valdymo atkarpos](parking48-both-controls.json) taikomos archyvo kopijai atmintyje.
- Vietinis 4,50 × 1,80 m automobilio bandymas prasideda pravažiavime. Automobilis įsuka atbulomis ir išvažiuoja pirmyn ta pačia trajektorija. Kitos vietos laikomos užimtomis. Mažiausias galinio tilto posūkio spindulys 4,20 m. Visas kėbulo kontūras išplėstas po 11,2 cm, padėtys tikrintos ne didesniu kaip 1 cm žingsniu.

Tai statinis 2D geometrijos bandymas. Kitų objektų ribos paimtos iš F archyvo. Nevertinti veidrodžiai, judančios kliūtys ar realus ženklinimas. Bandymas nepatvirtina eismo saugumo ar atitikties teisės aktams.

## Pakartojimas

Repozitorijos šaknyje su Python, NumPy ir Shapely 2.x paleisti šią komandą. Rezultatą lyginti su išsaugota ataskaita pagal keturių kontūrų kontrolines sumas ir patikrų būsenas.

```powershell
New-Item -ItemType Directory -Force .map-work | Out-Null
python map_engine/reviews/K48-2026-12-12/parking48-both-verify.py --svg planas/map.svg --output .map-work/parking48-replay.json
```

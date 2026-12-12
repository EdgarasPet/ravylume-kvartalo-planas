# K61 · Devyni vakarinės eilės manevrai

**Visos devynios kelionės telpa pagal bandomąją geometriją.** Patikrintas K61 planas `21485d8202b50fcf53f48afb95273cccad7eee547782f296dc86fcaf75fc5822`. Automobilis iš gatvės pro šiaurinius vartus atvažiuoja į aikštelę, atbulomis įsuka į vieną iš vietų SW-11–SW-19, iš jos išvažiuoja pirmyn ir pro šiaurinius vartus grįžta į gatvę. Kitų vietų plotai lieka užimti.

[K49 patikra](../K49-L-2026-12-12/stop_parking.py) toliau pažymi visas devynias išimtis. [F scenarijuje](../F-network-model-2026-12-09/tools/assemble_final.py#L31) atbulinė eiga buvo tikrinama dviejose atskirose zonose ties eilės galais. Vidurinės eilės dalies jos neapima. Iš 940 kėbulo padėčių įvažiuojant atbulomis už šių zonų ir tikslinės vietos ribų pateko po 921 padėtį SW-11–SW-16, 860 SW-17, 647 SW-18 ir 481 SW-19.

[Papildomame bandyme](sw_replay.py) kiekvienai vietai skirta atskira **hipotetinė** 12,50 × 5,50 m atbulinės eigos zona. Ją apriboja laisva pravažiavimo danga. Atveriama tik bandomoji vieta su 1,2 mm sujungimo atsarga ties jos anga. Už šių zonų ribų nepateko nė viena iš 9 × 940 padėčių. Išvykstant nuo šiaurinio eilės galo galiojo ankstesnė F zona. Patikrintos ir keturios skiriamosios linijos, naujoji salelė su 8 cm krašto atsarga bei dabartinės pėsčiųjų dangos ir kliūtys.

Naudotas 4,50 × 1,80 m modelis su 11,2 cm atsarga aplink kėbulą, 4,20 m mažiausiu galinio tilto posūkio spinduliu ir iki 1 cm žingsniu. Tai statinė 2D patikra be veidrodžių, kitų judančių automobilių ir pėsčiųjų. Bandomosios zonos nekeičia F taisyklių. Prieš taikant jas eismo modelyje dar reikia patvirtinti judėjimo kryptis ir atbulinės eigos ribas.

Paleisti iš projekto šaknies. Kitam planui galima nurodyti `--svg kelias/iki/map.svg`.

```powershell
python map_engine/reviews/K61-2026-12-12/sw_replay.py
```

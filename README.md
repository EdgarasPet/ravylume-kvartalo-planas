# RAVYLUME · Liepojos kvartalo 2D planas

[Atverti paskelbtą planą](https://edgaraspet.github.io/ravylume-kvartalo-planas/)

Šios saugyklos `main` šaka yra viešo plano šaltinis. Ankstesnę paskelbtą būseną galima rasti „Git“ istorijoje pagal versijos numerį arba pakeitimo identifikatorių.

| Failas | Paskirtis |
| --- | --- |
| `index.html` | Redaktorius, pradinis brėžinys, vaizdo sluoksniai ir asmeninių pataisų saugojimas |
| `pakopos-ir-iejimai-25-etapas.focus.js` | Aktualios geometrijos ir atvaizdavimo pataisos, paskutinės pataisos kameros koordinatės. Istorinis failo vardas naudojamas ir atvertuose skirtukuose |
| `atlasas-vietinei-patikrai.jpg` | Vietinio atlaso vaizdas kontūrams palyginti |
| `polygon-clipping-0.15.7.js` | Fiksuota daugiakampių operacijų bibliotekos versija |
| [Aikštelių DNR](PARKING-DNA.md) | Projektavimo taisyklės, matmenų prielaidos ir sprendimų istorija |
| [Vietų patikros](MAP-WORK-QUEUE.md) | Vietos šaltiniai, patvirtintos detalės ir likę klausimai |
| `tests/parking-dna.test.cjs` | Geometrijos, pravažiavimo ir ankstesnių pataisų regresijos patikros |
| `scripts/build_pages.py` | Paruošia leidinio failus ir įrašo versiją jau atvertų skirtukų atnaujinimui |
| `.github/workflows/pages.yml` | Paleidžia testus ir paskelbia sėkmingai paruoštą leidinį |

## Pataisos eiga

1. Vietą sutikrink su atlasu ir patikrų žurnalu. Atskirai užrašyk išmatuotą geometriją ir projektines prielaidas.
2. Keisk konkretų objektą. Patikrink jo jungtis su gretima danga, bortais ir praėjimais. Aikštelėms naudok esamą profilio skaičiavimą.
3. Iš saugyklos šaknies vykdyk `node tests/parking-dna.test.cjs`. Paleidęs `python -m http.server 8000`, atverk planą ties taisoma vieta ir patikrink bendrą bei priartintą vaizdą.
4. Jei keitėsi geometrija, nukreip kamerą į pataisytą vietą. Išsaugok ankstesnių brėžinių suderinamumą. Įkėlus į `main`, patikrink „Publish map“ rezultatą ir viešą adresą.

Leidiniui naudojami keturi lentelėje nurodyti žemėlapio failai. Surinkimo metu sukuriama ir versijuota pataisų scenarijaus kopija. Vietinis `public/` yra atkuriamas rezultatas. Originalūs matavimai, naudotojo JSON eksportai ir 3D „Studio“ projektai tvarkomi atskirai.

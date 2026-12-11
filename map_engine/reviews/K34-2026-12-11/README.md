# Dviračių pervažų dangų jungtys

2026-12-11. Kairėje ankstesnis planas, dešinėje patikrintas variantas `67acf8a62362d5c411ca5e7109c5d80865485ea69df85e0b7ebe9c43e49a5358`. Naudotas 2026-12-10 leidimas kartotinėms šio kvartalo 2D pataisoms. [12 palyginimo kamerų](poses34.json) ir [skaičiavimai metrais](metrics34.json).

![Išlenktas pervažos kraštas ir abu borto galai](proof34-0.jpg)
![Išsišakojimas ir abi pietinės angos](proof34-1.jpg)
![Borto užbaigimai prie gatvės](proof34-2.jpg)
![Visas pervažų išdėstymas ir gretimos dangos](proof34-3.jpg)

Pietiniame kvartalo pakraštyje randama kiekvienos iš trijų pervažų angų atitinkama gatvės riba. Angos galai turi sutapti su viena gatvės riba 3 mm tikslumu. Iš dviejų galimų kontūro atkarpų pasirenkama trumpesnė, patikrinamas jos ilgis ir nuokrypis. Danga ties pažymėtais galais pratęsiama iki esamo brėžinio 15 cm pločio borto išorinės briaunos. Borto matmuo paimtas iš modelio. Nuleidimo aukštis ir dangos medžiaga vietoje nematuoti. Naudojamos jau turimos Shapely poslinkio ir sankirtos funkcijos. [Poslinkio aprašas](https://shapely.readthedocs.io/en/2.1.2/reference/shapely.buffer.html).

Vienai angai reikia 13 gatvės taškų. Ankstesnė tiesė nuo lanko nutoldavo 11,89 cm. Kitose dviejose angose nuokrypiai buvo 1,65 cm ir 0,10 cm. Pritaikant pakeistos tik sugeneruotos dangos. Gatvės, zebro, kvadratų ir bendro tako ašies geometrija išlaikyta. Patikra atmeta raudonos dangos užėjimą ant balto ženklinimo. Testai apima išgaubtą, įgaubtą, abiem kryptimis aprašytą ir nesutampančią jungtį.

Šių trijų jungčių vizualinis vertinimas 9/10. Nuotraukoje matytas trinkelių pleištas ir skersinis bortas pašalinti, o šaligatvių kraštai ties angomis išliko. Bendrai trasai tebėra aktualus ankstesnis septynių mažo spindulio intervalų patikrinimas vietoje. Kitas žingsnis – patikrinti kitas kvartalo dangų jungtis pagal tą patį gatvės krašto kriterijų.

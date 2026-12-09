# F: paieškos ir nepriklausomos patikros duomenų sutartis

## Nekintanti bazė ir modeliai

Bazinė SVG SHA256: `ebc810d1217f27d06023dad09c126316a421dad882a774f9b5ed62bfd6f75779`.
Geometrijos paketą ir kiekvieną trajektorijų rinkinį susieti su konkrečiu SVG SHA ir geometrijos paketo SHA. Po bet kokio aktualios ribos pakeitimo prieš priėmimą atkurti ir tikrinti to pakeitimo geometriją.

Trys root patvirtinti modeliai yra `vehicle-dimensions.json`. Jame atskirtas kėbulo plotis nuo konservatyvaus veidrodžių apvalkalo. RIGID 2,80 m veidrodžių plotis ir abiejų didesnių transportų galinės ašies spinduliai yra projektinės prielaidos. Joks šis modelis savaime nėra vietinės šiukšliavežės ar krano sertifikuotas modelis.

Visi taškai perduodami SVG pasaulio metrais: x į rytus, y į pietus, kampas radianais nuo +x; teigiama kryptis pasisuka link +y. Nereikia mišrių UV koordinačių viename faile. Jei paieška veikia UV sistemoje, pateikti tikslų transformą ir jau perskaičiuotas pasaulio pozas.

## `geometry.json`

Reikalingi laukai:

- `schema_version`, `map_sha256`, `units`, `coordinate_frame`, `geometry_sha256` arba išorinio manifesto SHA.
- `drivable_multipolygon`: poligonų sąrašas, kiekvienas `[outer_ring, hole1, ...]`, kiekvienas žiedas taškų `[x,y]` sąrašas. Žiedai uždari; išoriniai ir vidiniai žiedai nesupainiojami. Kelio riba fizinė / projektinė, ne vien bet kokios šviesios dangos dažo ribos kopija.
- `drivable_components`: atskiros semantiškai leidžiamos dangos su `id`, `source_object_ids`, `source_status`, `role`, `multipolygon`, `extraction_method`, `uncertainties`. Sąjunga turi atkurti tikrintą važiuojamą sritį.
- `obstacles`: kiekvienas su `id`, `kind`, `source_object_ids`, `source_status`, `multipolygon`, `height_status`, `collision_policy`. Atskirti pastato / stogo projekciją, veją, bortą, konteinerį, stovėjimo vietą ir kitą kliūtį.
- `bays`: visų aktualių stovėjimo vietų tikslūs kontūrai ir ID. Užimtumas gaunamas iš atskiro scenarijaus, ne iš tuo metu nupieštų automobilių skaičiaus.
- `portals`: tikros įvažos ir vidiniai jungimo mazgai; kiekvienas turi `id`, liniją / sritį, leidžiamų krypčių sektorius, `source_status`, šaltinio nuorodas ir klausimus. Vienu tašku susiliečianti kelio sąjunga dar nėra pravažiuojama jungtis.
- `crossings`: tiksliai apibrėžtos leidžiamos takų / dviračių tako sankirtos. Visas pėsčiųjų tinklas negali automatiškai tapti važiavimo danga. F patikra jų nepaskelbia laisvais nuo pėsčiųjų.
- `service_stops`: pristatymo ir konteinerių gatvės pusės sustojimo vietos; pradžioje pakanka sustojimo pozos ir geometrinio apvalkalo, su atskiru `lifting_operation_checked:false`.
- `excluded_unknown_areas`: neužtikrinti praėjimai po stogais, nepatvirtintos įvažos ir kitos vietos, kurių solveris negali priskirti laisvai erdvei.

Kiekvienas iš NSS linijos išvestas fizinis bortas turi turėti atskirą metrinės ribos pagrindą arba aiškią projektinę prielaidą. Pikselio pločio `stroke-width` negalima pavadinti metrais. SVG apskritimo clipping yra vaizdo apribojimas, ne tikra siena; išorinio gatvės privažiavimo vertinimui reikia šaltiniais pagrįsto konteksto, o ne pratęsti dangą pagal spėjimą.

## `scenario.json`

- `id`, `geometry_sha256`, `vehicle_id`, `vehicle_model_sha256`.
- `occupied_bay_ids`, `vacant_bay_ids`, `occupancy_policy`.
- Per tinklo / serviso trasą visos galiojančios parkavimo vietos laikomos užimtomis. Parkavimo trasoje vienintelė išimtis yra tikrinama tikslinė vieta; išvykimas prasideda toje pačioje pasiektoje stovėjimo pozoje.
- `active_obstacle_ids`, `allowed_crossing_ids`, `service_stop_id`, `required_route_ids`.
- `clearance_reserve_m`: skaitinė iš anksto nurodyta projektinė atsarga; pradinis palyginamas siūlymas 0,10 m visiems trims modeliams. Ji nėra teisinis minimumas. Keisti atsargą po nesėkmės galima tik kaip naują aiškiai pažymėtą scenarijų, ne tyliai.
- `limitations`: pilni vietų stačiakampiai modeliuoja užimtumą tik su prielaida, kad automobiliai laikosi šių kontūrų; durys, neteisingai pastatyti automobiliai ir nežinomi veidrodžių išsikišimai savaime neįtraukti.

## `routes.json`

Kiekviena trasa:

- `id`, `scenario_id`, `from_portal_id`, `to_portal_id` arba `to_service_stop_id`, `vehicle_id`.
- `start_pose_world`: `[rear_axle_x,rear_axle_y,heading_rad]`.
- `controls`: sąrašas objektų su `signed_distance_m`, `curvature_per_m`, `stop_before`, `label`. Teigiamas atstumas pirmyn, neigiamas atgal. Kreivumas yra `d(heading)/d(signed_distance)`.
- `recorded_endpoint_poses_world`: kiekvieno segmento galinės ašies poza, pirmasis elementas sutampa su pradžia. Patikra nepriklausomai atkuria visus taškus pagal kontrolinius dydžius.
- `goal`: tikslinė poza arba tiksliai apibrėžta sritis ir kampų intervalas, `position_tolerance_m`, `heading_tolerance_rad`, `required_final_gear`. Patikra tikrina kampo skirtumą mod 2π; vien `sin(heading)=0` nėra pakankama, nes leidžia abi priešingas kryptis.
- `linked_route_ids`: jei trasa tęsia seną A/B manevrą. Gretimų dalių galinės ašies pozos turi sutapti iki 1e-6 m ir 1e-6 rad arba būti sujungtos papildoma atskirai patikrinta trajektorija. Artimi pradžios / pabaigos taškai be jungties nėra įrodymas.
- `search_result`: `witness_found`, `search_exhausted`, `invalid_start`, `invalid_goal`, `source_unknown`.
- `search_limits`: žingsnis, kampų tinklelis, kreivumų pasirinkimas, mazgų limitas, krypties pakeitimų limitas, laiko limitas, heuristikos koeficientas. Nerasta diskreti trasa nėra matematinio neįmanomumo įrodymas.

## Nepriklausomos patikros išvestis

- Šaltinio, modelio ir geometrijos SHA, patikros kodo SHA.
- Pradinės / galutinės pozos galiojimas ir kontrolinių segmentų rekonstrukcijos paklaida.
- `max_abs_curvature`, `curvature_limit_passed`; jokios trajektorijos kreivumas negali viršyti `1/Rrear`.
- Visos krypties ir vairo kampo kaitos. Kai vairo sukimo greitis nemodeliuotas, kiekviena momentinė kreivumo kaita turi reikšti aiškiai nurodytą sustojimą; toks liudijimas nevadinamas sklandžiu nepertraukiamu važiavimu.
- Trajektorijos ilgis, atbulinių atkarpų ilgiai ir didžiausia viena atbulinė atkarpa, krypties pakeitimų skaičius.
- Visas konservatyvus transporto apvalkalas tikrinamas daugiakampių skirtumu / sankirtomis. Įgaubtam kelių tinklui vien kampų buvimo važiuojamoje srityje nepakanka. Skylės ir žalių salelių vidus negali dingti naudojant bendrą bbox ar convex hull.
- Ne retesnė nei 0,01 m galinės ašies diskretizacija, įtraukiant abiejų galų pozas. Tarpinių pozų priedas kiekvienam segmentui bent `(1 + rho_max * abs(kappa)) * ds/2 + epsilon`, kur `rho_max` yra labiausiai nutolusio jau atsarga išplėsto apvalkalo kampo atstumas nuo galinės ašies. Galima naudoti kitą teisingą sertifikuojantį apvalkalą, bet pateikti jo formulę ir ribą.
- Bent `outside_drivable_area_m2`, `collision_area_m2` pagal kliūties ID, mažiausia patikrinta atsarga ir pirmi pažeidimo taškai. Skaitinė geometrijos tolerancija negali paslėpti tikros ribos perkirpimo.
- Išsaugotas apvalkalo multipolygon arba pakankami kontroliniai duomenys jo atkūrimui; diagnostinis brėžinys rodo visą transporto kūną, ne vien ašies liniją.
- `passed` leidžiama tik kai visi būtini aukščiau nurodyti kriterijai tenkinami. `unverified` ir `search_exhausted` nėra `passed` sinonimai.

## Baigtiniai F priėmimo kriterijai

1. Prieš galutinę paiešką užfiksuotas baigtinis visų deklaruojamų jungčių sąrašas: abi realios įvažos, vidiniai A/B/C/D/E atsišakojimai, visi deklaruojami aklini galai, krovos prieigos taškas ir konteinerių sustojimo taškai. Kiekvienas turi modelį ir reikalaujamą judėjimo kryptį. Nenumatyti nauji keliai nepriskiriami savaime.
2. CAR kiekvienai deklaruojamai jungčiai turi vientisą atvykimo ir išvykimo liudijimą, sujungtą su atitinkamais senais A/B vidiniais manevrais. Terminalo apsisukimai turi prasidėti ir baigtis pasiekiamu koridoriaus mazgu. Jei skelbiama visų vietų prieiga, kiekviena vieta turi savo įrodymą arba tikslią patikrintą geometrinės ekvivalencijos redukciją; B dviejų vietų patikra to nepakeičia.
3. LCV/RIGID turi atvykimo liudijimus iš abiejų tikrų įvažų į sutartas krovos prieigos ir konteinerių sustojimo pozas, naudojant tikslų šiaurinį kirtimą ir šaltiniais patvirtintą išorinės įstrižinės aikštelės ryšį su pietine gatve. Išvykimas gali būti bendras iš tos pačios faktiškai pasiektos aptarnavimo pozos į tikrą South/Main arba LOCAL_S_OUT portalą; grįžimas per tuos pačius vartus ar būtinai į MainNE nereikalaujamas. Visos netikslinės stovėjimo vietos užimtos. Konkretus vidinės vakarinės aikštelės pėsčiųjų, pakopų ir sienelių mazgas nėra automobilinis pravažiavimas; atskira išorinė juosta su juo nesutapatinama. Už žemėlapio ribos kelionė nepatikrinta, centrinės ištisinės galų ties clipping apvažiuoti negalima.
4. Sustojimo metu visas modelio apvalkalas telpa nurodytoje leidžiamoje srityje, nekerta užimtų vietų ar stacionarių kliūčių. Jeigu aptarnavimas laikinai užblokuoja vienintelį pravažiavimą, tai aiškiai pažymėta operacine priklausomybe ir nevadinama nepriklausoma nuolat pralaidžia jungtimi.
5. Konteinerių privažiavimas / sustojimas ir tikras kėlimo darbas vertinami atskirai. Kol nėra konkretaus konteinerio / transporto / krano duomenų, iš važiavimo PASS negalima daryti kėlimo PASS. Aiškiai nustatyta fizinė kėlimo kliūtis negali būti paslėpta vien šia apimties pastaba.
6. Visoms reikalaujamoms trasoms nepriklausoma tęstinio apvalkalo patikra praeina tame pačiame galutiniame geometrijos modelyje. Paieškos neradimo atvejai išvardyti; esminė neišspręsta reikalaujama jungtis palieka F atvirą, kol pataisyta geometrija arba realiais šaltiniais patikslinta pati deklaruojama jungtis.
7. Vizualiai peržiūrėtas visas F tinklas ir kiekviena artimiausios kliūties / krypties keitimo vieta, rodant užimtus parkingus ir realius transporto gabaritus. Nėra klaidingų važiavimo rodyklių per stogą, želdyną ar nepatvirtintą įvažą.
8. Jeigu SVG keičiamas, išsaugoti A–E priimti objektai ir atlikta įprasta draft/diff/check/pritaikymo bei gyvos peržiūros grandinė. Jei taisyti SVG nereikia, F gali baigtis konkrečiu pagrįstu tinklo auditu; vien žemėlapio kosmetinis pakeitimas nėra būtinas rezultatas.

Šie kriterijai apibrėžia baigtinę geometrinę projekto patikrą. Jie nesukuria neprašytų teisinių reikalavimų, negarantuoja dinaminio eismo saugos ar nepamatuotų vertikalių tarpų.

## Šaltiniais pagrįsta apimties pataisa

Galutinis2026-12-09root sprendimas atkuria didžiųjų modelių atvykimą iš abiejų realių įvažų. Ankstesnė platesnė north/south nesujungimo hipotezė buvo klaidinga: ji supainiojo konkretaus vidinio parkingo akligatvį su atskira išorine įstrižine juosta. Nepriklausomai patvirtintas4,845482 m bendras248595/493181 kraštas ir tikra antroji zebra. Istorinės sutartys išsaugotos v1/v2 failuose; tikslus pakeitimų įrašas yra `source-connectivity-correction.json`. Root patvirtino64 pagrindinių reikalaujamų trasų / kompozicijų apimtį, įskaitant keturis papildomus north LCV/RIGID atvykimus į dvi aptarnavimo vietas. Helper segmentų skaičius nėra priėmimo balas.

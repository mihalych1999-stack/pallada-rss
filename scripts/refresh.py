"""Build a validated Pages RSS artifact; deploy only after this succeeds."""
import gzip
import hashlib
import io
import json
import re
import urllib.error
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
import rss_feed as rss

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'public'
FEED_ORIGIN='https://rss.pallada-n.ru'

EDITORIAL_POLICY = {"version":1,"default":"exclude_pending_full_text_review","criteria":"Large industrial project; integrated engineering system, interfaces, commissioning and operational result. No isolated component, cosmetic repair, domestic/sauna/pool topic. Title keywords are insufficient.","approvedSources":["https://pallada-n.ru/novosti/gazifikaciya-proizvodstvennoy-pekarni-veseloe","https://pallada-n.ru/novosti/elektrosnabzhenie-logisticheskogo-centra-veseloe","https://pallada-n.ru/novosti/membrannaya-krovlya-skladskogo-kompleksa-loo","https://pallada-n.ru/novosti/gazopotreblenie-prachechnoy-solokhaul","https://pallada-n.ru/novosti/gazosnabzhenie-skladskogo-kompleksa-khosta","https://pallada-n.ru/novosti/monolitnyy-korpus-avtobusnogo-depo-mamayka","https://pallada-n.ru/novosti/gazosnabzhenie-asfaltobetonnogo-zavoda-veseloe","https://pallada-n.ru/novosti/gazosnabzhenie-okrasochnogo-ceha-kudepsta","https://pallada-n.ru/novosti/gazosnabzhenie-obzhigovogo-ceha-macesta","https://pallada-n.ru/novosti/vodosnabzhenie-rybnogo-ceha-solokhaul","https://pallada-n.ru/novosti/krovlya-holodnogo-sklada-veseloe","https://pallada-n.ru/novosti/gazosnabzhenie-liteynogo-ceha-solokhaul","https://pallada-n.ru/novosti/gazosnabzhenie-sushilnogo-ceha-khosta","https://pallada-n.ru/novosti/elektrosnabzhenie-holodilnogo-terminala-mamayka","https://pallada-n.ru/novosti/monolitnyy-raspredelitelnyy-sklad-mamayka","https://pallada-n.ru/novosti/krovlya-ceha-shedovye-fonari-solokhaul","https://pallada-n.ru/novosti/gazosnabzhenie-rybokoptilnogo-ceha-loo","https://pallada-n.ru/novosti/otoplenie-proizvodstvennogo-angara-veseloe","https://pallada-n.ru/novosti/gazosnabzhenie-parovoy-kotelnoy-pishchekombinata-veseloe","https://pallada-n.ru/novosti/monolit-ispytatelnogo-centra-sirius","https://pallada-n.ru/novosti/gazosnabzhenie-kogeneracionnogo-energobloka-adler","https://pallada-n.ru/novosti/elektrosnabzhenie-avtomatizirovannogo-sklada-adler","https://pallada-n.ru/novosti/ventilyaciya-hlebopekarnogo-ceha-sochi","https://pallada-n.ru/novosti/gazosnabzhenie-ceha-obzharki-kofe-sirius","https://pallada-n.ru/novosti/vodopodgotovka-konditerskogo-ceha-sochi","https://pallada-n.ru/novosti/vakuumnaya-krovlya-skladskogo-kompleksa-sirius","https://pallada-n.ru/novosti/krovlya-holodilnogo-terminala-paroizolyaciya-sochi","https://pallada-n.ru/novosti/monolitnyy-silosnyy-korpus-melnichnogo-kompleksa-adler","https://pallada-n.ru/novosti/krovlya-logisticheskogo-centra-sifonnyy-vodostok-adler","https://pallada-n.ru/novosti/gazosnabzhenie-termicheskogo-ceha-rekuperativnye-gorelki-sirius","https://pallada-n.ru/novosti/elektrosnabzhenie-proizvodstvennogo-ceha-trolleynyy-tokopodvod-dagomys","https://pallada-n.ru/novosti/gazosnabzhenie-promkompleksa-podogrev-gaza-loo","https://pallada-n.ru/novosti/vodosnabzhenie-logisticheskogo-terminala-uf-adler","https://pallada-n.ru/novosti/fibrocementnaya-krovlya-remontnogo-ceha-adler","https://pallada-n.ru/novosti/gazosnabzhenie-promparka-podzemnaya-kolcevaya-set-sirius","https://pallada-n.ru/novosti/krovlya-promkorpusa-indukcionnoe-kreplenie-membrany-loo","https://pallada-n.ru/novosti/ventilyaciya-galvanicheskogo-proizvodstva-mokraya-ochistka-adler","https://pallada-n.ru/novosti/gazosnabzhenie-raspredcentra-keramicheskie-izluchateli-adler","https://pallada-n.ru/novosti/elektrosnabzhenie-pishchevogo-ceha-dugovaya-zashchita-adler","https://pallada-n.ru/novosti/ventilyaciya-chistyh-pomeshcheniy-proizvodstva-ffu-sirius","https://pallada-n.ru/novosti/gazosnabzhenie-upakovochnogo-proizvodstva-termicheskiy-okislitel-sirius","https://pallada-n.ru/novosti/ventilyaciya-stolyarnogo-ceha-centralnaya-aspiraciya-dagomys","https://pallada-n.ru/novosti/gazosnabzhenie-linii-podgotovki-metalla-pogruzhnoy-nagrev-sochi","https://pallada-n.ru/novosti/teplosnabzhenie-promkorpusa-membrannaya-degazaciya-dagomys","https://pallada-n.ru/novosti/gazosnabzhenie-okrasochnoy-linii-kataliticheskaya-sushka-adler","https://pallada-n.ru/novosti/ventilyaciya-logisticheskogo-kompleksa-adsorbcionnoe-osushenie-loo","https://pallada-n.ru/novosti/elektrosnabzhenie-proizvodstva-korrekciya-provalov-napryazheniya-adler","https://pallada-n.ru/novosti/gazosnabzhenie-stekolnogo-ceha-kislorodno-toplivnyy-nagrev-khosta","https://pallada-n.ru/novosti/protivopozharnaya-zashchita-robosklada-snizhenie-kisloroda-sochi","https://pallada-n.ru/novosti/elektrosnabzhenie-avtosklada-rekuperativnye-privody-khosta","https://pallada-n.ru/novosti/gazosnabzhenie-keramicheskogo-proizvodstva-rolikovaya-pech-sirius","https://pallada-n.ru/novosti/elektrosnabzhenie-transportnoy-linii-beskontaktnoe-pitanie-dagomys","https://pallada-n.ru/novosti/gazosnabzhenie-proizvodstvennogo-kompleksa-regazifikaciya-spg-loo","https://pallada-n.ru/novosti/gazosnabzhenie-pishchevogo-proizvodstva-termomaslyanyy-nagrev-sochi","https://pallada-n.ru/novosti/otoplenie-logisticheskogo-kompleksa-elektrodnaya-kotelnaya-adler","https://pallada-n.ru/novosti/krovlya-proizvodstvennogo-korpusa-sendvich-paneli-sirius","https://pallada-n.ru/novosti/gazosnabzhenie-pekarnogo-kompleksa-gazoduvnaya-stanciya-adler","https://pallada-n.ru/novosti/elektrosnabzhenie-promyshlennoy-prachechnoy-aktivnyy-filtr-adler","https://pallada-n.ru/novosti/krovlya-logisticheskogo-terminala-zaderzhanie-stoka-dagomys","https://pallada-n.ru/novosti/krovlya-proizvodstvennogo-korpusa-protivopozharnye-poyasa-loo","https://pallada-n.ru/novosti/gazofikaciya-ispytatelnogo-korpusa-gorelochnye-stendy-sochi","https://pallada-n.ru/novosti/gazosnabzhenie-korpusa-maloshumnoe-reducirovanie-adler","https://pallada-n.ru/novosti/teplosnabzhenie-proizvodstva-kotelnaya-na-shchepe-sirius","https://pallada-n.ru/novosti/ventilyaciya-ceha-lazernoy-rezki-sochi","https://pallada-n.ru/novosti/ventilyaciya-zaryadnoy-tyagovyh-akkumulyatorov-khosta","https://pallada-n.ru/novosti/gaz-logisticheskogo-kompleksa-rezervnaya-elektrostanciya-sirius","https://pallada-n.ru/novosti/ventilyaciya-centra-additivnogo-proizvodstva-dagomys","https://pallada-n.ru/novosti/teplosnabzhenie-korpusa-utilizaciya-tepla-kompressornoy-sochi","https://pallada-n.ru/novosti/gaz-zernosushilnogo-kompleksa-sochi","https://pallada-n.ru/novosti/ventilyaciya-pererabotki-organiki-bioochistka-adler","https://pallada-n.ru/novosti/elektrosnabzhenie-konditerskogo-proizvodstva-obogrev-sochi","https://pallada-n.ru/novosti/gaz-pishchevogo-proizvodstva-pryamoy-nagrev-vody-adler","https://pallada-n.ru/novosti/ventilyaciya-syrodelnogo-ceha-tekstilnye-raspredeliteli-loo","https://pallada-n.ru/novosti/krovlya-proizvodstva-zenitnye-fonari-sochi","https://pallada-n.ru/novosti/elektrosnabzhenie-logistiki-zonnaya-selektivnost-adler","https://pallada-n.ru/novosti/gaz-tekstilnogo-ceha-opalivanie-khosta","https://pallada-n.ru/novosti/krovlya-promkorpusa-himicheski-stoykie-listy-adler","https://pallada-n.ru/novosti/ventilyaciya-lakirovochnogo-proizvodstva-ceolitovyy-koncentrator-sirius","https://pallada-n.ru/novosti/ventilyaciya-ammiachnoy-holodilnoy-mashinnoy-sochi","https://pallada-n.ru/novosti/elektrosnabzhenie-terminala-ognestoykie-kabelnye-sistemy-khosta","https://pallada-n.ru/novosti/gazosnabzhenie-pechnogo-ceha-regenerativnyy-nagrev-sirius","https://pallada-n.ru/novosti/vodootvedenie-transportnogo-centra-otdelenie-vklyucheniy-sochi","https://pallada-n.ru/novosti/gazosnabzhenie-asfaltobetonnogo-kompleksa-vtorichnoe-syre-loo","https://pallada-n.ru/novosti/gazosnabzhenie-promkompleksa-teplota-sgoraniya-sochi","https://pallada-n.ru/novosti/vodosnabzhenie-pishchevogo-kompleksa-elektrodializ-adler","https://pallada-n.ru/novosti/monolitnyy-skladskoy-korpus-rulonnoe-armirovanie-dagomys","https://pallada-n.ru/novosti/gazosnabzhenie-promkompleksa-propanovozdushnyy-rezerv-adler","https://pallada-n.ru/novosti/elektrosnabzhenie-galvanicheskogo-kompleksa-impulsnye-vypryamiteli-loo","https://pallada-n.ru/novosti/krovlya-skladskogo-kompleksa-elastomernaya-membrana-dagomys","https://pallada-n.ru/novosti/rekonstrukciya-krovli-proizvodstva-novyy-kontur-adler","https://pallada-n.ru/novosti/vodosnabzhenie-pischevogo-ceha-parokompressionnaya-distillyaciya-sirius","https://pallada-n.ru/tpost/gazosnabzhenie-termicheskogo-ceha-izolirovannyy-nagrev-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-nalivnogo-terminala-kontrol-zazemleniya-sirius","https://pallada-n.ru/tpost/gazosnabzhenie-proizvodstvennogo-korpusa-parovaya-konversiya-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-rezervnogo-energocentra-nagruzochnye-ispytaniya-sochi","https://pallada-n.ru/tpost/krovlya-logisticheskogo-korpusa-prokatka-kartin-na-ploschadke-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-terminala-indukcionnaya-zaryadka-avtobusov-adler","https://pallada-n.ru/tpost/vodosnabzhenie-pischevogo-ceha-ozonirovanie-vody-sirius","https://pallada-n.ru/tpost/ventilyaciya-konditerskogo-ceha-zhidkostnoe-osushenie-sochi","https://pallada-n.ru/tpost/ventilyaciya-mehanicheskogo-proizvodstva-maslyanyy-tuman-khosta","https://pallada-n.ru/tpost/gazosnabzhenie-pischevogo-proizvodstva-raspylitelnaya-sushka-sirius","https://pallada-n.ru/tpost/pozharotushenie-tehnicheskogo-angara-kompressionnaya-pena-dagomys","https://pallada-n.ru/tpost/elektrosnabzhenie-liteynogo-centra-indukcionnaya-plavka-sirius","https://pallada-n.ru/tpost/gazosnabzhenie-stekloobrabotki-ognevaya-polirovka-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-centra-ispytaniy-ognestoykost-adler","https://pallada-n.ru/tpost/gazosnabzhenie-proizvodstva-rotacionnoe-formovanie-khosta","https://pallada-n.ru/tpost/gazosnabzhenie-termicheskaya-ochistka-podvesov-dagomys","https://pallada-n.ru/tpost/sprinklernoe-pozharotushenie-holodilnogo-sklada-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-promkorpusa-poisk-izolyacii-khosta","https://pallada-n.ru/tpost/elektrosnabzhenie-terminala-kabelnye-barabany-dagomys","https://pallada-n.ru/tpost/teplosnabzhenie-pischevogo-proizvodstva-termokompressiya-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-kompleksa-katodnaya-zaschita-loo","https://pallada-n.ru/tpost/elektrosnabzhenie-promkompleksa-rezistor-neytrali-sirius","https://pallada-n.ru/tpost/gazosnabzhenie-promkorpusa-mobilnyy-kpg-sochi","https://pallada-n.ru/tpost/ventilyaciya-sklada-destratifikaciya-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-svarochnogo-proizvodstva-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-bumazhnogo-proizvodstva-infrakrasnaya-sushka-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-mukomolnogo-ceha-loo","https://pallada-n.ru/tpost/elektrosnabzhenie-ispytatelnoy-laboratorii-adler","https://pallada-n.ru/tpost/krovlya-sklada-antikondensatnyy-sloy-khosta","https://pallada-n.ru/tpost/krovlya-logisticheskogo-korpusa-zaschita-ot-grada-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-kompleksa-obogrev-dlinnyh-truboprovodov-sirius","https://pallada-n.ru/tpost/ventilyaciya-kamneobrabatyvayuschego-ceha-mineralnaya-pyl-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-promkorpusa-ogranichenie-toka-kz-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-uchastka-vysokoskorostnogo-napyleniya-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-terminala-vysokovoltnoe-beregovoe-pitanie-adler","https://pallada-n.ru/tpost/krovlya-proizvodstvennogo-korpusa-legkosbrasyvaemye-paneli-adler","https://pallada-n.ru/tpost/pozharotushenie-iskr-pnevmotransporta-khosta","https://pallada-n.ru/tpost/gazosnabzhenie-avtoparka-komprimirovanie-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-proizvodstva-zashchita-statiki-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-impulsnoy-sushilki-adler","https://pallada-n.ru/tpost/ventilyaciya-proizvodstva-besplamennaya-razgruzka-loo","https://pallada-n.ru/tpost/elektrosnabzhenie-korpusa-gashenie-ferrorezonansa-adler","https://pallada-n.ru/tpost/gazosnabzhenie-plamennaya-aktivaciya-khosta","https://pallada-n.ru/tpost/gazosnabzhenie-kislorodnaya-rezka-dagomys","https://pallada-n.ru/tpost/vodosnabzhenie-kompleksa-vozvrat-energii-loo","https://pallada-n.ru/tpost/gazosnabzhenie-upakovochnogo-kompleksa-termousadochnaya-rama-sirius","https://pallada-n.ru/tpost/zazemlenie-proizvodstvennogo-kompleksa-slaboprovodyaschiy-grunt-dagomys","https://pallada-n.ru/tpost/gazosnabzhenie-teplichnogo-kompleksa-termoobrabotka-substrata-loo","https://pallada-n.ru/tpost/gazosnabzhenie-stekolnogo-kompleksa-otzhig-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-centra-ispytaniy-akkumulyatorov-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-promkompleksa-estakadnyy-perehod-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-instrumentalnogo-ceha-elektroeroziya-loo","https://pallada-n.ru/tpost/elektrosnabzhenie-ceha-elektronnoluchevaya-svarka-adler","https://pallada-n.ru/tpost/rekonstrukciya-krovli-terminala-veter-sirius","https://pallada-n.ru/tpost/monolitnyy-yaycevidnyy-metantenk-ochistnogo-kompleksa-adler","https://pallada-n.ru/tpost/rekonstrukciya-fundamenta-proizvodstvennogo-korpusa-sirius","https://pallada-n.ru/tpost/rekonstrukciya-krovli-sklada-bez-otkrytogo-plameni-sirius","https://pallada-n.ru/tpost/oborotnoe-vodosnabzhenie-proizvodstva-gradirni-dagomys","https://pallada-n.ru/tpost/gazosnabzhenie-ochistnogo-kompleksa-biogaz-adler","https://pallada-n.ru/tpost/ventilyaciya-pticevodcheskogo-korpusa-loo","https://pallada-n.ru/tpost/rekonstrukciya-krovli-ceha-zamena-mokrogo-uteplitelya-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-promparka-uchet-arendatorov-adler","https://pallada-n.ru/tpost/gazifikaciya-promyshlennoy-kotelnoy-zhidkoe-toplivo-khosta","https://pallada-n.ru/tpost/monolitnyy-priemnyy-bunker-predpriyatiya-adler","https://pallada-n.ru/tpost/gaz-kompleksa-obezvrezhivaniya-othodov-dagomys","https://pallada-n.ru/tpost/zamena-nesuschego-nastila-krovli-sklada-adler","https://pallada-n.ru/tpost/dvuhtrubnoe-otoplenie-proizvodstvennogo-korpusa-loo","https://pallada-n.ru/tpost/ventilyaciya-rybopererabatyvayuschego-ceha-sirius","https://pallada-n.ru/tpost/vodosnabzhenie-sortirovochnogo-kompleksa-sirius","https://pallada-n.ru/tpost/ventilyaciya-kompressornogo-korpusa-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-remontnogo-depo-khosta","https://pallada-n.ru/tpost/gaz-izvestkovogo-proizvodstva-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-drobilnogo-kompleksa-dagomys","https://pallada-n.ru/tpost/vozdushnoe-otoplenie-vysotnogo-sklada-sochi","https://pallada-n.ru/tpost/gaz-goryachego-cinkovaniya-loo","https://pallada-n.ru/tpost/elektrosnabzhenie-ochistnogo-kompleksa-sirius","https://pallada-n.ru/tpost/gaz-mineralovatnogo-proizvodstva-sochi","https://pallada-n.ru/tpost/ventilyaciya-vulkanizacionnogo-proizvodstva-adler","https://pallada-n.ru/tpost/monolitnyy-holodilnyy-korpus-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-moechnogo-korpusa-sochi","https://pallada-n.ru/tpost/vodosnabzhenie-betonnogo-zavoda-adler","https://pallada-n.ru/tpost/krovlya-promkorpusa-molniezaschita-sirius","https://pallada-n.ru/tpost/monolitnaya-gradirnya-proizvodstva-dagomys","https://pallada-n.ru/tpost/monolitnaya-konveyernaya-estakada-sochi","https://pallada-n.ru/tpost/gaz-alyuminievogo-liteynogo-kompleksa-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-vodorodnogo-proizvodstva-loo"],"reviewedAt":"2026-11-29","reason":"Full archive scope screening, explicit industrial-project review and public fulltext/canonical/source metadata verification. All47 existing Dzen publications permanently excluded. No latest20 input window. Four new full-text-reviewed systems from native batch 20261128b: warehouse flame-free roof reconstruction, production recirculating cooling water, wastewater biogas preparation and poultry-house tunnel ventilation. Preserve full archive, published-source exclusions and direct-publication mode. Four full-text reviewed integrated industrial systems from 20261129a: factory roof wet insulation replacement, industrial park electricity/metering, boiler-house gas conversion, monolithic receiving hopper. Preserve prior exclusions/archive/direct-publication. Four full-text reviewed integrated industrial systems from 20261129b: industrial waste-complex gas network, warehouse load-bearing roof deck replacement, factory heating conversion, fish-processing ventilation. Preserve all prior source exclusions/archive/direct-publication. Six full-text reviewed integrated industrial/infrastructure systems from20261129c: waste-sorting water, compressor-house ventilation, repair-depot power, lime-production gas, crushing-line power and high-bay warehouse heating. Preserve prior archive/exclusions/source order/direct publication. Six full-text reviewed integrated industrial systems from20261129d: galvanizing gas, wastewater power, mineral-wool gas, rubber-process ventilation, cold-store monolithic construction and wash-area power; material-supply-only MAPEI excluded. Preserve prior archive/exclusions/source order/direct publication. Six full-text reviewed integrated industrial systems from20261129e: concrete-production water, integrated industrial roofing, cooling-tower monolithic shell, conveyor support structure, aluminium foundry gas and electrolytic hydrogen power; public pedestrian transition site-only. Preserve prior archive/exclusions/source order/direct publication.","publishedSources":["https://pallada-n.ru/novosti/basseyn-spa-optovolokonnaya-podsvetka-dagomys","https://pallada-n.ru/novosti/elektrosnabzhenie-rassadnogo-kompleksa-upravlyaemaya-dosvetka-sochi","https://pallada-n.ru/novosti/gazofikaciya-fondohranilishcha-parouvlazhnenie-sirius","https://pallada-n.ru/novosti/hammam-gostinichnogo-kompleksa-paroizolyacionnyy-kontur-khosta","https://pallada-n.ru/novosti/krovlya-obshchestvennogo-korpusa-kontrol-vlazhnosti-sirius","https://pallada-n.ru/novosti/monolitnyy-ochistnoy-korpus-kruglye-steny-sirius","https://pallada-n.ru/novosti/pozharotushenie-stellazhnogo-sklada-esfr-adler","https://pallada-n.ru/novosti/sauna-turisticheskogo-kompleksa-sbornaya-naruzhnaya-kabina-dagomys","https://pallada-n.ru/novosti/vodootvedenie-laboratorii-neytralizaciya-stokov-sochi","https://pallada-n.ru/novosti/vodosnabzhenie-pishchevogo-predpriyatiya-ultrafiltraciya-adler","https://pallada-n.ru/tpost/bannyy-kompleks-teplo-dushevyh-stokov-sirius","https://pallada-n.ru/tpost/basseyn-nemetallicheskoe-armirovanie-sochi","https://pallada-n.ru/tpost/basseyn-predvaritelnoe-udalenie-organiki-adler","https://pallada-n.ru/tpost/basseyn-zaschita-ot-prisasyvaniya-dagomys","https://pallada-n.ru/tpost/elektrosnabzhenie-gostinicy-zaschita-dugi-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-proizvodstva-podavlenie-flikera-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-promkorpusa-obshchaya-dc-set-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-radiokorpusa-ibp-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-steklovarennogo-kompleksa-sochi","https://pallada-n.ru/tpost/gaz-kotelnaya-avtoklavnyy-gazobeton-adler","https://pallada-n.ru/tpost/gaz-liteynogo-proizvodstva-regeneraciya-peska-sochi","https://pallada-n.ru/tpost/gaz-tekstilnogo-proizvodstva-sushilno-shirilnaya-mashina-sirius","https://pallada-n.ru/tpost/gazosnabzhenie-lentochnoy-sushilki-osadka-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-psevdoozhizhennaya-sushka-sirius","https://pallada-n.ru/tpost/kompozitnyy-basseyn-vosstanovlenie-laminata-khosta","https://pallada-n.ru/tpost/krovlya-vertoletnaya-ploschadka-khosta","https://pallada-n.ru/tpost/krovlya-vibroizolirovannye-agregaty-dagomys","https://pallada-n.ru/tpost/mapei-ankerovka-vetroenergeticheskoy-ustanovki-adler","https://pallada-n.ru/tpost/mapei-paluba-plavuchego-restorana-sochi","https://pallada-n.ru/tpost/materialy-mapei-taktilnye-marshruty-sirius","https://pallada-n.ru/tpost/monolitnyy-korpus-podem-stenovyh-paneley-adler","https://pallada-n.ru/tpost/monolitnyy-tehnopark-vysokoprochnye-kolonny-sirius","https://pallada-n.ru/tpost/otoplenie-reabilitacionnogo-korpusa-potolochnye-paneli-adler","https://pallada-n.ru/tpost/pennoe-pozharotushenie-besftornyy-sostav-sochi","https://pallada-n.ru/tpost/rekonstrukciya-bannogo-korpusa-utechki-vozduha-adler","https://pallada-n.ru/tpost/rekonstrukciya-krovli-obsledovanie-drevesiny-adler","https://pallada-n.ru/tpost/rekonstrukciya-parkinga-gidrodemontazh-loo","https://pallada-n.ru/tpost/rekonstrukciya-sauny-semnnye-polki-khosta","https://pallada-n.ru/tpost/rekonstrukciya-slancevoy-krovli-sohranenie-plit-loo","https://pallada-n.ru/tpost/svarochnyy-ceh-centralnaya-vytyazhka-sochi","https://pallada-n.ru/tpost/ventilyaciya-ceha-poroshkovoy-okraski-adler","https://pallada-n.ru/tpost/ventilyaciya-motornogo-ispytatelnogo-korpusa-adler","https://pallada-n.ru/tpost/ventilyaciya-ozonatornoy-vodopodgotovki-dagomys","https://pallada-n.ru/tpost/ventilyaciya-suhogo-uchastka-akkumulyatorov-sirius","https://pallada-n.ru/tpost/ventilyaciya-zernopererabotki-vzryvnaya-razvyazka-sirius","https://pallada-n.ru/tpost/vodosnabzhenie-kampusa-zonalnyy-kontrol-utechek-sirius","https://pallada-n.ru/tpost/vodosnabzhenie-pelletnoe-umyagchenie-sochi","https://pallada-n.ru/tpost/rekonstrukciya-krovli-terminala-veter-sirius","https://pallada-n.ru/tpost/monolitnyy-yaycevidnyy-metantenk-ochistnogo-kompleksa-adler","https://pallada-n.ru/tpost/rekonstrukciya-fundamenta-proizvodstvennogo-korpusa-sirius","https://pallada-n.ru/tpost/gaz-goryachego-cinkovaniya-loo","https://pallada-n.ru/tpost/elektrosnabzhenie-ochistnogo-kompleksa-sirius","https://pallada-n.ru/tpost/gaz-mineralovatnogo-proizvodstva-sochi","https://pallada-n.ru/tpost/ventilyaciya-vulkanizacionnogo-proizvodstva-adler","https://pallada-n.ru/tpost/monolitnyy-holodilnyy-korpus-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-moechnogo-korpusa-sochi","https://pallada-n.ru/tpost/vodosnabzhenie-sortirovochnogo-kompleksa-sirius","https://pallada-n.ru/tpost/ventilyaciya-kompressornogo-korpusa-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-remontnogo-depo-khosta","https://pallada-n.ru/tpost/gaz-izvestkovogo-proizvodstva-sirius","https://pallada-n.ru/tpost/elektrosnabzhenie-drobilnogo-kompleksa-dagomys","https://pallada-n.ru/tpost/vozdushnoe-otoplenie-vysotnogo-sklada-sochi","https://pallada-n.ru/tpost/gaz-kompleksa-obezvrezhivaniya-othodov-dagomys","https://pallada-n.ru/tpost/zamena-nesuschego-nastila-krovli-sklada-adler","https://pallada-n.ru/tpost/dvuhtrubnoe-otoplenie-proizvodstvennogo-korpusa-loo","https://pallada-n.ru/tpost/ventilyaciya-rybopererabatyvayuschego-ceha-sirius","https://pallada-n.ru/tpost/rekonstrukciya-krovli-ceha-zamena-mokrogo-uteplitelya-sochi","https://pallada-n.ru/tpost/elektrosnabzhenie-promparka-uchet-arendatorov-adler","https://pallada-n.ru/tpost/gazifikaciya-promyshlennoy-kotelnoy-zhidkoe-toplivo-khosta","https://pallada-n.ru/tpost/monolitnyy-priemnyy-bunker-predpriyatiya-adler","https://pallada-n.ru/tpost/rekonstrukciya-krovli-sklada-bez-otkrytogo-plameni-sirius","https://pallada-n.ru/tpost/oborotnoe-vodosnabzhenie-proizvodstva-gradirni-dagomys","https://pallada-n.ru/tpost/gazosnabzhenie-ochistnogo-kompleksa-biogaz-adler","https://pallada-n.ru/tpost/ventilyaciya-pticevodcheskogo-korpusa-loo","https://pallada-n.ru/tpost/vodosnabzhenie-betonnogo-zavoda-adler","https://pallada-n.ru/tpost/krovlya-promkorpusa-molniezaschita-sirius","https://pallada-n.ru/tpost/monolitnaya-gradirnya-proizvodstva-dagomys","https://pallada-n.ru/tpost/monolitnaya-konveyernaya-estakada-sochi","https://pallada-n.ru/tpost/gaz-alyuminievogo-liteynogo-kompleksa-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-vodorodnogo-proizvodstva-loo"],"withdrawnSources":["https://pallada-n.ru/tpost/dymoudalenie-scenicheskoy-korobki-khosta"],"archiveArticleCount":1242}

def enable_direct_publication(channel):
    """Owner authorization 2026-11-28: publish reviewed RSS items without draft staging."""
    for item in channel.findall('item'):
        for category in list(item.findall('category')):
            if category.text == 'native-draft':
                item.remove(category)


def editorial_filter(articles):
    approved = set(EDITORIAL_POLICY['approvedSources']) - set(EDITORIAL_POLICY.get('publishedSources', [])) - set(EDITORIAL_POLICY.get('withdrawnSources', []))
    return [a for a in articles if a.get('url', a.get('source', '')) in approved]


def preserve_previous_media(output, fetcher=rss.fetch):
    """Retain one previous feed's media while readers may cache its XML."""
    try:
        previous=ET.fromstring(fetcher(FEED_ORIGIN+'/dzen-rss.xml'))
    except urllib.error.HTTPError as error:
        if error.code==404:return 0
        raise
    urls=set()
    for item in previous.findall('./channel/item'):
        enclosure=item.find('enclosure')
        if enclosure is not None:urls.add(enclosure.get('url',''))
        body=item.findtext('{'+rss.CONTENT+'}encoded','')
        urls.update(n.attrs.get('src','') for n in rss.Tree(body).root.walk() if n.tag=='img')
    if len(urls)>10000:raise ValueError('Previous feed has too many images')
    copied=0
    for url in sorted(urls):
        u=urlsplit(url)
        if u.scheme!='https' or u.netloc!='rss.pallada-n.ru' or u.query or u.fragment or not re.fullmatch(r'/dzen-media/[a-f0-9]{24}\.jpg',u.path):raise ValueError('Invalid previous media URL')
        target=output/u.path.lstrip('/')
        if target.exists():continue
        raw=fetcher(url)
        image=Image.open(io.BytesIO(raw));image.load()
        if image.format!='JPEG' or image.width<700:raise ValueError('Invalid previous media bytes')
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(raw);copied+=1
    return copied

def load_reviewed_archive():
    """Read every explicitly reviewed source, independent of home-page order/age."""
    excluded = set(EDITORIAL_POLICY.get('publishedSources', [])) | set(EDITORIAL_POLICY.get('withdrawnSources', []))
    approved = set(EDITORIAL_POLICY['approvedSources']) - set(EDITORIAL_POLICY.get('publishedSources', [])) - set(EDITORIAL_POLICY.get('withdrawnSources', [])) - excluded
    indexed = {}
    for path in sorted((ROOT/'archives').glob('reviewed-*.json.gz')):
        for article in json.loads(gzip.decompress(path.read_bytes()).decode())['articles']:
            source = rss.canonical_url(article['url'])
            if source in indexed:
                raise ValueError('duplicate_reviewed_archive_source: '+source)
            indexed[source] = article
    articles = []
    # Allow future explicitly reviewed sources without imposing a latest-N window.
    for source in EDITORIAL_POLICY['approvedSources']:
        if source not in approved:
            continue
        if source in indexed:
            articles.append(indexed[source])
            continue
        raw = rss.fetch(source)
        metadata = []
        for node in rss.Tree(raw.decode()).root.walk():
            if node.tag == 'script' and node.attrs.get('type') == 'application/ld+json':
                try:
                    data = json.loads(''.join(c for c in node.children if isinstance(c, str)))
                except (ValueError, TypeError):
                    continue
                if isinstance(data, dict) and data.get('@type') == 'Article' and data.get('mainEntityOfPage') == source:
                    metadata.append(data)
        if len(metadata) != 1:
            raise ValueError('reviewed_source_metadata_required: '+source)
        data = metadata[0]
        published = rss.datetime.fromisoformat(data['datePublished'])
        if published.tzinfo is None:
            raise ValueError('source_date_timezone_missing')
        meta = {'rssGuid':source, 'publishedAtRss':rss.format_datetime(published), 'rssDescription':data.get('description',''), 'imageUrl':data['image']}
        articles.append(rss.article_from_page(source, meta, raw))
    if len({a['url'] for a in articles}) != len(articles):
        raise ValueError('duplicate_archive_article')
    return articles


def main():
    ledger={'articles': [{'source': 'https://pallada-n.ru/novosti/pozharotushenie-stellazhnogo-sklada-esfr-adler', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/monolitnyy-ochistnoy-korpus-kruglye-steny-sirius', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/elektrosnabzhenie-rassadnogo-kompleksa-upravlyaemaya-dosvetka-sochi', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/hammam-gostinichnogo-kompleksa-paroizolyacionnyy-kontur-khosta', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/vodosnabzhenie-pishchevogo-predpriyatiya-ultrafiltraciya-adler', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/krovlya-obshchestvennogo-korpusa-kontrol-vlazhnosti-sirius', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/sauna-turisticheskogo-kompleksa-sbornaya-naruzhnaya-kabina-dagomys', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/gazofikaciya-fondohranilishcha-parouvlazhnenie-sirius', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/basseyn-spa-optovolokonnaya-podsvetka-dagomys', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/vodootvedenie-laboratorii-neytralizaciya-stokov-sochi', 'status': 'published'}]}
    initial_excluded=rss.published_exclusions(ledger)
    assert len(initial_excluded)==10
    ledger['articles'].extend({'source':u,'status':'published'} for u in EDITORIAL_POLICY.get('publishedSources',[]) + EDITORIAL_POLICY.get('withdrawnSources',[]) if u not in initial_excluded)
    excluded=rss.published_exclusions(ledger)
    try:
        articles=load_reviewed_archive()
    except urllib.error.HTTPError as error:
        if error.code != 403:
            raise
        # Keep serving only reviewed, already hosted articles if source denies reads.
        # This is cached output, never a claim of a fresh source refresh.
        tree = ET.fromstring(rss.fetch(FEED_ORIGIN+'/dzen-rss.xml'))
        channel = tree.find('channel')
        approved = set(EDITORIAL_POLICY['approvedSources']) - set(EDITORIAL_POLICY.get('publishedSources', [])) - set(EDITORIAL_POLICY.get('withdrawnSources', []))
        for item in list(channel.findall('item')):
            if item.findtext('link') not in approved:
                channel.remove(item)
        enable_direct_publication(channel)
        OUTPUT.mkdir(exist_ok=True)
        (OUTPUT/'dzen-media').mkdir(exist_ok=True)
        preserve_previous_media(OUTPUT)
        (OUTPUT/'dzen-rss.xml').write_bytes(ET.tostring(tree, encoding='utf-8', xml_declaration=True))
        (OUTPUT/'CNAME').write_text('rss.pallada-n.ru\n')
        (OUTPUT/'.nojekyll').touch()
        (OUTPUT/'robots.txt').write_text('User-agent: *\nAllow: /\n')
        (OUTPUT/'index.html').write_text('<!doctype html><title>Pallada RSS</title><a href="dzen-rss.xml">RSS</a>')
        print(json.dumps({'items':len(channel.findall('item')), 'sourceRefresh':'blocked_http403', 'delivery':'filtered_previous_feed', 'mode':'direct-publication'}))
        return
    overrides={}
    OUTPUT.mkdir(exist_ok=True)
    media=OUTPUT/'dzen-media'
    media.mkdir(exist_ok=True)
    for a in articles:
        urls={a.get('imageUrl','')}
        urls.update(n.attrs.get('src','') for n in rss.Tree(a['bodyHtml']).root.walk() if n.tag=='img')
        for url in sorted(urls-{''}):
            if url in overrides:continue
            raw=rss.fetch(url)
            image=Image.open(io.BytesIO(raw))
            image.load()
            if image.width<700 or image.width*image.height>4_000_000:raise ValueError('Unsupported image dimensions')
            name=hashlib.sha256(raw).hexdigest()[:24]+'.jpg'
            target=media/name
            image.convert('RGB').save(target,'JPEG',quality=95,optimize=True)
            with Image.open(target) as check:
                assert check.format=='JPEG' and check.size==image.size
            overrides[url]=FEED_ORIGIN+'/dzen-media/'+name
    # The ten-item rule was initial onboarding only; do not pad an editorial archive.
    rss.MIN_ITEMS=0
    rss.MAX_ITEMS=max(100,len(articles))
    xml,report=rss.build_feed(articles,ledger,max(1,len(articles)),overrides)
    approved = set(EDITORIAL_POLICY['approvedSources']) - set(EDITORIAL_POLICY.get('publishedSources', [])) - set(EDITORIAL_POLICY.get('withdrawnSources', []))
    tree = ET.fromstring(xml)
    channel = tree.find('channel')
    for item in list(channel.findall('item')):
        if item.findtext('link') not in approved:
            channel.remove(item)
    enable_direct_publication(channel)
    xml = ET.tostring(tree, encoding='utf-8', xml_declaration=True)
    report['items'] = [row for row in report['items'] if row['source'] in approved]
    assert len(report['items'])==len(editorial_filter(articles)) and not excluded.intersection(x['source'] for x in report['items'])
    assert all(x['source'] in EDITORIAL_POLICY['approvedSources'] for x in report['items'])
    previous_media=preserve_previous_media(OUTPUT)
    (OUTPUT/'dzen-rss.xml').write_bytes(xml)
    (OUTPUT/'CNAME').write_text('rss.pallada-n.ru\n')
    (OUTPUT/'.nojekyll').touch()
    (OUTPUT/'robots.txt').write_text('User-agent: *\nAllow: /\n')
    (OUTPUT/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Паллада RSS</title><a href="dzen-rss.xml">RSS Паллады</a>')
    print(json.dumps({'items':len(report['items']),'initialManualExcluded':len(initial_excluded),'allPublishedExcluded':len(EDITORIAL_POLICY.get('publishedSources',[])),'images':len(overrides),'previousMediaRetained':previous_media,'mode':'direct-publication','sha256':hashlib.sha256(xml).hexdigest()}))

if __name__=='__main__':main()
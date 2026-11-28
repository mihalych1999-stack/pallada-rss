"""Build a validated Pages RSS artifact; deploy only after this succeeds."""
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

EDITORIAL_POLICY = {"version":1,"default":"exclude_pending_full_text_review","criteria":"Large industrial project; integrated engineering system, interfaces, commissioning and operational result. No isolated component, cosmetic repair, domestic/sauna/pool topic. Title keywords are insufficient.","approvedSources":["https://pallada-n.ru/tpost/gazosnabzhenie-lentochnoy-sushilki-osadka-sochi","https://pallada-n.ru/tpost/gazosnabzhenie-psevdoozhizhennaya-sushka-sirius","https://pallada-n.ru/tpost/ventilyaciya-suhogo-uchastka-akkumulyatorov-sirius","https://pallada-n.ru/tpost/gaz-kotelnaya-avtoklavnyy-gazobeton-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-promkorpusa-obshchaya-dc-set-adler","https://pallada-n.ru/tpost/ventilyaciya-zernopererabotki-vzryvnaya-razvyazka-sirius","https://pallada-n.ru/tpost/svarochnyy-ceh-centralnaya-vytyazhka-sochi","https://pallada-n.ru/tpost/gaz-tekstilnogo-proizvodstva-sushilno-shirilnaya-mashina-sirius","https://pallada-n.ru/tpost/ventilyaciya-ozonatornoy-vodopodgotovki-dagomys","https://pallada-n.ru/tpost/elektrosnabzhenie-proizvodstva-podavlenie-flikera-sirius","https://pallada-n.ru/tpost/gaz-liteynogo-proizvodstva-regeneraciya-peska-sochi","https://pallada-n.ru/tpost/ventilyaciya-motornogo-ispytatelnogo-korpusa-adler","https://pallada-n.ru/tpost/elektrosnabzhenie-steklovarennogo-kompleksa-sochi"],"reviewedAt":"2026-11-28","reason":"Reviewed full text: integrated process gas networks for drying lines and complete dry-room ventilation for battery production; full boiler gas network for AAC production including load profile, protections, commissioning and handover. Full-text reviewed industrial DC distribution across production machines: input, energy flows, branch protections, installation, commissioning and operational handover. Full-text reviewed grain-production aspiration: coordinated pickups, dust collection and explosion-isolation interfaces, installation, airflow commissioning and operational handover; not an isolated valve. Full-text reviewed integrated welding extraction for manual and robot stations, industrial textile stenter gas network, and ozone-production room normal/emergency ventilation with protection interfaces, installation, commissioning and operational handover. Full-text reviewed industrial dynamic flicker compensation, thermal sand-reclamation gas supply, engine test-building ventilation and glass electrode-boosting electrical supply: integrated system interfaces, installation, commissioning and operational handover."}

def enable_direct_publication(channel):
    """Owner authorization 2026-11-28: publish reviewed RSS items without draft staging."""
    for item in channel.findall('item'):
        for category in list(item.findall('category')):
            if category.text == 'native-draft':
                item.remove(category)


def editorial_filter(articles):
    approved = set(EDITORIAL_POLICY['approvedSources'])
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
    if len(urls)>100:raise ValueError('Previous feed has too many images')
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

def main():
    ledger={'articles': [{'source': 'https://pallada-n.ru/novosti/pozharotushenie-stellazhnogo-sklada-esfr-adler', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/monolitnyy-ochistnoy-korpus-kruglye-steny-sirius', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/elektrosnabzhenie-rassadnogo-kompleksa-upravlyaemaya-dosvetka-sochi', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/hammam-gostinichnogo-kompleksa-paroizolyacionnyy-kontur-khosta', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/vodosnabzhenie-pishchevogo-predpriyatiya-ultrafiltraciya-adler', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/krovlya-obshchestvennogo-korpusa-kontrol-vlazhnosti-sirius', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/sauna-turisticheskogo-kompleksa-sbornaya-naruzhnaya-kabina-dagomys', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/gazofikaciya-fondohranilishcha-parouvlazhnenie-sirius', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/basseyn-spa-optovolokonnaya-podsvetka-dagomys', 'status': 'published'}, {'source': 'https://pallada-n.ru/novosti/vodootvedenie-laboratorii-neytralizaciya-stokov-sochi', 'status': 'published'}]}
    excluded=rss.published_exclusions(ledger)
    assert len(excluded)==10
    try:
        articles,_=rss.live_articles(20,ledger)
    except urllib.error.HTTPError as error:
        if error.code != 403:
            raise
        # Keep serving only reviewed, already hosted articles if source denies reads.
        # This is cached output, never a claim of a fresh source refresh.
        tree = ET.fromstring(rss.fetch(FEED_ORIGIN+'/dzen-rss.xml'))
        channel = tree.find('channel')
        approved = set(EDITORIAL_POLICY['approvedSources'])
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
    xml,report=rss.build_feed(articles,ledger,20,overrides)
    approved = set(EDITORIAL_POLICY['approvedSources'])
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
    print(json.dumps({'items':len(report['items']),'initialManualExcluded':len(excluded),'images':len(overrides),'previousMediaRetained':previous_media,'mode':'direct-publication','sha256':hashlib.sha256(xml).hexdigest()}))

if __name__=='__main__':main()
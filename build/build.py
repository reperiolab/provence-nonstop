#!/usr/bin/env python3
"""Build the multi-page static site from the single-file page.html.
Usage: BASE=https://www.example.com python3 build.py
Source: ../src/page.html. Images and PDFs live only in ../site/img and ../site/docs and are kept between builds.
Output: ../site/  (deploy this folder to any static host)"""
import re,os,json,shutil,hashlib,html,sys,asyncio
ROOT=os.path.dirname(os.path.abspath(__file__));SRC=os.path.join(ROOT,'..','src','page.html');OUT=os.path.join(ROOT,'..','site')
BASE=os.environ.get('BASE','https://www.example.com').rstrip('/')
NOINDEX='example.com' in BASE or os.environ.get('NOINDEX')=='1'  # pages carry a noindex tag until the real domain is set (robots.txt stays open so link previews work)
s=open(SRC,encoding='utf-8').read()

# ---------- split the source ----------
head=s[:s.find('</head>')]
css=re.search(r'<style>(.*?)</style>',s,re.S).group(1)
fonts=''.join(re.findall(r'<link[^>]*fonts\.g[^>]*>',head))
home_ld=''.join(re.findall(r'<script type="application/ld\+json">.*?</script>',head,re.S))
home_desc=re.search(r'<meta name="description" content="([^"]*)"',head).group(1)
a=s.find('<header');b=s.find('<section data-view');c=s.find('<footer');d=s.find('</footer>')+9
shell_top=s[a:b];sections=s[b:c];footer=s[c:d];tail=s[d:s.rfind('</body>')]
assert not re.search(r'<script(?![^>]*type="application/(?:json|ld\+json)")',sections), 'executable script inside a section'
data_blocks=''.join(m.group(0) for m in re.finditer(r'<script type="application/json"[^>]*>.*?</script>',tail,re.S))
js='\n;\n'.join(m.group(1) for m in re.finditer(r'<script>(.*?)</script>',tail,re.S))

# ---------- URL map ----------
A=json.loads(re.search(r'const A=(\[\[.*?\]\]);window\.FTM_A',js,re.S).group(1))
import unicodedata
slug=lambda t:re.sub(r'-+','-',re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',t).encode('ascii','ignore').decode().lower())).strip('-')
URLS={'home':'/','why-marseille':'/why-fly-to-marseille/','getting-here':'/flights-to-marseille/','airport':'/marseille-airport-guide/',
'stay-and-dine':'/hotels-and-restaurants/','wellness':'/wellness-in-provence/','riviera':'/explore-provence/','read-provence':'/provence-books/',
'watch-provence':'/provence-films/','cruises':'/cruises-from-marseille/','msc-world-asia':'/cruises-from-marseille/msc-world-asia/',
'orient-express':'/cruises-from-marseille/orient-express-corinthian/','rhone-river-cruises':'/cruises-from-marseille/rhone-river-cruises/','architecture':'/marseille-architecture/','private-aviation':'/private-jet-marseille/',
'in-the-news':'/provence-in-the-news/','music':'/provence-music-festivals/','music-classical-opera':'/provence-music-festivals/opera-and-classical/',
'music-rock':'/provence-music-festivals/rock/','music-jazz-soul':'/provence-music-festivals/jazz-and-soul/','music-electronic':'/provence-music-festivals/electronic/',
'music-french-pop':'/provence-music-festivals/french-pop-and-hip-hop/','music-top-5':'/provence-music-festivals/five-concerts-to-see/',
'music-best-festivals':'/provence-music-festivals/best-festivals/','festival-de-nimes':'/provence-music-festivals/festival-de-nimes/',
'marseille-nice':'/marseille-and-nice/','marseille-paris':'/marseille-and-paris/','marseille-barcelona':'/marseille-and-barcelona/','marseille-geneva':'/marseille-and-geneva/','marseille-madrid':'/marseille-and-madrid/','markets':'/provence-markets/','shopping':'/shopping-in-provence/','united':'/united-mileageplus-marseille/',
'provence-by-month':'/when-to-visit-provence/','traveler-reviews':'/traveler-reviews/',
'a-summer-road-trip-through-provence':'/traveler-reviews/a-summer-road-trip-through-provence/',
'marseille-through-a-collectors-lens':'/traveler-reviews/marseille-through-a-collectors-lens/',
'kareem-george':'/traveler-reviews/kareem-george/',
'find-a-travel-advisor':'/find-a-travel-advisor/',
'chateau-la-coste-art-architecture-provence':'/traveler-reviews/chateau-la-coste-art-architecture-provence/',
'10-reasons-to-go-to-provence-summer-2027':'/traveler-reviews/10-reasons-to-go-to-provence-summer-2027/'}
views=[v for v in re.findall(r'<section data-view="([^"]+)"',sections) if v not in('city',)]
for v in views: URLS.setdefault(v,'/'+v+'/')
CITY={}
for x in A:
    nm=x[1].replace(' / Newark','');k='from-'+x[0].lower();CITY[k]=(x[0],nm);URLS[k]='/flights/'+slug(nm)+'-to-marseille/'
assert len(set(URLS.values()))==len(URLS),'duplicate URL'
AL=dict(re.findall(r"'?([\w-]+)'?:\['([\w-]+)'",re.search(r'const AL=\{(.*?)\};',js,re.S).group(1)))

# hand-written titles and descriptions for the main pages (others are derived from the page)
META={
'home':("Provence, nonstop. | Newark to Marseille on United, June 4 to October 29, 2027",home_desc.replace(' an open jaw home from Nice','a return from Nice').replace('with Polaris suites on','on')),
'getting-here':("Flights to Marseille, Provence (MRS) from 90 US and Canadian cities","Find the best way from your home airport to Marseille Provence: United's nonstop from Newark, connections from 90 cities, trains, cars and drivers on arrival."),
'painters-of-provence':("Painters of Provence: Cézanne, Van Gogh and where to see them","Paintings of Provence by Van Gogh, Cézanne, Signac and Cross in 18 U.S. cities, and the places in Aix, Arles, Saint-Rémy and Saint-Tropez where they were painted."),
'is-marseille-safe':("Is Marseille safe? Crime statistics and travel advice for 2027","Is Marseille safe for American tourists? Homicide rates compared with U.S. cities, the fall in drug-related violence, and practical advice for visitors."),
'marseille-paris':("Provence and Paris in one trip: fly into Marseille, home from Paris","Fly United nonstop from Newark to Marseille, take the high-speed train to Paris in just over 3 hours, and fly home from Paris. How to book it as one multi-city trip."),
'marseille-barcelona':("Provence and Barcelona in one trip: fly into Marseille, home from Barcelona","Fly United nonstop from Newark to Marseille, take the direct high-speed train to Barcelona, and fly home from Barcelona. How to book it as one multi-city trip."),
'marseille-madrid':("Provence and Madrid in one trip: fly into Marseille, home from Madrid","Fly United nonstop from Newark to Marseille, take the direct high-speed train to Madrid by way of Barcelona, and fly home from Madrid. How to book it as one multi-city trip."),
'marseille-geneva':("Provence and Geneva in one trip: fly into Marseille, home from Geneva","Fly United nonstop from Newark to Marseille, travel by train to Geneva and the Alps, and fly home from Geneva. How to book it as one multi-city trip."),
'rhone-river-cruises':("Rhône river cruises via Marseille in 2027: Viking, AmaWaterways, Tauck and more","2027 Rhône river cruises in Provence from Arles and Avignon, about an hour from Marseille airport: Viking, AmaWaterways, Uniworld, Avalon, Tauck, Scenic and Emerald, with start dates."),
'hotels-in-marseille':("Hotels in Marseille: five-star hotels and the best areas to stay","Where to stay in Marseille: the five five-star hotels, the best areas for visitors (Old Port, Le Panier, the Corniche), distance from the airport and how many nights to plan."),
'hotels-in-provence':("Hotels in Provence: 54 five-star hotels by area and drive time","Where to stay in Provence: 54 five-star hotels in Marseille, Aix-en-Provence, the Luberon, the Alpilles, Avignon and Saint-Tropez, with drive times from Marseille airport and Amex, Virtuoso and Chase programs."),
'kareem-george':("Provence in July: hotels, the Festival d'Avignon and lavender, by Kareem George","Luxury travel advisor Kareem George shares his favorite Provence hotels, the Avignon Festival, antiques markets and the lavender fields of Sault."),
'find-a-travel-advisor':("Travel advisors for Provence and Marseille","Four travel advisors recommended for a trip to Provence: culture and classical music, families, river cruises, flights and luxury hotels."),
'chateau-la-coste-art-architecture-provence':("Château La Coste: art and architecture in a Provence vineyard","Château La Coste near Aix-en-Provence is a working vineyard with art and architecture by Tadao Ando, Richard Rogers, Marc Newson and more."),
'10-reasons-to-go-to-provence-summer-2027':("10 reasons to go to Provence in summer 2027","Ten reasons to spend summer 2027 in Marseille and Provence: food, hilltop villages, lavender, festivals, Roman monuments, cruises and a nonstop flight from Newark."),
'new-york-to-montpellier':("New York to Montpellier, France, by way of Marseille","How to get from New York to Montpellier: United's Newark to Marseille nonstop (June 4 to October 29, 2027), then the train, a car or a coach, with train times."),
'why-marseille':("Why fly to Marseille for Provence","Marseille Provence Airport is 30 minutes from Aix-en-Provence and an hour from the Luberon. Why it is the closest gateway to Provence from the United States."),
'airport':("Marseille Provence Airport (MRS) guide: arrivals, departures, transport","Step-by-step guide to arriving at and departing from Marseille Provence Airport: passport control, bags, taxis, trains, lounges and the flight to the United States."),
'stay-and-dine':("Five-star hotels and MICHELIN Star restaurants in Provence","Where to stay and eat in Provence and on the Riviera, with drive times from Marseille Provence Airport."),
'riviera':("Explore Provence and the Riviera: villages, museums and the coast","Villages, museums, the summer calendar and the coast from Marseille to Nice."),
'united':("United MileagePlus to Marseille: earn miles, awards and upgrades on UA600","How to earn and use MileagePlus miles on United's Newark to Marseille nonstop: award booking, upgrades, lounges and Premier status."),
'cruises':("Mediterranean cruises from Marseille in 2027","238 Mediterranean cruise departures from Marseille in 2027, luxury and contemporary, with ships, dates and durations."),
'music':("Music festivals in Provence, summer 2027","Opera, classical, rock, jazz and electronic festivals in Provence in summer 2027, with a calendar by date and genre."),
'markets':("Provence markets by day of the week","Which Provence markets are on each day of the week, with a map."),
'provence-by-month':("When to visit Provence: month by month","What Provence offers in each month of the year, from truffle markets in January to lavender in July and Christmas fairs in December, with average temperatures."),
}

def relink(h):
    def f(m):
        k=m.group(1)
        if k in('','home'): return 'href="/"'
        if k in URLS: return 'href="%s"'%URLS[k]
        if k in AL and AL[k] in URLS: return 'href="%s#%s"'%(URLS[AL[k]],k)
        return m.group(0)
    h=re.sub(r'href="#([^"]*)"',f,h)
    return re.sub(r'(?<![\w/.-])(img|docs)/(?=[\w-]+\.)',r'/\1/',h)

# ---------- patch the router for path-based pages ----------
old="let tgt=null;if(AL[h]){"
assert js.count(old)==1
js=js.replace(old,"if(window.FTM_PAGE){const b=AL[h]?AL[h][0]:h;const isV=views.includes(b)||/^from-[a-z]{3}$/.test(b);if(!h||!isV){window.__ftmT=h&&!isV?h:null;h=window.FTM_PAGE}else if(b!==window.FTM_PAGE){const u=window.FTM_URLS[b];if(u){location.href=u+(AL[h]&&AL[h][1]?'#'+h:'');return}h=window.FTM_PAGE}}let tgt=window.__ftmT||null;window.__ftmT=null;if(AL[h]){")
js=re.sub(r'(?<![\w/.-])(img|docs)/(?=[\w${}-]+\.)',r'/\1/',js)
frag=re.sub(r'(?<![\w/.-])(img|docs)/(?=[\w-]+\.)',r'/\1/',sections+data_blocks)
# Hero film: the host does not serve partial file requests, so the film is fetched whole and played from memory.
# The tag carries no src (nothing downloads on pages that do not show it); the loader below sets it on the home page.
def novideo(h):
    h2=h.replace('<video id="svv" src="/img/hero_reel','<video id="svv" data-src="/img/hero_reel').replace(' autoplay preload="auto"',' preload="none"')
    return h2
assert '<video id="svv" src="/img/hero_reel.mp4"' in frag
frag=novideo(frag)
a="v.src='/img/hero_reel_m.mp4'";assert js.count(a)==1;js=js.replace(a,"v.dataset.src='/img/hero_reel_m.mp4'")
a="else window.scrollTo(0,0)}";assert js.count(a)==1;js=js.replace(a,"else if(!window.FTM_PAGE||window.__ftmUp)window.scrollTo(0,0);window.__ftmUp=1}")
js+="""
;(function(){var v=document.getElementById('svv');if(!v||!v.dataset.src||window.FTM_PAGE!=='home')return;
fetch(v.dataset.src).then(function(r){if(!r.ok)throw 0;return r.blob()}).then(function(b){
 v.addEventListener('loadeddata',function(){var k=function(){dispatchEvent(new Event('resize'))};var q=v.play();if(q&&q.then)q.then(function(){v.pause();k()}).catch(k);else{v.pause();k()}},{once:true});
 v.src=URL.createObjectURL(b);v.load()}).catch(function(){v.src=v.dataset.src})})();
;/* YouTube: the play card becomes the player when clicked (no YouTube request before that) */
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.vhero[data-yt]');if(!a||e.metaKey||e.ctrlKey)return;e.preventDefault();
 var d=document.createElement('div');d.className=a.className;d.style.cssText=a.style.cssText;var t=a.querySelector('.vcap b');
 var f=document.createElement('iframe');f.src='https://www.youtube-nocookie.com/embed/'+encodeURIComponent(a.dataset.yt)+'?autoplay=1&rel=0';f.title=t?t.textContent:'Video';
 f.allow='accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';
 f.style.cssText='position:absolute;inset:0;width:100%;height:100%;border:0;z-index:2';d.appendChild(f);a.replaceWith(d)});
;/* Film trailers: the trailer button becomes an embedded YouTube player (loaded when it scrolls into view) */
document.querySelectorAll('a.rpt[data-yt]').forEach(function(a){var d=document.createElement('div');d.style.cssText='position:relative;aspect-ratio:16/9;max-width:640px;margin-top:18px;background:#1c1524';
 var f=document.createElement('iframe');f.loading='lazy';f.src='https://www.youtube-nocookie.com/embed/'+encodeURIComponent(a.dataset.yt)+'?rel=0';var h=a.closest('li,div');var t=h&&h.querySelector('h3');f.title='Trailer'+(t?': '+t.textContent:'');
 f.allow='accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';f.style.cssText='position:absolute;inset:0;width:100%;height:100%;border:0';d.appendChild(f);
 var sm=a.querySelector('small');var c=document.createElement('p');c.className='note';c.style.marginTop='8px';c.textContent='Trailer: '+(sm?sm.textContent:'YouTube');a.replaceWith(d);d.after(c)});
"""
ver=hashlib.sha1((js+frag+css).encode()).hexdigest()[:10]
boot="""(function(){var P=window.FTM_PAGE;window.FTM_URLS=%s;var AL=%s;
function url(k){if(k===''||k==='home')return '/';if(FTM_URLS[k])return FTM_URLS[k];if(AL[k]&&FTM_URLS[AL[k]])return FTM_URLS[AL[k]]+'#'+k;return null}
function fix(root){root.querySelectorAll('a[href^="#"]').forEach(function(a){var k=a.getAttribute('href').slice(1);var b=AL[k]||k;if(b===P)return;var u=url(k);if(u)a.setAttribute('href',u)})}
Promise.all([fetch('/assets/sections.html?v=%s').then(function(r){return r.text()}),fetch('/assets/app.js?v=%s').then(function(r){return r.text()})]).then(function(r){
 var y=window.scrollY;var t=document.createElement('template');t.innerHTML=r[0];
 document.querySelectorAll('[data-view]').forEach(function(e){e.remove()});
 document.querySelector('footer').before(t.content);
 var s=document.createElement('script');s.text=r[1];document.body.appendChild(s);
 if(window.FTM_TITLE)document.title=window.FTM_TITLE;
 if(y&&!location.hash)window.scrollTo(0,y);
 fix(document);
 document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href^="#"]');if(!a)return;var k=a.getAttribute('href').slice(1);var b=AL[k]||k;if(b===P)return;var u=url(k);if(u){e.preventDefault();location.href=u}},true);
}).catch(function(e){console.error('site boot failed',e)});})();"""%(json.dumps(URLS,separators=(',',':')),json.dumps(AL,separators=(',',':')),ver,ver)

# ---------- prerender every page ----------
async def prerender():
    from playwright.async_api import async_playwright
    res={}
    async with async_playwright() as p:
        br=await p.chromium.launch();pg=await br.new_page(viewport={'width':1280,'height':900})
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file://'+os.path.abspath(SRC));await pg.wait_for_timeout(1200)
        for k in list(URLS):
            v='city' if k in CITY else k
            await pg.evaluate("k=>{location.hash=k}",k);await pg.wait_for_timeout(120)
            r=await pg.evaluate("""v=>{const s=document.querySelector('[data-view="'+v+'"]');if(!s||!s.classList.contains('on'))return null;
              const h1=s.querySelector('h1');const ps=[...s.querySelectorAll('p')].map(p=>p.textContent.replace(/\\s+/g,' ').trim()).filter(t=>t.length>70);
              const qa=[...s.querySelectorAll('details:not(.nofaq)')].map(d=>{const q=d.querySelector('summary'),a=d.querySelector('p');return q&&a?[q.textContent.trim(),a.textContent.replace(/\\s+/g,' ').trim()]:null}).filter(Boolean);
              return {html:s.outerHTML,title:document.title,h1:h1?h1.textContent.replace(/\\s+/g,' ').trim():'',p:ps[0]||'',qa:qa,hasld:!!s.querySelector('script[type="application/ld+json"]')}}""",v)
            assert r,'view did not render: '+k
            res[k]=r
        await br.close()
        if errs: print('page errors during prerender:',errs[:3])
    return res
R=asyncio.run(prerender())

# ---------- write the site ----------
os.makedirs(OUT,exist_ok=True)
for n in os.listdir(OUT):
    if n in('img','docs','advisors-preview','provence-pro'): continue  # the advisor area (provence-pro, and the old advisors-preview redirect) is not made by this script
    q=os.path.join(OUT,n);shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
os.makedirs(OUT+'/assets')
open(OUT+'/assets/site.css','w',encoding='utf-8').write(re.sub(r'(?<![\w/.-])img/(?=[\w-]+\.)','/img/',css))
open(OUT+'/assets/app.js','w',encoding='utf-8').write(js)
open(OUT+'/assets/sections.html','w',encoding='utf-8').write(frag)
open(OUT+'/assets/boot.js','w',encoding='utf-8').write(boot)
top=relink(shell_top);foot=relink(footer)
def cut(t,n=158):
    t=re.sub(r'\s+',' ',t).strip()
    if len(t)<=n: return t
    t=t[:n];return t[:t.rfind(' ')].rstrip(',;:')+'…'
pages=[]
for k,r in R.items():
    if k in CITY:
        code,nm=CITY[k]
        title=("Flights from Newark (EWR) to Marseille (MRS), nonstop on United" if code=='EWR' else f"Flights from {nm} ({code}) to Marseille (MRS), Provence")+" | Provence, nonstop."
        desc=cut((f"How to fly from {nm} to Marseille Provence: " if code!='EWR' else '')+r['p'])
    elif k in META: title,desc=META[k];title=title if k=='home' else title+' | Provence, nonstop.';desc=cut(desc)
    else:
        title=(r['h1'] or r['title'])+' | Provence, nonstop.';desc=cut(r['p'] or r['h1'])
    canon=BASE+URLS[k]
    ld=home_ld if k=='home' else ''
    if r['qa'] and not r['hasld'] and k!='home':
        ld+='<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a_}} for q,a_ in r['qa'][:30]]},ensure_ascii=False)+'</script>'
    crumbs=[('Home','/')]
    parts=[p for p in URLS[k].strip('/').split('/') if p]
    if len(parts)==2:
        parent='/'+parts[0]+'/';pk=[x for x,u in URLS.items() if u==parent]
        if pk: crumbs.append((R[pk[0]]['h1'] or pk[0],parent))
        elif parts[0]=='flights': crumbs.append(('Flights to Marseille',URLS['getting-here']))
    if k!='home':
        crumbs.append((r['h1'] or title,URLS[k]))
        ld+='<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":BASE+u} for i,(n,u) in enumerate(crumbs)]},ensure_ascii=False)+'</script>'
    m=re.search(r'<img[^>]*src="([^"]+)"',r['html']);og=BASE+('/img/og-home.jpg' if k=='home' or not m or m.group(1).startswith('http') or not m.group(1).endswith('.jpg') else '/'+m.group(1).lstrip('/'))
    e=html.escape
    doc=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">{'<meta name="robots" content="noindex">' if NOINDEX else ''}
<meta property="og:type" content="website"><meta property="og:site_name" content="Provence, nonstop."><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{canon}"><meta property="og:image" content="{og}"><meta name="twitter:card" content="summary_large_image">
{fonts}<link rel="stylesheet" href="/assets/site.css?v={ver}">
{ld}</head>
<body>
{top}{novideo(relink(r['html']))}
{foot}
<script>window.FTM_PAGE={json.dumps(k)};window.FTM_TITLE={json.dumps(title)};</script><script src="/assets/boot.js?v={ver}" defer></script>
</body></html>'''
    path=OUT+URLS[k]+'index.html';os.makedirs(os.path.dirname(path),exist_ok=True)
    open(path,'w',encoding='utf-8').write(doc);pages.append((URLS[k],title,desc))
os.makedirs(OUT+'/travel-advisors',exist_ok=True)
open(OUT+'/travel-advisors/index.html','w').write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Become a Provence Pro | Provence, nonstop.</title><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url=/provence-pro/"><link rel="canonical" href="/provence-pro/"></head><body><p><a href="/provence-pro/">Become a Provence Pro</a></p></body></html>')
pages.append(('/provence-pro/','Become a Provence Pro',''))
open(OUT+'/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE}{u}</loc></url>\n' for u,_,_ in pages)+'</urlset>\n')
open(OUT+'/robots.txt','w').write('User-agent: *\nAllow: /\n' if NOINDEX else f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
open(OUT+'/_headers','w').write('/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n/img/*\n  Cache-Control: public, max-age=2592000\n/advisors-preview/*\n  X-Robots-Tag: noindex, nofollow\n')
open(OUT+'/404.html','w',encoding='utf-8').write(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found | Provence, nonstop.</title><meta name="robots" content="noindex">{fonts}<link rel="stylesheet" href="/assets/site.css?v={ver}"></head><body>{top}<div class="band"><div class="wrap center"><h1>Page not found</h1><p style="margin:18px auto">This page has moved or does not exist.</p><div class="links" style="justify-content:center"><a class="btn fill" href="/">Go to the home page</a><a class="btn" href="{URLS["getting-here"]}">Flights to Marseille</a></div></div></div>{foot}</body></html>')
json.dump(pages,open(os.path.join(ROOT,'pages.json'),'w'),ensure_ascii=False,indent=1)
print(len(pages),'pages written to',os.path.abspath(OUT),'| base',BASE)

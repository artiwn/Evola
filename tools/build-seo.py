#!/usr/bin/env python3
"""Build V32 static test metadata and a locale-aware SEO manifest. No domain assumed.
Run: python tools/build-seo.py (requires beautifulsoup4; deployed site needs no Python).
"""
from pathlib import Path
import importlib.util, json, re, html, sys
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('search_builder', ROOT/'tools/build-search-index.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
LANGS=('hy','ru','en','ka')
OG={'hy':'hy_AM','ru':'ru_RU','en':'en_US','ka':'ka_GE'}
OV=json.loads((ROOT/'seo/overrides.json').read_text())
LEGAL={'terms','privacy','cookies','public-offer'}
PENDING={'404','login','map','technology-hardware','technology-api','cases','careers','team','partners','press-kit','contact','demo','schedule-demo','sales','support','partnership'}|LEGAL
DRAFT={'en':'Draft for review; not an approved legal document.','ru':'Проект для согласования, не утверждённый правовой документ.','hy':'Համաձայնեցման նախագիծ է, ոչ թե հաստատված իրավական փաստաթուղթ։','ka':'შესათანხმებელი პროექტი და არა დამტკიცებული სამართლებრივი დოკუმენტი.'}
SAMPLE={'en':'Fictional demonstration charging station. The location, connectors, prices and availability are examples, not live data.','ru':'Вымышленная демонстрационная станция. Местоположение, коннекторы, цены и доступность — примеры, а не реальные данные.','hy':'Հորինված ցուցադրական լիցքավորման կայան։ Տեղադրությունը, միակցիչները, գները և հասանելիությունը օրինակային են, ոչ իրական տվյալներ։','ka':'გამოგონილი დემო დამტენი სადგური. მდებარეობა, კონექტორები, ფასები და ხელმისაწვდომობა სანიმუშოა და არა რეალური მონაცემები.'}

def clean(v): return ' '.join(v.split())
def title_clean(v): return re.sub(r'\s*[|—–-]\s*Evola(?: demo)?\s*$', '', clean(v), flags=re.I)
def route(stem):
    if stem=='index': return ''
    for prefix,group in [('solution-','solutions'),('feature-','features'),('technology-','technology'),('article-','blog'),('sample-','stations')]:
        if stem.startswith(prefix): return group+'/'+stem[len(prefix):]+'/'
    if stem.startswith('help-'):
        rest=stem[5:]
        for prefix,group in [('driver-','drivers'),('operator-','operators')]:
            if rest.startswith(prefix): return 'help/'+group+'/'+rest[len(prefix):]+'/'
        return 'help/'+rest+'/'
    if stem in {'mission','team','careers','partners','press-kit'}: return 'about/'+stem+'/'
    return stem+'/'

def parent(stem):
    if stem.startswith('solution-'): return 'solutions'
    if stem.startswith('feature-'): return 'features'
    if stem.startswith('technology-'): return 'technology'
    if stem.startswith('article-'): return 'blog'
    if stem.startswith('sample-'): return 'map'
    if stem.startswith('help-driver-'): return 'help-drivers'
    if stem.startswith('help-operator-'): return 'help-operators'
    if stem in {'help-drivers','help-operators'}: return 'help'
    if stem in {'blog','help','glossary','cases'}: return 'resources'
    if stem in {'mission','team','careers','partners','press-kit'}: return 'about'
    return 'index' if stem!='index' else None

def proposed_path(stem,lang): return '/'+lang+'/'+route(stem)
def meta_tag(name,content,prop=False,key=None):
    attrs=f'{"property" if prop else "name"}="{html.escape(name,quote=True)}" content="{html.escape(content,quote=True)}"'
    if key: attrs+=' data-i18n-attrs=\''+json.dumps({'content':key},separators=(',',':'))+'\''
    return '<meta '+attrs+'/>'

def tags(record):
    en=record['locales']['en']; out=[meta_tag('description',en['description'],key='seo.description'),meta_tag('robots','noindex, nofollow'),meta_tag('og:site_name','Evola',True),meta_tag('og:type',record['ogType'],True),meta_tag('og:title',en['title'],True,'seo.title'),meta_tag('og:description',en['description'],True,'seo.description'),meta_tag('og:locale',OG['en'],True,'seo.ogLocale')]
    for l in LANGS:
        if l!='en': out.append(meta_tag('og:locale:alternate',OG[l],True))
    out += [meta_tag('og:image','brand/evola-social.png',True),meta_tag('og:image:width','1200',True),meta_tag('og:image:height','630',True),meta_tag('og:image:alt','Evola',True),meta_tag('twitter:card','summary_large_image'),meta_tag('twitter:title',en['title'],key='seo.title'),meta_tag('twitter:description',en['description'],key='seo.description'),meta_tag('twitter:image','brand/evola-social.png'),meta_tag('twitter:image:alt','Evola')]
    return '\n<!-- EVOLA SEO V32: test build; absolute URL tags are generated for approved domain at deployment. -->\n'+'\n'.join(out)+'\n<script id="evola-seo-schema" type="application/ld+json">'+json.dumps(en['schema'],ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>\n<script src="assets/js/seo.js"></script>\n<!-- /EVOLA SEO V32 -->\n'

def main():
    shared=m.dictionaries(ROOT/'locales/shared.js'); records={}; rendered={}
    for p in sorted(ROOT.glob('*.html')):
        stem=p.stem; source=p.read_text(encoding='utf-8'); source=re.sub(r'\n?<!-- EVOLA SEO V32:.*?<!-- /EVOLA SEO V32 -->\n?', '', source, flags=re.S)
        # Consolidate pre-existing robots tags into the single test policy.
        source=re.sub(r'<meta\b(?=[^>]*\bname=["\']robots["\'])[^>]*>', '', source, flags=re.I)
        # On rebuild use original title key, stored in the title tag, to localize existing content.
        soup0=BeautifulSoup(source,'html.parser'); orig=soup0.title.get('data-seo-original-key',soup0.title.get('data-i18n'))
        d=shared|m.dictionaries(ROOT/'locales/pages'/f'{stem}.js'); locs={}
        isarticle=stem.startswith(('article-','help-driver-','help-operator-'))
        indexable=stem not in PENDING and not stem.startswith('sample-')
        for lang in LANGS:
            s=BeautifulSoup(source,'html.parser'); s.title['data-i18n']=orig; m.localize(s,d,lang)
            assert len(s.find_all('h1'))==1,(stem,lang)
            crumb=s.select_one('.crumb'); label=clean(crumb.get_text(' ')).rsplit('/',1)[-1].strip() if crumb else title_clean(s.title.get_text(' '))
            label=title_clean(label); label=OV.get(stem,{}).get('title',{}).get(lang,label)
            label=re.sub(r'\s*[|—–-]\s*Evola\s*$', '', label,flags=re.I)
            title=label if re.search(r'\bEvola\b',label,re.I) else label+' | Evola'
            # Keep brand in title even if localized label is 'Evola’s ...'.
            ps=s.main.select('p.lead') or s.main.find_all('p'); desc=clean(ps[0].get_text(' ')) if ps else label
            desc=OV.get(stem,{}).get('description',{}).get(lang,desc)
            if stem in LEGAL: desc=label+'. '+DRAFT[lang]
            if stem.startswith('sample-'): desc=label+'. '+SAMPLE[lang]
            assert title and desc
            graph=[{'@type':'WebPage','name':label,'description':desc,'inLanguage':lang}]
            if stem=='index': graph += [{'@type':'Organization','name':'Evola'},{'@type':'WebSite','name':'Evola','inLanguage':lang}]
            if stem in {'index','platform'}: graph += [{'@type':'SoftwareApplication','name':'Evola','applicationCategory':'BusinessApplication','description':desc,'inLanguage':lang}]
            if isarticle: graph += [{'@type':'Article','headline':label,'description':desc,'inLanguage':lang}]
            faq=[]
            if stem.startswith('solution-') or stem=='pricing':
                for detail in s.select('details'):
                    if detail.summary and detail.find('p') and clean(detail.summary.get_text(' ')).endswith(('?','՞','？')):
                        faq.append({'@type':'Question','name':clean(detail.summary.get_text(' ')),'acceptedAnswer':{'@type':'Answer','text':clean(detail.find('p').get_text(' '))}})
                    elif detail.summary and detail.find('p') and stem.startswith('solution-'):
                        # Each solution details element is a visible FAQ; Armenian question mark can occur within a word.
                        faq.append({'@type':'Question','name':clean(detail.summary.get_text(' ')),'acceptedAnswer':{'@type':'Answer','text':clean(detail.find('p').get_text(' '))}})
                    elif detail.summary and detail.find('p') and stem=='pricing':
                        faq.append({'@type':'Question','name':clean(detail.summary.get_text(' ')),'acceptedAnswer':{'@type':'Answer','text':clean(detail.find('p').get_text(' '))}})
            if faq: graph.append({'@type':'FAQPage','mainEntity':faq,'inLanguage':lang})
            locs[lang]={'title':title,'label':label,'description':desc,'path':proposed_path(stem,lang),'ogLocale':OG[lang],'schema':{'@context':'https://schema.org','@graph':graph}}
        records[stem]={'source':p.name,'parent':parent(stem),'productionIndexCandidate':indexable,'reviewReason':None if indexable else ('fictional demo station' if stem.startswith('sample-') else 'not found page' if stem=='404' else 'legal draft pending approval' if stem in LEGAL else 'live data / content / integration or access approval pending'),'ogType':'article' if isarticle else 'website','locales':locs}; rendered[stem]=(p,source,orig)
    # Validate proposed routes and metadata across all locales, before writing.
    for lang in LANGS:
        assert len({r['locales'][lang]['path'] for r in records.values()})==len(records)
        assert len({r['locales'][lang]['title'] for r in records.values()})==len(records),(lang,'duplicate title')
        assert len({r['locales'][lang]['description'] for r in records.values()})==len(records),(lang,'duplicate description')
    for stem,r in records.items():
        p,source,orig=rendered[stem]; en=r['locales']['en']; assert orig
        # Only edit head: leave body and all existing JS/CSS references intact.
        source,n=re.subn(r'<title\b[^>]*>.*?</title>',lambda _:f'<title data-i18n="seo.title" data-seo-original-key="{html.escape(orig,quote=True)}">{html.escape(en["title"])}</title>',source,count=1,flags=re.S); assert n==1
        source=source.replace('</head>',tags(r)+'</head>',1); p.write_text(source,encoding='utf-8')
        lp=ROOT/'locales/pages'/f'{stem}.js'; text=lp.read_text(encoding='utf-8'); text=re.sub(r'\n?// EVOLA SEO V32 BEGIN\n.*?// EVOLA SEO V32 END\n?', '', text, flags=re.S)
        entries={f'seo.{k}':{l:r['locales'][l][v] for l in LANGS} for k,v in [('title','title'),('description','description'),('ogLocale','ogLocale'),('schema','schema')]}
        lp.write_text(text.rstrip()+'\n// EVOLA SEO V32 BEGIN\nEvolaI18n.add('+json.dumps(entries,ensure_ascii=False,separators=(',',':'))+');\n// EVOLA SEO V32 END\n',encoding='utf-8')
    (ROOT/'seo/page-meta.json').write_text(json.dumps({'version':'V32','mode':'test-noindex','origin':None,'languages':list(LANGS),'defaultLanguage':'hy','socialImage':'brand/evola-social.png','pages':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(records)} pages, {len(records)*len(LANGS)} localized metadata records; {sum(r["productionIndexCandidate"] for r in records.values())} candidate pages per language')

if __name__=='__main__': main()

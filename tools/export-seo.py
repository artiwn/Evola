#!/usr/bin/env python3
"""Export SEO data for Bitrix after the production origin and content have been approved.
Does not change the test site; outputs files in an explicitly selected separate directory.
"""
import argparse, csv, json, copy, re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin', required=True, help='Final HTTPS origin (no path)')
    parser.add_argument('--output', required=True, type=Path, help='Directory outside the test site')
    parser.add_argument('--approve-candidates', action='store_true', required=True, help='Confirm that the proposed indexable pages have been reviewed and approved')
    args=parser.parse_args(); u=urlsplit(args.origin)
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.path not in ('','/') or u.query or u.fragment or u.port or not re.fullmatch(r'[A-Za-z0-9.-]+',u.hostname): parser.error('Use an HTTPS origin, e.g. https://example.invalid, without a path or port.')
    origin='https://'+u.netloc.lower(); output=args.output.resolve()
    if output==ROOT or ROOT in output.parents: parser.error('Output must be outside the test site; never replace the test robots.txt.')
    data=json.loads((ROOT/'seo/page-meta.json').read_text()); langs=data['languages']; pages=data['pages']; image=origin+'/'+data['socialImage']
    def url(k,l): return origin+pages[k]['locales'][l]['path']
    def variants(k): return {**{l:url(k,l) for l in langs},'x-default':url(k,data['defaultLanguage'])}
    entries=[]; ns='http://www.sitemaps.org/schemas/sitemap/0.9'; xhtml='http://www.w3.org/1999/xhtml'; ET.register_namespace('',ns);ET.register_namespace('xhtml',xhtml); sitemap=ET.Element('{'+ns+'}urlset')
    for k,p in pages.items():
        for l in langs:
            item=p['locales'][l]; approved=p['productionIndexCandidate']; canonical=url(k,l) if k!='404' else None
            alternatives=variants(k) if approved else {}
            schema=copy.deepcopy(item['schema']); graph=schema['@graph']
            if canonical: graph[0]['url']=canonical
            for obj in graph:
                if obj['@type']=='Organization':obj.update(url=origin+'/',logo=origin+'/brand/evola-mark.svg')
                elif obj['@type']=='WebSite':obj.update(url=origin+'/')
                elif obj['@type']=='Article' and canonical:obj.update(mainEntityOfPage=canonical)
            if approved and k!='index':
                path=[]; curr=k
                while curr is not None: path.append(curr);curr=pages[curr]['parent']
                path.reverse(); graph.append({'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i+1,'name':pages[node]['locales'][l]['label'],'item':url(node,l)} for i,node in enumerate(path)]})
            e={'source':p['source'],'language':l,'path':item['path'],'title':item['title'],'description':item['description'],'robots':'index, follow' if approved else 'noindex, follow','canonical':canonical,'hreflang':alternatives,'openGraph':{'site_name':'Evola','type':p['ogType'],'title':item['title'],'description':item['description'],'url':canonical,'locale':item['ogLocale'],'localeAlternates':[p['locales'][a]['ogLocale'] for a in langs if a!=l],'image':image,'imageWidth':1200,'imageHeight':630,'imageAlt':'Evola'},'twitter':{'card':'summary_large_image','title':item['title'],'description':item['description'],'image':image,'imageAlt':'Evola'},'schema':schema,'reviewReason':p['reviewReason']}
            entries.append(e)
            if approved:
                el=ET.SubElement(sitemap,'{'+ns+'}url'); ET.SubElement(el,'{'+ns+'}loc').text=canonical
                for code,href in alternatives.items(): ET.SubElement(el,'{'+xhtml+'}link',{'rel':'alternate','hreflang':code,'href':href})
    output.mkdir(parents=True,exist_ok=True); (output/'seo-production.json').write_text(json.dumps({'origin':origin,'mode':'production-import-draft','entries':entries},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    cols=['source','language','path','title','description','robots','canonical','reviewReason']
    with (output/'seo-bitrix.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader();writer.writerows({k:e[k] for k in cols} for e in entries)
    ET.indent(sitemap,space='  '); ET.ElementTree(sitemap).write(output/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    (output/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+origin+'/sitemap.xml\n',encoding='utf-8')
    print(f'{len(entries)} metadata records; {len(sitemap)} candidate sitemap URLs; output: {output}')
if __name__=='__main__':main()

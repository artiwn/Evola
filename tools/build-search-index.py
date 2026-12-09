#!/usr/bin/env python3
"""Regenerate static V30 search indexes from the existing HTML and locale dictionaries.
Run from any working directory: python tools/build-search-index.py
Requires beautifulsoup4; no dependency is needed by the deployed website.
"""
from pathlib import Path
import json, re
from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parents[1]
LANGS = ('hy', 'ru', 'en', 'ka')

def dictionaries(path):
    text = path.read_text(encoding='utf-8')
    result = {}
    for m in re.finditer(r'EvolaI18n\.add\(', text):
        values, _ = json.JSONDecoder().raw_decode(text[m.end():])
        result.update(values)
    return result

def clean(text):
    return ' '.join(text.split())

def localize(soup, dictionary, lang):
    def value(key):
        return dictionary[key].get(lang, dictionary[key].get('en'))
    for node in soup.select('[data-i18n]'):
        if node.parent is not None:
            node.clear(); node.append(str(value(node['data-i18n']) or ''))
    for node in soup.select('[data-i18n-html]'):
        if node.parent is not None:
            fragment = BeautifulSoup(str(value(node['data-i18n-html']) or ''), 'html.parser')
            node.clear()
            for item in list(fragment.contents): node.append(item)
    for node in soup.select('[data-i18n-slots]'):
        if node.parent is None: continue
        elements = [x for x in node.contents if not isinstance(x, NavigableString)]
        for slot, key in json.loads(node['data-i18n-slots']).items():
            i = int(slot)
            start = 0 if i == 0 else node.contents.index(elements[i-1])+1
            stop = node.contents.index(elements[i]) if i < len(elements) else len(node.contents)
            for child in list(node.contents[start:stop]):
                if isinstance(child, NavigableString): child.extract()
            insert_at = node.contents.index(elements[i]) if i < len(elements) else len(node.contents)
            node.insert(insert_at, str(value(key) or ''))

SPECIAL_LABELS = {
    'index': {'en':'Evola — Home','ru':'Evola — Главная','hy':'Evola — Գլխավոր','ka':'Evola — მთავარი'},
    'map': {'en':'Station map','ru':'Карта станций','hy':'Լիցքավորման կայանների քարտեզ','ka':'დამტენი სადგურების რუკა'},
    'platform': {'en':'Platform','ru':'Платформа','hy':'Հարթակ','ka':'პლატფორმა'},
    'demo': {'en':'Request a demo','ru':'Запросить демо','hy':'Պատվիրել ցուցադրություն','ka':'დემოს მოთხოვნა'},
    'schedule-demo': {'en':'Schedule a demo','ru':'Записаться на демо','hy':'Ամրագրել ցուցադրության ժամ','ka':'დემოს დაგეგმვა'},
    'login': {'en':'Log in','ru':'Вход','hy':'Մուտք','ka':'შესვლა'},
}
# Search-only aliases for common spellings and industry vocabulary.
ALIASES = {
    'feature-billing': {'en':'billing invoice payment refund reconciliation','ru':'биллинг счета платежи возврат сверка','hy':'բիլինգ վճարումներ հաշիվներ վերադարձ հաշվարկներ','ka':'ბილინგი ანგარიშები გადახდები დაბრუნება'},
    'feature-fiscalization': {'en':'fiscal receipt e-HDM SRC','ru':'фискализация электронный чек ККМ е-ХДМ e-HDM КГД','hy':'ֆիսկալացում էլեկտրոնային ՀԴՄ կտրոն ՊԵԿ e-HDM','ka':'ფისკალიზაცია ელექტრონული ქვითარი e-HDM'},
    'pricing': {'en':'pricing tariffs cost calculator ROI','ru':'тарифы цены стоимость калькулятор окупаемость ROI','hy':'սակագներ գներ արժեք հաշվիչ շահութաբերություն ROI','ka':'ტარიფები ფასები ღირებულება კალკულატორი უკუგება ROI'},
    'map': {'en':'charging stations charger map','ru':'карта зарядных станций зарядка','hy':'լիցքավորման կայաններ քարտեզ','ka':'დამტენი სადგურები რუკა'},
}

def page_record(path, shared, lang):
    soup = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
    local = shared | dictionaries(ROOT/'locales/pages'/f'{path.stem}.js')
    localize(soup, local, lang)
    title = clean(soup.title.get_text(' '))
    title = re.sub(r'\s*[|—–-]\s*Evola\s*$', '', title, flags=re.I)
    original_title = title
    crumb = soup.select_one('.crumb')
    if crumb:
        label = clean(crumb.get_text(' ')).rsplit('/', 1)[-1].strip()
        if label: title = label
    title = SPECIAL_LABELS.get(path.stem, {}).get(lang, title)
    main = soup.main
    for element in main.select('script, style, nav, .crumb, svg, form, noscript, [aria-hidden="true"]'):
        if element.parent is not None: element.decompose()
    headings = [clean(x.get_text(' ')) for x in main.select('h1,h2,h3,h4')]
    # Keep full static main text, including localized FAQ and tab panels, without repeated site chrome.
    paragraphs = [clean(x) for x in main.stripped_strings if clean(x)]
    return [path.name, title, ' '.join([original_title, *headings, ALIASES.get(path.stem, {}).get(lang, '')]), ' '.join(paragraphs)]

if __name__ == '__main__':
    shared = dictionaries(ROOT/'locales/shared.js')
    # Error page and fictional station records are deliberately not discoverable as content.
    pages = sorted(p for p in ROOT.glob('*.html') if p.stem != '404' and not p.stem.startswith('sample-'))
    out = ROOT/'assets/js/search-index'; out.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        records = [page_record(p, shared, lang) for p in pages]
        target = out/f'{lang}.js'
        target.write_text('/* Generated by tools/build-search-index.py. Do not edit. */\nwindow.EvolaSearch.register('+json.dumps(lang)+','+json.dumps(records, ensure_ascii=False, separators=(',',':'))+');\n', encoding='utf-8')
        print(lang, len(records), target.stat().st_size)

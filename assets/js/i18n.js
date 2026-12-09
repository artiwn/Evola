/* Single language runtime for every EVOLA page. */
window.EvolaI18n=(()=>{
 const supported=['hy','en','ru','ka'];const dictionary=Object.create(null);let saved;try{saved=localStorage.getItem('evola-locale')}catch{}
 const requested=new URLSearchParams(location.search).get('lang');const browser=(navigator.language||'').split('-')[0];const lang=[requested,saved,browser,'hy'].find(l=>supported.includes(l));
 try{localStorage.setItem('evola-locale',lang)}catch{} document.documentElement.lang=lang;
 function t(key){const v=dictionary[key];return v?(Object.hasOwn(v,lang)?v[lang]:v.en):key}
 function add(values){Object.assign(dictionary,values)}
 function apply(root=document){
  for(const el of root.querySelectorAll('[data-i18n]'))el.textContent=t(el.dataset.i18n);
  for(const el of root.querySelectorAll('[data-i18n-html]'))el.innerHTML=t(el.dataset.i18nHtml);
  for(const el of root.querySelectorAll('[data-i18n-attrs]'))for(const [attr,key] of Object.entries(JSON.parse(el.dataset.i18nAttrs))){const val=t(key);if(val===null)el.removeAttribute(attr);else el.setAttribute(attr,Array.isArray(val)?val.join(' '):val)}
  for(const el of root.querySelectorAll('[data-i18n-slots]')){const map=JSON.parse(el.dataset.i18nSlots);const elems=Array.from(el.children);for(const [raw,key] of Object.entries(map)){const i=Number(raw);let node=i===0?el.firstChild:elems[i-1].nextSibling;const end=elems[i]||null;while(node&&node!==end){const next=node.nextSibling;if(node.nodeType===Node.TEXT_NODE)node.remove();node=next}el.insertBefore(document.createTextNode(t(key)),end)}}
 }
 function change(next){if(!supported.includes(next)||next===lang)return;try{localStorage.setItem('evola-locale',next)}catch{}const url=new URL(location.href);url.searchParams.set('lang',next);location.assign(url.href)}
 function localizeLinks(root=document){for(const a of root.querySelectorAll('a[href]')){const href=a.getAttribute('href');if(!/^[\w-]+\.html(?:[?#]|$)/.test(href))continue;const u=new URL(href,location.href);u.searchParams.set('lang',lang);a.setAttribute('href',u.pathname.split('/').pop()+u.search+u.hash)}}
 function url(href){const u=new URL(href,location.href);u.searchParams.set('lang',lang);return u.pathname.split('/').pop()+u.search+u.hash}
 function observeLinks(){const obs=new MutationObserver(records=>{for(const record of records)for(const node of record.addedNodes){if(node.nodeType!==1)continue;if(node.matches('a[href]')){const h=node.getAttribute('href');if(/^[\w-]+\.html(?:[?#]|$)/.test(h))node.setAttribute('href',url(h))}localizeLinks(node)}});obs.observe(document.body,{childList:true,subtree:true});localizeLinks();}
 function display(value){return t(window.EvolaI18n.displayKeys?.[value]||value)}
 function status(value){const s=String(value);return display(s.charAt(0).toUpperCase()+s.slice(1).toLowerCase())}
 function count(n,kind){const forms={en:{locations:['location','locations'],results:['result','results']},ru:{locations:['станция','станции','станций'],results:['результат','результата','результатов']},hy:{locations:['կայան'],results:['արդյունք']},ka:{locations:['სადგური'],results:['შედეგი']}};const a=forms[lang][kind],i=lang==='ru'?(n%10===1&&n%100!==11?0:n%10>=2&&n%10<=4&&(n%100<12||n%100>14)?1:2):lang==='en'?(n===1?0:1):0;return new Intl.NumberFormat(lang).format(n)+' '+a[i]}
 return {lang,supported,t,add,apply,change,localizeLinks,url,observeLinks,display,status,count};
})();

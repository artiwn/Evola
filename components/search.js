/* V30 — shared, local, language-aware site search. No external search service. */
EvolaI18n.add({
 'search.title':{en:'Search the site',ru:'Поиск по сайту',hy:'Որոնում կայքում',ka:'ძიება საიტზე'},
 'search.placeholder':{en:'Search pages, articles, features…',ru:'Страницы, статьи, возможности…',hy:'Էջեր, հոդվածներ, հնարավորություններ…',ka:'გვერდები, სტატიები, ფუნქციები…'},
 'search.close':{en:'Close search',ru:'Закрыть поиск',hy:'Փակել որոնումը',ka:'ძიების დახურვა'},
 'search.clear':{en:'Clear search',ru:'Очистить поиск',hy:'Մաքրել որոնումը',ka:'ძიების გასუფთავება'},
 'search.hint':{en:'Enter at least two characters to search the site.',ru:'Введите не менее двух символов для поиска по сайту.',hy:'Կայքում որոնելու համար մուտքագրեք առնվազն երկու նիշ։',ka:'საიტზე მოსაძებნად შეიყვანეთ სულ მცირე ორი სიმბოლო.'},
 'search.loading':{en:'Loading the search index…',ru:'Загрузка поискового индекса…',hy:'Որոնման ինդեքսը բեռնվում է…',ka:'ძიების ინდექსი იტვირთება…'},
 'search.failed':{en:'Search could not load. Please try again.',ru:'Не удалось загрузить поиск. Попробуйте ещё раз.',hy:'Չհաջողվեց բեռնել որոնումը։ Փորձեք կրկին։',ka:'ძიება ვერ ჩაიტვირთა. სცადეთ ხელახლა.'},
 'search.retry':{en:'Try again',ru:'Повторить',hy:'Կրկին փորձել',ka:'ხელახლა ცდა'},
 'search.empty':{en:'No results found. Try a shorter or different query.',ru:'Ничего не найдено. Попробуйте сократить или изменить запрос.',hy:'Արդյունքներ չեն գտնվել։ Փորձեք ավելի կարճ կամ այլ հարցում։',ka:'შედეგები ვერ მოიძებნა. სცადეთ უფრო მოკლე ან სხვა მოთხოვნა.'}
});
window.EvolaSearch=(()=>{
 const indexes=new Map(),pending=new Map();
 const lang=EvolaI18n.lang;
 const t=EvolaI18n.t;
 const normalize=s=>String(s).normalize('NFKC').toLocaleLowerCase(lang).replace(/ё/g,'е').replace(/[^\p{L}\p{N}\p{M}]+/gu,' ').trim();
 function register(code,records){
  if(!EvolaI18n.supported.includes(code)||!Array.isArray(records))return;
  // The index is generated from the public source files, never from form submissions.
  indexes.set(code,records.filter(r=>Array.isArray(r)&&r.length===4&&/^[\w-]+\.html$/.test(r[0])).map(([href,title,headings,body])=>({href,title,body,nt:normalize(title),nh:normalize(headings),nb:normalize(body)})));
 }
 function load(){
  if(indexes.has(lang))return Promise.resolve(indexes.get(lang));
  if(pending.has(lang))return pending.get(lang);
  const promise=new Promise((resolve,reject)=>{
   const script=document.createElement('script');
   script.src=new URL('assets/js/search-index/'+lang+'.js',document.baseURI).href;
   let timer,settled=false;
   const finish=(ok)=>{if(settled)return;settled=true;clearTimeout(timer);script.remove();pending.delete(lang);ok&&indexes.has(lang)?resolve(indexes.get(lang)):reject(new Error('Search index unavailable'));};
   script.onload=()=>finish(true);script.onerror=()=>finish(false);
   timer=setTimeout(()=>finish(false),10000);document.head.append(script);
  });
  pending.set(lang,promise);return promise;
 }
 function find(query){
  const q=normalize(query),words=[...new Set(q.split(' ').filter(Boolean))];
  if([...q].length<2||!words.length)return [];
  return (indexes.get(lang)||[]).flatMap(r=>{
   const hay=r.nt+' '+r.nh+' '+r.nb;
   if(!words.every(w=>hay.includes(w)))return [];
   let score=(r.nt===q?200:r.nt.startsWith(q)?120:r.nt.includes(q)?90:0)+(r.nh.includes(q)?40:0)+(r.nb.includes(q)?12:0);
   for(const w of words)score+=(r.nt.includes(w)?30:0)+(r.nh.includes(w)?10:0)+(r.nb.includes(w)?2:0);
   return [{href:r.href,title:r.title,body:r.body,score}];
  }).sort((a,b)=>b.score-a.score||a.title.localeCompare(b.title,lang));
 }
 function snippet(body,query){
  const words=normalize(query).split(' ').filter(Boolean);
  const chunks=body.split(/\s+/u);let start=chunks.findIndex(s=>words.some(w=>normalize(s).includes(w)));
  if(start<0)start=0;start=Math.max(0,start-7);
  let text='';let i=start;
  for(;i<chunks.length;i++){if(text&&text.length+chunks[i].length+1>180)break;text+=(text?' ':'')+chunks[i];}
  if(text.length>180)text=[...text].slice(0,177).join('')+'…';
  return (start?'…':'')+text+(i<chunks.length?'…':'');
 }
 function init(){
  const trigger=document.getElementById('siteSearchButton');if(!trigger||document.getElementById('siteSearchDialog'))return;
  const dialog=document.createElement('dialog');dialog.id='siteSearchDialog';dialog.setAttribute('aria-labelledby','siteSearchTitle');
  // Static structure only; all search-result and translated text is inserted through textContent.
  dialog.innerHTML='<div class="site-search-head"><h2 id="siteSearchTitle"></h2><button type="button" class="btn secondary small" id="siteSearchClose">×</button></div><form id="siteSearchForm" role="search"><input id="siteSearchInput" type="search" autocomplete="off" maxlength="200" spellcheck="false"/><button type="button" class="btn secondary small" id="siteSearchClear" hidden>×</button></form><p id="siteSearchStatus" role="status" aria-live="polite" aria-atomic="true"></p><button id="siteSearchRetry" type="button" class="btn secondary small" hidden></button><ul id="siteSearchResults"></ul>';
  document.body.append(dialog);
  const $=id=>document.getElementById(id),input=$('siteSearchInput'),status=$('siteSearchStatus'),list=$('siteSearchResults'),retry=$('siteSearchRetry'),clear=$('siteSearchClear'),close=$('siteSearchClose');
  trigger.setAttribute('aria-controls',dialog.id);trigger.setAttribute('aria-haspopup','dialog');trigger.setAttribute('title',t('search.title'));trigger.setAttribute('aria-label',t('search.title'));
  $('siteSearchTitle').textContent=t('search.title');$('siteSearchForm').setAttribute('aria-label',t('search.title'));
  input.placeholder=t('search.placeholder');input.setAttribute('aria-label',t('search.title'));
  for(const [el,key] of [[close,'search.close'],[clear,'search.clear']]){el.setAttribute('aria-label',t(key));el.title=t(key);}
  retry.textContent=t('search.retry');
  let serial=0;
  async function update(){
   const token=++serial,q=input.value.trim();clear.hidden=!input.value;retry.hidden=true;list.replaceChildren();
   if([...normalize(q)].length<2){status.textContent=t('search.hint');return;}
   if(!indexes.has(lang))status.textContent=t('search.loading');
   try{await load();}catch{if(token===serial&&dialog.open){status.textContent=t('search.failed');retry.hidden=false;}return;}
   if(token!==serial||!dialog.open)return;
   const results=find(q);status.textContent=results.length?EvolaI18n.count(results.length,'results'):t('search.empty');
   for(const r of results){const li=document.createElement('li'),a=document.createElement('a'),title=document.createElement('strong'),p=document.createElement('span');a.href=EvolaI18n.url(r.href);title.textContent=r.title;p.textContent=snippet(r.body,q);a.append(title,p);li.append(a);list.append(li);}
  }
  trigger.addEventListener('click',()=>{if(dialog.open)return;const nav=document.getElementById('nav');nav?.classList.remove('open');document.getElementById('menu')?.setAttribute('aria-expanded','false');dialog.showModal();input.focus();update();});
  input.addEventListener('input',update);$('siteSearchForm').addEventListener('submit',e=>{e.preventDefault();update();});
  retry.addEventListener('click',update);clear.addEventListener('click',()=>{input.value='';update();input.focus();});
  close.addEventListener('click',()=>dialog.close());dialog.addEventListener('keydown',e=>{if(e.key==='Escape'&&dialog.open){e.preventDefault();e.stopPropagation();dialog.close();}});dialog.addEventListener('close',()=>{serial++;trigger.focus();});
 }
 return {register,init,find};
})();

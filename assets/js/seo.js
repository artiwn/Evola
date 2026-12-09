/* V32: localized head metadata for the offline test site. All pages remain noindex. */
(()=>{
  const i18n=window.EvolaI18n;
  i18n.apply(document.head);
  const locales={hy:'hy_AM',ru:'ru_RU',en:'en_US',ka:'ka_GE'};
  const alternatives=Object.entries(locales).filter(([l])=>l!==i18n.lang).map(([,v])=>v);
  document.head.querySelectorAll('meta[property="og:locale:alternate"]').forEach((el,i)=>el.content=alternatives[i]);
  const node=document.getElementById('evola-seo-schema');
  if(node) node.textContent=JSON.stringify(i18n.t('seo.schema'));
})();

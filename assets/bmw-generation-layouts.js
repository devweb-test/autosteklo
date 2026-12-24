/* Search the fixed compact BMW grid; the source links work without JavaScript. */
(() => {
  'use strict';
  const root=document.querySelector('.cr-root[data-native-products="bmw-3-series"]');
  const layout=root?.querySelector('#cr-generation-layout');
  const search=root?.querySelector('#cr-directory-search');
  if (!layout || !search) return;
  const normalize=value=>value.toLowerCase().replace(/ё/g,'е').replace(/[^a-zа-я0-9]/g,'');
  const aliases={SED:'седан',CAB:'кабриолет',EST:'универсал',CPE:'купе',HBK:'хэтчбек'};
  const records=[...layout.querySelectorAll('a[data-directory-name]')].map(link=>{
    const name=link.dataset.directoryName,body=name.match(/^\S+\s+(\S+)/)?.[1];
    return {link,text:normalize(name+' '+(aliases[body] || ''))};
  });
  const empty=root.querySelector('#cr-directory-empty'),status=layout.querySelector('[role=status]');
  function refresh(announce=false) {
    const query=normalize(search.value);let visible=0;
    for (const record of records) {
      record.link.hidden=Boolean(query) && !record.text.includes(query);
      if (!record.link.hidden) visible++;
    }
    if (empty) empty.hidden=visible>0;
    if (announce && status) status.textContent=visible ? `Найдено вариантов кузова: ${visible}` : 'Кузова по этому запросу не найдены';
  }
  // Runs after the shared search, retaining its saved query and local navigation.
  search.addEventListener('input',()=>refresh(true));
  refresh();
})();

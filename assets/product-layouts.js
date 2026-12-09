/* Attribute presentation only: all source values and links remain in the page. */
(() => {
  'use strict';
  const page=document.querySelector('.cr-native-product');
  const specs=page?.querySelector('#cr-product-specs');
  if (!specs) return;
  const views=['rows','grid','summary'];
  let saved={};
  try {saved=JSON.parse(sessionStorage.getItem('cro:product:specs')) || {};} catch {}
  const requested=new URLSearchParams(location.search).get('specs');
  let view=views.includes(requested) ? requested : views.includes(saved.view) ? saved.view : 'grid';
  let expanded=saved.expanded===true;
  const buttons=[...specs.querySelectorAll('[data-spec-view-button]')];
  const toggle=specs.querySelector('.cr-spec-code-toggle');
  const codes=[...specs.querySelectorAll('[data-spec-key=eurocode],[data-spec-key=oem]')];
  function render() {
    specs.dataset.specView=view;
    for (const button of buttons) {
      const active=button.dataset.specViewButton===view;
      button.setAttribute('aria-pressed',String(active));
      button.classList.toggle('a-btn-outline',!active);
      button.classList.toggle('a-btn-red2',active);
    }
    specs.querySelector('.cr-spec-vehicle').hidden=view==='rows';
    toggle.hidden=view!=='summary';
    toggle.setAttribute('aria-expanded',String(expanded));
    toggle.textContent=expanded ? 'Скрыть коды стекла' : 'Показать коды стекла';
    for (const code of codes) code.hidden=view==='summary'&&!expanded;
  }
  function save() {
    try {sessionStorage.setItem('cro:product:specs',JSON.stringify({view,expanded}));} catch {}
  }
  for (const button of buttons) button.addEventListener('click',() => {
    view=button.dataset.specViewButton;render();save();
    const url=new URL(location.href);url.searchParams.set('specs',view);
    try {history.replaceState(null,'',url.pathname+url.search+url.hash);} catch {}
  });
  toggle.addEventListener('click',() => {expanded=!expanded;render();save();});
  page.querySelector('[data-product-service-order]')?.addEventListener('click',event => {
    const root=page.querySelector('.cr-native-price');
    root.dispatchEvent(new CustomEvent('catalog:product-order',{detail:{productId:event.currentTarget.dataset.productServiceOrder,mode:'install'}}));
  });
  render();
})();

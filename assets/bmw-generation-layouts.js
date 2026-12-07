/* Three views over the same source links. No product or customer data is copied. */
(() => {
  'use strict';
  const root = document.querySelector('.cr-root[data-native-products="bmw-3-series"]');
  const original = root?.querySelector('#cr-generations');
  const search = root?.querySelector('#cr-directory-search');
  if (!original || !search || root.querySelector('#cr-generation-layout')) return;

  const links = [...original.querySelectorAll(':scope > a[data-directory-name]')];
  const records = links.map(link => {
    const match = link.dataset.directoryName.match(/^(.*?)\s+\((\d{4})\s*-\s*(\d{4})?\s*\)\s*\[([^\]]+)\]$/);
    return match && {link,body:match[1],start:Number(match[2]),end:match[3] ? Number(match[3]) : null,code:match[4]};
  });
  // Keep the original list intact if a future snapshot has an unknown format.
  if (!records.length || records.some(record => !record)) return;
  const definitions = [
    {key:'e30',name:'E30',matches:r => r.code === 'E30'},
    {key:'e36',name:'E36',matches:r => r.code === 'E36'},
    {key:'e46',name:'E46 / Compact',tab:'E46',matches:r => r.code.startsWith('E46')},
    {key:'e90',name:'E90–E93',matches:r => /^E9[0-3]$/.test(r.code)},
    {key:'f30',name:'F30 / F31',matches:r => ['F30','F31'].includes(r.code)},
    {key:'f34',name:'F34 Gran Turismo',tab:'F34',matches:r => r.code.startsWith('F34')},
    {key:'g20',name:'G20',matches:r => r.code === 'G20'}
  ];
  const groups = definitions.map(group => {
    const members = records.filter(group.matches);
    const start = Math.min(...members.map(r => r.start));
    const end = members.some(r => !r.end) ? null : Math.max(...members.map(r => r.end));
    return {...group,members,years:end ? `${start}–${end}` : `с ${start}`};
  }).filter(group => group.members.length);
  if (groups.reduce((count,group) => count + group.members.length,0) !== records.length) return;

  const storageKey = 'cro:generations:bmw-3-series';
  let saved = {};
  try { saved = JSON.parse(sessionStorage.getItem(storageKey)) || {}; } catch {}
  const requested = new URLSearchParams(location.search).get('view');
  const views = ['groups','grid','tabs'];
  const state = {
    view:views.includes(requested) ? requested : views.includes(saved.view) ? saved.view : 'groups',
    expanded:groups.some(g => g.key === saved.expanded) || saved.expanded === null ? saved.expanded : 'e46',
    tab:groups.some(g => g.key === saved.tab) ? saved.tab : 'e46'
  };
  const normalize = value => value.toLowerCase().replace(/ё/g,'е').replace(/[^a-zа-я0-9]/g,'');
  const aliases = {SED:'седан',CAB:'кабриолет',EST:'универсал',CPE:'купе',HBK:'хэтчбек'};
  const create = (tag,className,text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  };
  const layout = create('div','cr-generation-layout');
  layout.id = 'cr-generation-layout';
  const toolbar = create('div','cr-generation-toolbar');
  toolbar.setAttribute('role','group');
  toolbar.setAttribute('aria-label','Вид списка кузовов');
  toolbar.append(create('span','cr-generation-view-label','Вид списка:'));
  const viewButtons = new Map();
  for (const [view,label] of [['groups','Группы поколений'],['grid','Компактная сетка'],['tabs','Поколения во вкладках']]) {
    const button = create('button','cr-btn a-btn a-btn-outline cr-outline',label);
    button.type = 'button'; button.dataset.generationView = view;
    button.setAttribute('aria-controls','cr-generation-layout-content');
    button.addEventListener('click',() => {
      state.view = view; refresh(); persist();
      const url = new URL(location.href); url.searchParams.set('view',view);
      try { history.replaceState(null,'',url.pathname + url.search + url.hash); } catch {}
    });
    viewButtons.set(view,button); toolbar.append(button);
  }
  // Put the view switch next to the existing native search, without replacing it.
  search.closest('.catalog-search').before(toolbar);
  const tabs = create('div','cr-generation-tabs');
  tabs.setAttribute('role','group'); tabs.setAttribute('aria-label','Поколение BMW 3 Series');
  const panelTitle = create('div','cr-generation-panel-title');
  const families = create('div','cr-generation-families');
  families.id = 'cr-generation-layout-content';
  const status = create('span','cr-sr');
  status.setAttribute('role','status'); status.setAttribute('aria-live','polite');
  layout.append(tabs,panelTitle,families,status);
  original.before(layout);

  for (const group of groups) {
    const tab = create('button','cr-generation-tab',group.tab || group.name);
    tab.type = 'button'; tab.dataset.generationTab = group.key;
    tab.setAttribute('aria-controls','cr-generation-family-' + group.key);
    tab.addEventListener('click',() => { state.tab = group.key; refresh(); persist(); });
    tabs.append(tab); group.tabButton = tab;
    const family = create('div','cr-generation-family');
    family.id = 'cr-generation-family-' + group.key; family.dataset.family = group.key;
    const toggle = create('button','cr-generation-family-toggle');
    toggle.type = 'button'; toggle.setAttribute('aria-controls','cr-generation-body-' + group.key);
    toggle.append(create('span','cr-generation-family-name',group.name),create('span','cr-generation-family-years',group.years));
    const chevron = create('span','cr-generation-chevron'); chevron.setAttribute('aria-hidden','true'); toggle.append(chevron);
    toggle.addEventListener('click',() => {
      state.expanded = state.expanded === group.key ? null : group.key;
      if (search.value.trim()) { search.value = ''; search.dispatchEvent(new Event('input',{bubbles:true})); }
      refresh(); persist();
    });
    const body = create('div','cr-generation-grid');
    body.id = 'cr-generation-body-' + group.key;
    body.setAttribute('role','group'); body.setAttribute('aria-label','Кузова ' + group.name);
    for (const record of group.members) {
      record.link.className = 'cr-generation-option';
      record.link.setAttribute('aria-label',record.link.dataset.directoryName);
      record.main = create('span','cr-generation-option-main');
      record.meta = create('span','cr-generation-option-meta');
      record.link.replaceChildren(record.main,record.meta);
      body.append(record.link);
    }
    family.append(toggle,body); families.append(family);
    Object.assign(group,{family,toggle,body});
  }
  const empty = root.querySelector('#cr-directory-empty');
  if (empty) layout.append(empty);

  function persist() {
    try { sessionStorage.setItem(storageKey,JSON.stringify(state)); } catch {}
  }

  function refresh(announce=false) {
    layout.dataset.view = state.view;
    const query = normalize(search.value);
    let visible = 0;
    for (const record of records) {
      const text = record.link.dataset.directoryName + ' ' + (aliases[record.body.split(' ')[1]] || '');
      record.link.hidden = Boolean(query) && !normalize(text).includes(query);
      if (!record.link.hidden) visible++;
    }
    for (const [view,button] of viewButtons) {
      const active = view === state.view;
      button.setAttribute('aria-pressed',String(active));
      button.classList.toggle('cr-outline',!active);
      button.classList.toggle('a-btn-outline',!active);
      button.classList.toggle('a-btn-red2',active);
    }
    const searching = Boolean(query);
    tabs.hidden = state.view !== 'tabs' || searching;
    panelTitle.hidden = state.view !== 'tabs' || searching;
    const selected = groups.find(g => g.key === state.tab) || groups[0];
    panelTitle.textContent = selected.name + ' · ' + selected.years;
    for (const group of groups) {
      const matching = group.members.some(r => !r.link.hidden);
      group.family.hidden = !matching || (state.view === 'tabs' && !searching && group !== selected);
      group.body.hidden = state.view === 'groups' && !searching && state.expanded !== group.key;
      group.toggle.setAttribute('aria-expanded',String(!group.body.hidden));
      group.toggle.hidden = state.view !== 'groups';
      group.tabButton.setAttribute('aria-pressed',String(group === selected));
      const includeCode = state.view === 'grid' || (state.view === 'tabs' && searching) || ['e90','f30'].includes(group.key);
      for (const record of group.members) {
        record.main.textContent = record.body + (!includeCode && record.code === 'E46 COMPACT' ? ' · Compact' : '');
        const years = record.end ? `${record.start}–${record.end}` : `с ${record.start}`;
        record.meta.textContent = years + (includeCode ? ' · ' + record.code : '');
      }
    }
    if (empty) empty.hidden = visible > 0;
    if (announce) status.textContent = visible ? `Найдено вариантов кузова: ${visible}` : 'Кузова по этому запросу не найдены';
  }
  // This listener follows the shared search: source links and saved queries stay in sync.
  search.addEventListener('input',() => refresh(true));
  refresh();
})();

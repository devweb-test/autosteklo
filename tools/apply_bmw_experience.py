"""Build BMW snapshots with the accepted catalogue layout and current shared forms.

Run after apply_catalog_experience.py, which calls this file automatically.
Source-specific content and prices are stored in bmw_catalogue_data.json.
"""
import json,os,re
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
snapshot=json.loads((ROOT/'tools/bmw_catalogue_data.json').read_text())
metadata=json.loads((ROOT/'tools/native_page_metadata.json').read_text())
BASE='https://autosteklo.pro/'
local_pages={BASE+page['path'].removesuffix('index.html'):page['path'] for page in snapshot['pages'].values()}

def crumbs(soup,rel,model):
 nav=soup.select_one('#main .breadcrumbs');nav.clear()
 items=[('Главная','index.html'),('Каталог автостекол','catalog/index.html'),('BMW','catalog/bmw/index.html')]
 if model:items.append(('BMW 3 Series','catalog/bmw/3-series/index.html'))
 for i,(label,path) in enumerate(items):
  item=soup.new_tag('div',attrs={'class':'breadcrumbs-item','itemprop':'itemListElement','itemscope':'','itemtype':'https://schema.org/ListItem'})
  if i==len(items)-1:
   text=soup.new_tag('span',attrs={'class':'breadcrumbs-item__text breadcrumbs-item__current','itemprop':'name','aria-current':'page'});text.string=label;item.append(text)
  else:
   item.append(soup.new_tag('meta',attrs={'itemprop':'name','content':label}));link=soup.new_tag('a',href=rel+path,attrs={'itemprop':'item','class':'breadcrumbs-item__text breadcrumbs-item__link'});link.string=label;item.append(link)
  item.append(soup.new_tag('meta',attrs={'itemprop':'position','content':str(i+1)}));nav.append(item)

def compact_generations(soup,directory):
 layout=soup.new_tag('div',id='cr-generation-layout',attrs={'class':'cr-generation-layout','data-view':'grid'})
 grid=soup.new_tag('div',id='cr-generation-layout-content',attrs={'class':'cr-generation-families','role':'group','aria-label':'Кузова BMW 3 Series'})
 for link in list(directory.select(':scope > a[data-directory-name]')):
  name=link['data-directory-name']
  match=re.fullmatch(r'(.*?)\s+\((\d{4})\s*-\s*(\d{4})?\s*\)\s*\[([^\]]+)\]',name)
  if not match:raise ValueError('Unknown BMW generation: '+name)
  body,start,end,code=match.groups()
  link['class']=['cr-generation-option'];link['aria-label']=name;link.clear()
  title=soup.new_tag('span',attrs={'class':'cr-generation-option-main'});title.string=body
  meta=soup.new_tag('span',attrs={'class':'cr-generation-option-meta'});meta.string=(start+'–'+end if end else 'с '+start)+' · '+code
  link.append(title);link.append(meta);grid.append(link.extract())
 layout.append(grid)
 empty=soup.select_one('#cr-directory-empty')
 if empty:layout.append(empty.extract())
 status=soup.new_tag('span',attrs={'class':'cr-sr','role':'status','aria-live':'polite'});layout.append(status)
 directory.insert_before(layout)

for key,page in snapshot['pages'].items():
 model=key=='bmw-3-series';template=ROOT/('catalog/audi/q8/index.html' if model else 'catalog/audi/index.html')
 soup=BeautifulSoup(template.read_text(),'html.parser');path=page['path'];rel=os.path.relpath(ROOT,(ROOT/path).parent).replace('\\','/')+'/'
 root=soup.select_one('.cr-root');root['data-car-brand']='BMW';root['data-native-products']=key;root['data-directory-key']=key
 soup.body['data-offline-catalog-route']=path.removesuffix('index.html')
 soup.select_one('h1').string='Каталог автостекол BMW'+(' 3 Series' if model else '')+' в Ярославле'
 crumbs(soup,rel,model)
 search=soup.select_one('.catalog-search .cr-sr');search.string='Поиск поколения BMW 3 Series' if model else 'Поиск моделей BMW'
 directory=soup.select_one('#cr-generations' if model else '#cr-directory');directory.clear()
 for record in page['directory']:
  href=rel+record['path'] if record.get('path') else record['url']
  link=soup.new_tag('a',href=href,attrs={'class':'catalog-model generation' if model else 'cr-tile catalog-model','data-directory-name':record['name']})
  label=soup.new_tag('p',attrs={'class':'catalog-mark__title'});label.string=record['name'];link.append(label);directory.append(link)
 if not model:soup.select_one('#cr-directory-title').string='Выберите модель вашего автомобиля'
 cards=BeautifulSoup(page['productsHtml'].replace('{{ROOT}}',rel),'html.parser')
 if model:
  for card in list(cards.select('.product-card')):directory.append(card)
  compact_generations(soup,directory)
 else:
  container=soup.select_one('.cr-native-brand-products .catalog-items');container.clear()
  for card in list(cards.select('.product-card')):container.append(card)
 seo=BeautifulSoup(page['seoHtml'].replace('{{ROOT}}',rel),'html.parser').select_one('.seo');soup.select_one('#catalog-original-blocks .seo').replace_with(seo)
 soup.title.string=metadata[path]['title'];soup.find('meta',attrs={'name':'description'})['content']=metadata[path]['description']
 for canonical in soup.select('link[rel=canonical]'):canonical['href']=page['source']
 for name,value in [('og:url',page['source']),('og:title',metadata[path]['title']),('og:description',metadata[path]['description'])]:
  for meta in soup.select(f'meta[property="{name}"]'):meta['content']=value
 if model:
  # Render the final compact grid in HTML; scripting only improves search.
  version='bmw-compact-grid-20261224'
  soup.head.append(soup.new_tag('link',rel='stylesheet',href=rel+'assets/bmw-generation-layouts.css?v='+version))
  script=soup.new_tag('script',src=rel+'assets/bmw-generation-layouts.js?v='+version,attrs={'defer':''})
  soup.head.append(script)
 target=ROOT/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(str(soup))

# Add local BMW navigation throughout the saved site without changing other links.
for page in ROOT.rglob('*.html'):
 text=page.read_text();soup=BeautifulSoup(text,'html.parser');changed=False
 for anchor in soup.select('a[href]'):
  value=anchor['href']
  if not value.startswith(('https://autosteklo.pro/','http://autosteklo.pro/','/catalog/bmw/')):continue
  parts=urlsplit(urljoin(BASE,value));url='https://autosteklo.pro'+parts.path.rstrip('/')+'/'
  if url in local_pages:
   anchor['href']=os.path.relpath(ROOT/local_pages[url],page.parent).replace('\\','/')+('?' + parts.query if parts.query else '')+('#'+parts.fragment if parts.fragment else '');changed=True
 if changed:page.write_text(str(soup))

print('Updated BMW and BMW 3 Series:',len(snapshot['pages']['bmw']['directory']),'models,',len(snapshot['pages']['bmw-3-series']['directory']),'generations')

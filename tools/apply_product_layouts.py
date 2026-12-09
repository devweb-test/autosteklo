"""Compact product attributes and original replacement steps, without changing prices."""
from pathlib import Path
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
PRODUCT='product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'
VERSION='product-layouts-left-20261209'

def enhance_product(soup,rel):
 product=soup.select_one('.cr-native-product .product')
 attrs=product.select_one('.product-content-info-attrs')
 if not attrs.get('id')=='cr-product-specs':
  attrs['id']='cr-product-specs';attrs['data-spec-view']='rows'
  header=attrs.select_one('.product-content-info-attrs-header')
  toolbar=soup.new_tag('div',attrs={'class':'cr-spec-toolbar','role':'group','aria-label':'Вид характеристик'})
  for view,label in [('rows','Плотные строки'),('grid','Две колонки'),('summary','Кратко')]:
   button=soup.new_tag('button',attrs={'type':'button','class':'a-btn a-btn-outline','data-spec-view-button':view,'aria-pressed':str(view=='rows').lower(),'aria-controls':'cr-product-specs-body'})
   button.string=label;toolbar.append(button)
  header.insert_after(toolbar)
  vehicle=soup.new_tag('div',attrs={'class':'cr-spec-vehicle','hidden':''})
  rows=attrs.select('.product-content-info-attrs-row')
  for index,row in enumerate(rows[:3]):
   value=row.select_one('.product-content-info-attrs-row__value')
   label=soup.new_tag('span')
   for child in list(BeautifulSoup(value.decode_contents(),'html.parser').contents):label.append(child)
   if index==2:label.append(' г.')
   vehicle.append(label)
  toolbar.insert_after(vehicle)
  body=soup.new_tag('div',id='cr-product-specs-body',attrs={'class':'cr-spec-body'})
  attrs.append(body)
  for key,row in zip(['brand','model','year','eurocode','oem','equipment'],rows):
   row['data-spec-key']=key;row['id']='cr-spec-row-'+key;body.append(row.extract())
  toggle=soup.new_tag('button',attrs={'type':'button','class':'cr-spec-code-toggle','aria-expanded':'false','aria-controls':'cr-spec-row-eurocode cr-spec-row-oem','hidden':''})
  toggle.string='Показать коды стекла';body.append(toggle)
 for label,row in zip(attrs.select('.cr-spec-vehicle>span'),attrs.select('.product-content-info-attrs-row')[:3]):
  label['aria-label']=row.select_one('.product-content-info-attrs-row__group').get_text(' ',strip=True)+': '+row.select_one('.product-content-info-attrs-row__value').get_text(' ',strip=True)
 toolbar=attrs.select_one('.cr-spec-toolbar')
 if not toolbar.select_one('[data-spec-view-button=inline]'):
  button=soup.new_tag('button',attrs={'type':'button','class':'a-btn a-btn-outline','data-spec-view-button':'inline','aria-pressed':'false','aria-controls':'cr-product-inline-codes cr-product-specs-body'})
  button.string='Коды сверху';toolbar.append(button)
 if not toolbar.select_one('[data-spec-view-button=left]'):
  button=soup.new_tag('button',attrs={'type':'button','class':'a-btn a-btn-outline','data-spec-view-button':'left','aria-pressed':'false','aria-controls':'cr-product-specs-body'})
  button.string='Слева от цен';toolbar.append(button)
 old_codes=product.select_one('#cr-product-inline-codes')
 if old_codes:old_codes.decompose()
 codes=soup.new_tag('dl',id='cr-product-inline-codes',attrs={'class':'cr-product-inline-codes','aria-label':'Коды стекла','hidden':''})
 for key in ['eurocode','oem']:
  row=attrs.select_one('[data-spec-key='+key+']')
  item=soup.new_tag('div')
  label=soup.new_tag('dt');label.string=row.select_one('.product-content-info-attrs-row__group').get_text(' ',strip=True)+':'
  value=soup.new_tag('dd');value.string=row.select_one('.product-content-info-attrs-row__value').get_text(' ',strip=True)
  item.append(label);item.append(value);codes.append(item)
 product.select_one('h1').insert_after(codes)
 benefits=product.select_one('.product-similar-side')
 benefits['class']=list(dict.fromkeys([*benefits.get('class',[]),'cr-product-benefits']))
 benefits['id']='cr-product-benefits'
 product.select_one('.product-content').insert_after(benefits.extract())
 old=soup.select_one('#cr-product-replacement-wrapper') or soup.select_one('#cr-product-replacement')
 if old:old.decompose()
 steps=BeautifulSoup((ROOT/'tools/product_replacement_steps.html.txt').read_text().replace('{{ROOT}}',rel),'html.parser').select_one('.typical2-steps')
 wrapper=soup.new_tag('div',id='cr-product-replacement-wrapper',attrs={'class':'base-wrapper'})
 wrapper.append(steps)
 centers=soup.select_one('.cr-native-product .departments').find_parent('div',class_='base-wrapper')
 centers.insert_after(wrapper)

def attach_resources(soup,rel):
 for node in soup.select('[data-product-layouts-resource]'):node.decompose()
 native=soup.new_tag('link',rel='stylesheet',href=rel+'assets/product-replacement-native.css?v='+VERSION,attrs={'data-product-layouts-resource':'true','data-cro-resource':'true'})
 css=soup.new_tag('link',rel='stylesheet',href=rel+'assets/product-layouts.css?v='+VERSION,attrs={'data-product-layouts-resource':'true','data-cro-resource':'true'})
 js=soup.new_tag('script',src=rel+'assets/product-layouts.js?v='+VERSION,attrs={'defer':'','data-product-layouts-resource':'true','data-cro-resource':'true'})
 soup.head.append(native);soup.head.append(css);soup.head.append(js)

if __name__=='__main__':
 target=ROOT/PRODUCT;soup=BeautifulSoup(target.read_text(),'html.parser')
 enhance_product(soup,'../../');attach_resources(soup,'../../');target.write_text(str(soup))
 print('Updated product: 5 attribute views, raised benefits, 9 original replacement steps')

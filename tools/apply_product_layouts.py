"""Fixed right-hand product attributes, compact benefits and original service steps."""
from pathlib import Path
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
PRODUCT='product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'
VERSION='product-details-right-h1-40-20261209'

def enhance_product(soup,rel):
 product=soup.select_one('.cr-native-product .product')
 attrs=product.select_one('.product-content-info-attrs')
 attrs['id']='cr-product-specs';attrs['data-spec-view']='right'
 soup.select_one('.cr-native-product')['data-spec-layout']='right'
 rows=attrs.select('.product-content-info-attrs-row')
 for node in attrs.select('.cr-spec-toolbar,.cr-spec-code-toggle,.cr-spec-vehicle'):node.decompose()
 vehicle=soup.new_tag('div',attrs={'class':'cr-spec-vehicle'})
 for index,row in enumerate(rows[:3]):
  value=row.select_one('.product-content-info-attrs-row__value')
  label=soup.new_tag('span')
  for child in list(BeautifulSoup(value.decode_contents(),'html.parser').contents):label.append(child)
  if index==2:label.append(' г.')
  label['aria-label']=row.select_one('.product-content-info-attrs-row__group').get_text(' ',strip=True)+': '+value.get_text(' ',strip=True)
  vehicle.append(label)
 body=soup.new_tag('div',id='cr-product-specs-body',attrs={'class':'cr-spec-body'})
 for key,row in zip(['brand','model','year','eurocode','oem','equipment'],rows):
  row['data-spec-key']=key;row['id']='cr-spec-row-'+key
  if key in ['brand','model','year']:row['hidden']=''
  else:row.attrs.pop('hidden',None)
  body.append(row.extract())
 old_body=attrs.select_one('.cr-spec-body')
 if old_body:old_body.decompose()
 attrs.select_one('.product-content-info-attrs-header').insert_after(vehicle)
 attrs.append(body)
 product.select_one('.product-content-info-prices').insert_after(attrs.extract())
 old_codes=product.select_one('#cr-product-inline-codes')
 if old_codes:old_codes.decompose()
 old_benefits=product.select_one('#cr-product-benefits') or product.select_one('.product-similar-side')
 if old_benefits:old_benefits.decompose()
 benefits=BeautifulSoup((ROOT/'tools/product_benefits.html.txt').read_text(),'html.parser').select_one('#cr-product-benefits')
 product.select_one('.product-content').insert_after(benefits)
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
 print('Updated product: fixed right attributes, 3 benefits, 9 original replacement steps')

"""Build the Kia product snapshot with the accepted Audi product layout.

The saved native content and product data are independent of Audi's catalogue.
Run directly or after apply_catalog_experience.py.
"""
import json,runpy
from pathlib import Path
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
SNAPSHOT=json.loads((ROOT/'tools/kia_product_data.json').read_text())
REFERENCE=ROOT/'product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'

def build():
 soup=BeautifulSoup(REFERENCE.read_text(),'html.parser')
 native=BeautifulSoup((ROOT/'tools/kia_product_native_page.html.txt').read_text().replace('{{ROOT}}','../../'),'html.parser')
 main=native.select_one('#main');main['class']=['main','cr-native-product']
 # Reuse the accepted purchase controls and separate order/VIN dialogs.
 price=soup.select_one('.cr-native-price').extract();selected=SNAPSHOT['products'][0]
 price['data-product-id']=selected['id']
 for control in price.select('.cr-buy [data-order]'):control['data-order']=selected['id']
 for dialog in price.select('dialog[open]'):dialog.attrs.pop('open',None)
 price.select_one('#cr-order-summary').clear()
 for selector in ['#cr-form-status','#cr-help-status','#cr-toast']:
  node=price.select_one(selector)
  if node:node.clear()
 rub=lambda value:f'{value:,}'.replace(',',' ')+' ₽'
 estimate=price.select_one('#cr-product-estimate')
 estimate.clear()
 estimate.append(BeautifulSoup(f'<dl><div><dt>Стоимость стекла</dt><dd><span class="cr-price-pair"><s class="cr-price-old" aria-label="Цена до скидки">{rub(selected["oldPrice"])}</s><span class="cr-price-current" aria-label="Цена со скидкой">{rub(selected["price"])}</span></span></dd></div><div><dt>Установка</dt><dd>{rub(selected["service"])}</dd></div><div class="cr-total"><dt>Итого</dt><dd>{rub(selected["price"]+selected["service"])}</dd></div></dl>','html.parser'))
 container=main.select_one('.product-content-info-prices');container.clear()
 for name,value in [('priceCurrency','RUB'),('price',str(selected['price']))]:
  container.append(soup.new_tag('meta',attrs={'itemprop':name,'content':value}))
 container.append(soup.new_tag('link',attrs={'itemprop':'availability','href':'https://schema.org/InStock'}))
 container.append(price)
 main.select_one('.product-content__img')['class'].append('cr-product-photo')
 data=soup.new_tag('script',type='application/json',id='cr-product-data')
 data.string=json.dumps({'products':SNAPSHOT['products'],'productPage':SNAPSHOT['path']},ensure_ascii=False).replace('<','\\u003c')
 main.append(data)
 soup.select_one('#main').replace_with(main)
 soup.body['data-offline-catalog-route']=SNAPSHOT['path'].removesuffix('index.html')
 soup.title.string=SNAPSHOT['metadata']['title']
 soup.find('meta',attrs={'name':'description'})['content']=SNAPSHOT['metadata']['description']
 for name,value in [('og:title',SNAPSHOT['metadata']['title']),('og:description',SNAPSHOT['metadata']['description']),('og:url',SNAPSHOT['source'])]:
  for meta in soup.select(f'meta[property="{name}"]'):meta['content']=value
 for canonical in soup.select('link[rel=canonical]'):canonical['href']=SNAPSHOT['source']
 layout=runpy.run_path(str(ROOT/'tools/apply_product_layouts.py'))
 layout['enhance_product'](soup,'../../');layout['attach_resources'](soup,'../../')
 target=ROOT/SNAPSHOT['path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_text(str(soup))
 print('Updated Kia CEED product:',selected['id'],selected['price'],'RUB; installation',selected['service'],'RUB')

if __name__=='__main__':build()

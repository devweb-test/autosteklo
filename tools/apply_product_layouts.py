"""Fixed right-hand product attributes, compact benefits and original service steps."""
from pathlib import Path
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
PRODUCT='product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'
VERSION='product-equal-cards-20261224'

def enhance_product(soup,rel):
 product=soup.select_one('.cr-native-product .product')
 back=product.select_one('.product-back')
 back['class']=['product-back','cr-product-back-link'];back.clear()
 arrow=soup.new_tag('svg',attrs={'viewBox':'0 0 16 16','aria-hidden':'true','focusable':'false','fill':'none','stroke':'currentColor','stroke-width':'1.6','stroke-linecap':'round','stroke-linejoin':'round'})
 arrow.append(soup.new_tag('path',attrs={'d':'M13 8H3m0 0 5-5M3 8l5 5'}))
 text=soup.new_tag('span');text.string='Назад в каталог'
 back.append(arrow);back.append(text)
 attrs=product.select_one('.product-content-info-attrs')
 attrs['id']='cr-product-specs';attrs['data-spec-view']='right'
 soup.select_one('.cr-native-product')['data-spec-layout']='right'
 rows=attrs.select('.product-content-info-attrs-row')
 for node in attrs.select('.cr-spec-toolbar,.cr-spec-code-toggle,.cr-spec-vehicle'):node.decompose()
 for key,row in zip(['brand','model','year','eurocode','oem','equipment'],rows):
  row['data-spec-key']=key;row['id']='cr-spec-row-'+key
  row.attrs.pop('hidden',None)
  row.extract()
 old_body=attrs.select_one('.cr-spec-body')
 if old_body:old_body.decompose()
 for row in rows:attrs.append(row)
 product.select_one('.product-content-info-prices').insert_after(attrs.extract())
 for old_note in product.select('.cr-buy>p.cr-small,#cr-product-note'):old_note.decompose()
 note=BeautifulSoup((ROOT/'tools/product_note.html.txt').read_text(),'html.parser').select_one('#cr-product-note')
 product.select_one('.product-content').append(note)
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
 # Replace the lower introductory text with the homepage callback block.
 questions=BeautifulSoup((ROOT/'tools/product_questions.html.txt').read_text().replace('{{ROOT}}',rel),'html.parser').select_one('#cr-product-questions')
 old_questions=soup.select_one('#cr-product-questions')
 seo=soup.select_one('.cr-native-product .seo')
 if seo:seo.find_parent('div',class_='base-wrapper').replace_with(questions)
 elif old_questions:old_questions.replace_with(questions)
 else:soup.select_one('.cr-native-product').append(questions)
 # Use the original short service form. Associate its separate consent with the form.
 modal=soup.select_one('#serviceRegistrationModalMini')
 form=modal.select_one('form');form['id']='product-service-registration-form'
 form['action']='#';form['data-offline-form']='true'
 consent=modal.select_one('.agree-checkbox');old_id=consent.get('id')
 consent['id']='personal-data-service-mini';consent['name']='consent';consent['form']=form['id']
 label=modal.find('label',attrs={'for':old_id});label['for']=consent['id']

def attach_resources(soup,rel):
 for node in soup.select('[data-product-layouts-resource]'):node.decompose()
 native=soup.new_tag('link',rel='stylesheet',href=rel+'assets/product-replacement-native.css?v='+VERSION,attrs={'data-product-layouts-resource':'true','data-cro-resource':'true'})
 css=soup.new_tag('link',rel='stylesheet',href=rel+'assets/product-layouts.css?v='+VERSION,attrs={'data-product-layouts-resource':'true','data-cro-resource':'true'})
 soup.head.append(native);soup.head.append(css)
 for script in soup.select('script[src]'):
  if script['src'].split('?')[0].endswith(('/assets/catalog-experience.js','/assets/product-native.js')):
   version='picker-labels-20261223' if script['src'].split('?')[0].endswith('/catalog-experience.js') else VERSION
   script['src']=script['src'].split('?')[0]+'?v='+version

if __name__=='__main__':
 count=0
 for target in sorted((ROOT/'product').glob('*/index.html')):
  soup=BeautifulSoup(target.read_text(),'html.parser')
  if not soup.select_one('.cr-native-product'):continue
  enhance_product(soup,'../../');attach_resources(soup,'../../');target.write_text(str(soup));count+=1
 print('Updated',count,'products: fixed right attributes, 3 benefits, 9 original replacement steps')

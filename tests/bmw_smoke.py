"""BMW snapshots: native content, local navigation, prices, picker and mobile UI."""
import argparse,asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
BRAND='catalog/bmw/index.html';MODEL='catalog/bmw/3-series/index.html'

async def run(executable=None):
 rows=[];errors=[]
 async with async_playwright() as pw:
  b=await pw.chromium.launch(**({'executable_path':executable} if executable else {}),args=['--no-sandbox'])
  c=await b.new_context(viewport={'width':1440,'height':1000});await c.route('https://**/*',lambda r:r.abort());await c.route('http://**/*',lambda r:r.abort());p=await c.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
  async def open(route):await p.goto((ROOT/route).as_uri(),wait_until='load')
  await open('catalog/index.html');await p.locator('#cr-directory-search').fill('бмв');assert await p.locator('.cr-tile:visible').count()==1
  await p.locator('.cr-tile:visible').click();await p.wait_for_url('**/catalog/bmw/index.html*')
  assert await p.locator('#cr-directory > a').count()==19
  await p.locator('#cr-directory-search').fill('3 серия');assert await p.locator('#cr-directory > a:visible').count()==1
  await p.locator('#cr-directory > a:visible').click();await p.wait_for_url('**/catalog/bmw/3-series/index.html*')
  assert await p.locator('#cr-generation-layout-content a[data-directory-name]').count()==27
  assert await p.locator('#cr-generation-layout-content a[data-directory-name]').first.get_attribute('href')=='https://autosteklo.pro/catalog/bmw/3-series/lobovye-stekla/4d-sed-1983-1991-e30/'
  await p.locator('.breadcrumbs a').filter(has_text='BMW').click();await p.wait_for_url('**/catalog/bmw/index.html*')
  await p.locator('#cr-directory-search').fill('');assert await p.locator('#cr-directory > a:visible').count()==19
  # A previous glass-only choice must not change native BMW installation orders.
  for route,pid,glass,old,service,total in [(BRAND,'90504',6650,7315,3500,10150),(MODEL,'76499',2150,2365,3000,5150)]:
   await open(route);await p.evaluate("sessionStorage.setItem('cro:mode',JSON.stringify('glass'))");await p.reload(wait_until='load')
   await p.locator(f'[data-brand-order="{pid}"]').click();summary=p.locator('#cr-order-summary')
   assert await p.locator('#cr-order-title').inner_text()=='Заказать стекло с установкой'
   assert 'BMW' in await summary.inner_text() and 'AUDI' not in await summary.inner_text()
   for selector,value in [('.cr-price-current',glass),('.cr-price-old',old),('.cr-total dd',total)]:
    text=await summary.locator(selector).inner_text();assert int(''.join(x for x in text if x.isdigit()))==value
   assert str(service//1000) in await summary.inner_text();await p.keyboard.press('Escape')
  await open(BRAND);await p.locator('[data-brand-order="103227"]').click();assert await p.locator('#cr-order-summary .cr-total dd').inner_text()=='Уточнить цену';await p.keyboard.press('Escape')
  # The shared picker now supports BMW models and its actual generation years.
  await p.evaluate('sessionStorage.clear()');await open(BRAND)
  for field,value in [('glass','windshield'),('brand','BMW'),('model','3 SERIES'),('year','1999'),('body','unknown')]:
   await p.locator(f'[data-native-field="{field}"]').click();await p.locator(f'[data-native-field="{field}"] [data-native-value="{value}"]').click()
  assert await p.locator('#cr-native-body-field > p').inner_text()=='Кузов не известен'
  assert 'catalog/bmw/3-series/index.html' in await p.locator('#cr-native-button').get_attribute('href')
  await p.locator('#cr-native-body-field').click();assert await p.locator('#cr-native-options-body [data-native-value="4d-sed-1998-2006-e46"]').count()==1
  assert await p.locator('#cr-native-options-body [data-native-value="4d-sed-1983-1991-e30"]').count()==0
  await p.keyboard.press('Escape');await p.locator('#cr-native-button').click();await p.wait_for_url('**/catalog/bmw/3-series/index.html*')
  assert await p.locator('#cr-native-model').input_value()=='3 SERIES'
  for width in [1440,768,390,320]:
   await p.set_viewport_size({'width':width,'height':1000 if width>767 else 844})
   for route,tiles in [(BRAND,19),(MODEL,27)]:
    await open(route);await p.evaluate('document.fonts.ready')
    assert await p.locator('#main .product-card').count()==10
    assert await p.locator('#catalog-original-blocks .seo img').count()==3
    assert await p.locator('#catalog-original-blocks .questions').count()==1
    assert await p.locator('#catalog-original-blocks .--departments-shop').count()==3
    assert await p.locator('.cr-native-benefits .product-similar-side-item').count()==3
    assert await p.locator('.cr-process > div > .base__title').evaluate("e=>e.tagName==='DIV'")
    assert await p.locator('.cr-faq > .base__title').evaluate("e=>e.tagName==='DIV'")
    assert await p.locator('#cr-native-picker > .filter-block-typical1__title').evaluate("e=>e.tagName==='P'")
    assert await p.locator('.cr-help .base__title').evaluate("e=>e.tagName==='DIV'")
    assert not await p.locator('#main').evaluate("e=>e.innerText.includes('Audi Q8')")
    assert await p.evaluate('document.documentElement.scrollWidth===innerWidth'),(route,width)
    assert not await p.locator('#main img').evaluate_all('(xs)=>xs.some(x=>x.complete&&!x.naturalWidth)')
    await p.locator('.cr-help [data-help]').click();assert await p.locator('#cr-help-dialog').is_visible()
    assert await p.locator('#cr-help-form [name=vin]').get_attribute('placeholder')=='VIN (17 символов)'
    assert 'до 4 фото' in (await p.locator('#cr-photo-limit').inner_text()).lower();await p.keyboard.press('Escape')
    rows.append({'page':route,'width':width,'products':10,'tiles':tiles,'overflow':False})
  await b.close()
 assert not errors,errors
 print(json.dumps({'passed':True,'models':19,'generations':27,'nativeProducts':20,'layouts':rows,'javascriptErrors':errors},ensure_ascii=False,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--browser');args=parser.parse_args()
 asyncio.run(run(args.browser))

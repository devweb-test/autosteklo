"""Check independent Kia prices, source content and the shared callback block."""
import argparse,asyncio,json
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
SNAPSHOT=json.loads((ROOT/'tools/kia_product_data.json').read_text())
AUDI='product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'
digits=lambda text:''.join(c for c in text if c.isdigit())

async def run(executable,screenshots=None):
 errors=[];posts=[];layouts=[];questions=[]
 original=BeautifulSoup((ROOT/'tools/kia_product_native_page.html.txt').read_text(),'html.parser')
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path=executable,args=['--no-sandbox'])
  context=await browser.new_context(viewport={'width':1440,'height':1080})
  context.on('request',lambda r:posts.append(r.url) if r.method=='POST' else None)
  await context.route('http://**/*',lambda r:r.abort());await context.route('https://**/*',lambda r:r.abort())
  page=await context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto((ROOT/SNAPSHOT['path']).as_uri());await page.evaluate('document.fonts.ready')
  assert await page.title()==SNAPSHOT['metadata']['title']
  assert await page.locator('meta[name=description]').get_attribute('content')==SNAPSHOT['metadata']['description']
  assert await page.locator('link[rel=canonical]').get_attribute('href')==SNAPSHOT['source']
  assert await page.locator('meta[name=robots]').get_attribute('content')=='noindex, nofollow'
  assert 'Audi' not in await page.locator('#main').inner_text()
  actual=await page.locator('#cr-product-specs .product-content-info-attrs-row').evaluate_all('(rs)=>rs.map(r=>({name:r.querySelector(".product-content-info-attrs-row__group").textContent.trim(),value:r.querySelector(".product-content-info-attrs-row__value").textContent.trim()}))')
  assert actual==SNAPSHOT['attributes']
  for selector in ['h1','.reviews-product','.additional-services']:
   source=original.select_one(selector)
   if source:assert ' '.join((await page.locator(selector).text_content()).split())==' '.join(source.get_text(' ',strip=True).split()),selector
  assert await page.locator('.product-similar .product-card').count()==3
  assert await page.locator('#cr-product-benefits .cr-benefit-icon').count()==3
  assert await page.locator('#cr-product-replacement .typical2-steps-item').count()==9
  assert await page.evaluate('document.querySelector(".departments").closest(".base-wrapper").nextElementSibling.id==="cr-product-replacement-wrapper"')
  assert await page.locator('.cr-product-back-link').get_attribute('href')=='https://autosteklo.pro/catalog/kia/ceed/'
  for width in [1920,1440,1280,1171,768,390,320]:
   await page.set_viewport_size({'width':width,'height':1080})
   for mode,total in [('install','14050'),('glass','11050')]:
    await page.locator('[data-mode='+mode+']').first.click()
    assert digits(await page.locator('#cr-product-estimate .cr-total dd').inner_text())==total
    assert digits(await page.locator('#cr-product-estimate .cr-price-current').inner_text())=='11050'
    assert digits(await page.locator('#cr-product-estimate .cr-price-old').inner_text())=='12155'
    assert await page.locator('.cr-product-bar [data-order]').get_attribute('data-order')=='80261'
    g=await page.evaluate('''()=>{const image=document.querySelector('.product-content__img').getBoundingClientRect(),price=document.querySelector('.product-content-info-prices').getBoundingClientRect(),specs=document.querySelector('#cr-product-specs').getBoundingClientRect();return {imageHeight:image.height,imageTop:image.y,imageWidth:image.width,imageBottom:image.bottom,priceWidth:price.width,specsWidth:specs.width,priceBottom:price.bottom,specsBottom:specs.bottom,priceRight:price.right,specsLeft:specs.left,priceTop:price.top,specsTop:specs.top,noteTop:document.querySelector('#cr-product-note').getBoundingClientRect().y,overflow:document.documentElement.scrollWidth>innerWidth}}''')
    assert not g['overflow'],(width,mode,g)
    if width>=768:assert g['priceRight']<g['specsLeft'] and abs(g['priceBottom']-g['specsBottom'])<1,(width,g)
    else:assert g['priceBottom']<g['specsTop'],(width,g)
    if width>=1171:assert abs(g['imageBottom']-g['priceBottom'])<1,(width,g)
    if width>=1171:assert abs(g['imageTop']-g['priceTop'])<1 and abs(g['imageWidth']-g['priceWidth'])<1 and abs(g['specsWidth']-g['priceWidth'])<1,(width,g)
    assert g['noteTop']>=max(g['imageBottom'],g['priceBottom'],g['specsBottom']),(width,g)
    layouts.append({'width':width,'mode':mode,**g})
    if width in [1440,390]:
     await page.locator('.cr-buy [data-order]').click()
     summary=await page.locator('#cr-order-summary').inner_text()
     assert SNAPSHOT['products'][0]['title'] in summary and 'AUDI' not in summary
     assert digits(await page.locator('#cr-order-summary .cr-total dd').inner_text())==total
     assert await page.locator('#cr-order-title').inner_text()==('Заказать стекло с установкой' if mode=='install' else 'Заказать стекло без установки')
     await page.keyboard.press('Escape')
   if screenshots and width in [1440,390]:
    await page.locator('[data-mode=install]').first.click();await page.mouse.move(0,0);await page.wait_for_timeout(250);await page.evaluate('scrollTo(0,0)')
    await page.screenshot(path=str(screenshots/f'kia-product-{width}.png'))
  for product in SNAPSHOT['products'][1:]:
   await page.locator('.product-similar [data-id="'+product['id']+'"]').click()
   summary=await page.locator('#cr-order-summary').inner_text()
   assert ' '.join(product['title'].split()) in ' '.join(summary.split()),(product['id'],summary)
   actual_total=await page.locator('#cr-order-summary .cr-total dd').inner_text()
   assert (digits(actual_total)==str(product['price']+product['service'])) if product['price'] is not None else actual_total=='Уточнить цену'
   await page.keyboard.press('Escape')
  # VIN assistance stays separate from the short order form.
  await page.locator('.cr-buy [data-help]').click()
  assert await page.locator('#cr-help-dialog input[name=vin]').get_attribute('placeholder')=='VIN (17 символов)'
  assert await page.locator('#cr-help-dialog input[name=photos]').get_attribute('multiple') is not None
  await page.keyboard.press('Escape')
  # The same homepage block replaces the old lower text on both product pages.
  for route in [SNAPSHOT['path'],AUDI]:
   await page.goto((ROOT/route).as_uri());await page.evaluate('document.fonts.ready')
   block=page.locator('#cr-product-questions');form=block.locator('form')
   assert await page.locator('#main .seo,#seoBlock').count()==0
   assert await block.locator('.questions__title').inner_text()=='Остались вопросы?'
   assert await block.evaluate('(e)=>e.previousElementSibling.id')=='cr-product-replacement-wrapper'
   assert await block.locator('input[name=consent]').get_attribute('form')=='product-questions-form'
   assert await form.locator('input:not([type=hidden])').count()==2
   assert await block.locator('button').is_disabled()
   for width in [1920,1440,1280,768,390,320]:
    await page.set_viewport_size({'width':width,'height':1080})
    assert not await page.evaluate('document.documentElement.scrollWidth>innerWidth'),(route,width)
    assert await block.evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgb(201, 35, 35)'
    await block.locator('img').evaluate('(e)=>e.decode()')
    assert await block.locator('button').evaluate('(e)=>getComputedStyle(e).fontSize')=='16px'
    questions.append({'page':route,'width':width,'passed':True})
    if screenshots and width in [1440,390]:
     await block.screenshot(path=str(screenshots/f'{"kia" if route==SNAPSHOT["path"] else "audi"}-questions-{width}.png'))
   await form.locator('[name=name]').fill('Тест');await form.locator('[name=phone]').fill('+7 (999) 000-00-00')
   assert not await form.evaluate('(e)=>e.checkValidity()')
   await block.locator('[name=consent]').check();assert await form.evaluate('(e)=>e.checkValidity()')
   assert await block.locator('button').is_enabled()
   await block.locator('button').click()
   assert 'Данные не отправлены' in await form.locator('.offline-form-notice').inner_text()
  # Every image used on the saved Kia page resolves locally.
  await page.goto((ROOT/SNAPSHOT['path']).as_uri())
  await page.locator('#main img').evaluate_all('(xs)=>xs.forEach(x=>x.loading="eager")')
  await page.locator('#main img').evaluate_all('(xs)=>Promise.all(xs.map(x=>x.decode()))')
  nojs=await browser.new_context(java_script_enabled=False,viewport={'width':1440,'height':1080})
  fallback=await nojs.new_page();await fallback.goto((ROOT/SNAPSHOT['path']).as_uri())
  assert digits(await fallback.locator('#cr-product-estimate .cr-total dd').inner_text())=='14050'
  assert await fallback.locator('#cr-product-specs .product-content-info-attrs-row').count()==5
  assert not errors,errors
  assert not posts,posts
  await browser.close()
 print(json.dumps({'passed':True,'source':SNAPSHOT['source'],'sourceAttributesPreserved':5,'sourceSimilarProductsPreserved':3,'kiaPricesIndependentOfAudi':True,'discountsAndPurchaseModesPassed':True,'similarProductOrdersPassed':True,'worksWithoutJavaScript':True,'questionsReplacesTextOnBothProducts':True,'questionsConsentValidated':True,'allKiaImagesLoadLocally':True,'layouts':layouts,'questions':questions,'javascriptErrors':errors,'posts':posts},ensure_ascii=False,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--browser',required=True);parser.add_argument('--screenshots',type=Path);args=parser.parse_args()
 if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True)
 asyncio.run(run(args.browser,args.screenshots))

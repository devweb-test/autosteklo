"""Fixed product layout preserves source data, local orders and service sections."""
import argparse,asyncio,json
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
PRODUCT='product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'

async def geometry(page):
 return await page.evaluate("""()=>{
  const s=document.querySelector('#cr-product-specs').getBoundingClientRect();
  const p=document.querySelector('.product-content-info-prices').getBoundingClientRect();
  const i=document.querySelector('.product-content__img').getBoundingClientRect();
  const n=document.querySelector('#cr-product-note').getBoundingClientRect();
  return {left:s.x,right:s.right,top:s.y,bottom:s.bottom,height:s.height,width:s.width,priceLeft:p.x,priceRight:p.right,priceTop:p.y,priceBottom:p.bottom,priceWidth:p.width,imageTop:i.y,imageBottom:i.bottom,imageWidth:i.width,noteTop:n.y,overflow:document.documentElement.scrollWidth>innerWidth};
 }""")

def check_geometry(width,g):
 assert not g['overflow'],(width,g)
 if width>=768:
  assert g['priceRight']<g['left'],(width,g)
  assert abs(g['top']-g['priceTop'])<1,(width,g)
  assert abs(g['bottom']-g['priceBottom'])<1,(width,g)
  assert abs(g['width']-g['priceWidth'])<1,(width,g)
 else:assert g['priceBottom']<g['top'],(width,g)
 if width>=1171:
  assert abs(g['imageTop']-g['priceTop'])<1 and abs(g['imageBottom']-g['priceBottom'])<1,(width,g)
  assert abs(g['imageWidth']-g['priceWidth'])<1,(width,g)
 assert g['noteTop']>=max(g['imageBottom'],g['priceBottom'],g['bottom']),(width,g)

async def run(executable=None):
 source=BeautifulSoup((ROOT/'tools/product_native_page.html.txt').read_text(),'html.parser')
 original=source.select_one('.product-content-info-attrs')
 expected=[{'name':r.select_one('.product-content-info-attrs-row__group').get_text(' ',strip=True),'value':r.select_one('.product-content-info-attrs-row__value').get_text(' ',strip=True)} for r in original.select('.product-content-info-attrs-row')]
 errors=[];rows=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(**({'executable_path':executable} if executable else {}),args=['--no-sandbox'])
  context=await browser.new_context(viewport={'width':1440,'height':1000})
  await context.route('http://**/*',lambda r:r.abort());await context.route('https://**/*',lambda r:r.abort())
  page=await context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto((ROOT/PRODUCT).as_uri());await page.evaluate('document.fonts.ready')
  specs=page.locator('#cr-product-specs')
  actual=await specs.locator('.product-content-info-attrs-row').evaluate_all('(rs)=>rs.map(r=>({name:r.querySelector(".product-content-info-attrs-row__group").textContent.trim(),value:r.querySelector(".product-content-info-attrs-row__value").textContent.trim()}))')
  assert actual==expected
  assert await page.locator('.cr-spec-toolbar,[data-spec-view-button],.cr-spec-code-toggle,#cr-product-inline-codes').count()==0
  assert await specs.evaluate('(e)=>e.previousElementSibling.classList.contains("product-content-info-prices")')
  assert await specs.locator('.cr-spec-vehicle,.cr-spec-body').count()==0
  assert await specs.locator('.product-content-info-attrs-row:visible').count()==6
  assert await specs.locator('[data-spec-key=brand] a').get_attribute('href')=='../../catalog/audi/index.html'
  assert await specs.locator('[data-spec-key=model] a').get_attribute('href')=='../../catalog/audi/q8/index.html'
  assert await specs.locator('.product-content-info-attrs-row__group').first.evaluate('(e)=>getComputedStyle(e).borderRightWidth')=='1px'
  assert await page.locator('#cr-product-benefits .product-similar-side-item').count()==3
  assert await page.locator('#cr-product-benefits .cr-benefit-icon').count()==3
  assert await page.evaluate('document.querySelector(".product-content").nextElementSibling.id==="cr-product-benefits"')
  assert await page.locator('#cr-product-replacement .typical2-steps-item').count()==9
  assert await page.locator('#cr-product-replacement .typical2-steps-items').evaluate('(e)=>getComputedStyle(e).display')=='flex'
  assert await page.locator('#cr-product-replacement .typical2-steps-item').first.evaluate('(e)=>parseFloat(getComputedStyle(e).borderTopWidth)')==2
  assert await page.evaluate('document.querySelector(".departments").closest(".base-wrapper").nextElementSibling.id==="cr-product-replacement-wrapper"')
  assert await page.locator('.product-similar .product-similar-side').count()==0
  assert await page.locator('.cr-buy>p.cr-small').count()==0
  for width in [1920,1440,1280,768,390,320]:
   await page.set_viewport_size({'width':width,'height':1000});await page.evaluate('document.fonts.ready')
   g=await geometry(page);check_geometry(width,g)
   assert await specs.locator('[data-spec-key=eurocode]').is_visible()
   assert await specs.locator('[data-spec-key=oem]').is_visible()
   assert await specs.locator('[data-spec-key=equipment]').is_visible()
   assert await page.locator('#cr-product-replacement>.base__title').evaluate('(e)=>getComputedStyle(e).textAlign')=='center'
   if width in [1440,390]:
    for mode,title,total in [('install','Заказать стекло с установкой','50650'),('glass','Заказать стекло без установки','44650')]:
     await page.locator(f'[data-mode={mode}]').first.click()
     check_geometry(width,await geometry(page))
     await page.locator('.cr-native-price .cr-buy [data-order]').click()
     assert await page.locator('#cr-order-dialog').is_visible()
     assert await page.locator('#cr-order-title').inner_text()==title
     assert ''.join(c for c in await page.locator('#cr-order-summary .cr-total dd').inner_text() if c.isdigit())==total
     assert ''.join(c for c in await page.locator('#cr-order-summary .cr-price-current').inner_text() if c.isdigit())=='44650'
     assert ''.join(c for c in await page.locator('#cr-order-summary .cr-price-old').inner_text() if c.isdigit())=='49115'
     await page.keyboard.press('Escape')
   rows.append({'width':width,'layout':'fixed-right',**g})
  # Legacy links and old saved choices always open the permanent layout.
  await page.evaluate('sessionStorage.setItem("cro:product:specs",JSON.stringify({view:"grid",expanded:false}))')
  for view in ['rows','grid','summary','inline','left','right']:
   await page.goto((ROOT/PRODUCT).as_uri()+'?specs='+view)
   check_geometry(320,await geometry(page))
   assert await page.locator('.cr-spec-toolbar,[data-spec-view-button],#cr-product-inline-codes').count()==0
  await page.locator('[data-mode=glass]').first.click()
  await page.locator('#cr-product-replacement .typical2-steps__btn').click()
  service=page.locator('#serviceRegistrationModalMini')
  assert await service.is_visible()
  assert await service.locator('.modal-typical__header').inner_text()=='Запись на сервис'
  assert await service.locator('.modal-typical__description').inner_text()=='Оставьте заявку, мы перезвоним и согласуем время визита'
  assert await service.locator('form input:not([type=hidden])').count()==2
  assert await service.locator('input[name=name]').get_attribute('placeholder')=='Как к вам обращаться?'
  assert await service.locator('input[name=phone]').get_attribute('placeholder')=='+7 (___) ___-__-__'
  assert await service.locator('.agree-checkbox').get_attribute('form')=='product-service-registration-form'
  assert await service.locator('label').get_attribute('for')=='personal-data-service-mini'
  assert await page.locator('#cr-order-dialog').is_hidden()
  await page.keyboard.press('Escape')
  assert await service.is_hidden()
  for image in await page.locator('#cr-product-replacement img').all():
   await image.scroll_into_view_if_needed();await image.evaluate('(e)=>e.decode()')
  assert not await page.locator('#cr-product-replacement img').evaluate_all('(xs)=>xs.some(x=>!x.naturalWidth)')
  # The right layout is present in HTML/CSS and does not depend on scripting.
  nojs=await browser.new_context(java_script_enabled=False,viewport={'width':1440,'height':1000})
  await nojs.route('http://**/*',lambda r:r.abort());await nojs.route('https://**/*',lambda r:r.abort())
  fallback=await nojs.new_page();await fallback.goto((ROOT/PRODUCT).as_uri()+'?specs=grid')
  for width in [1440,390]:
   await fallback.set_viewport_size({'width':width,'height':1000})
   check_geometry(width,await geometry(fallback))
   assert await fallback.locator('#cr-product-specs [data-spec-key=eurocode]').is_visible()
  await nojs.close()
  assert not errors,errors
  await browser.close()
 result={'passed':True,'sourceAttributesPreserved':len(expected),'nativeAttributeRowsRestored':True,'sourceReplacementSteps':9,'benefitsBeforeSimilarProducts':True,'replacementAfterCenters':True,'replacementHeadingCentered':True,'serviceButtonOpensNativeRegistration':True,'serviceConsentAssociatedWithForm':True,'characteristicsRightOfPrices':True,'equalHeightOnDesktopAndTablet':True,'layoutSelectorRemoved':True,'legacyChoicesIgnored':True,'worksWithoutJavaScript':True,'purchaseModesAndDiscountsPreserved':True,'layouts':rows,'javascriptErrors':errors}
 print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--browser');args=parser.parse_args()
 asyncio.run(run(args.browser))

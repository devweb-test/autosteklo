"""Product views retain source attributes, prices, links and local order behavior."""
import argparse,asyncio,json
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
PRODUCT='product/audi-q8-5d-suv-2018-steklo-vetrovoe-datchik-dozhdia-kamera-hud-vin-3/index.html'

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
  assert await specs.get_attribute('data-spec-view')=='grid'
  actual=await specs.locator('.product-content-info-attrs-row').evaluate_all('(rs)=>rs.map(r=>({name:r.querySelector(".product-content-info-attrs-row__group").textContent.trim(),value:r.querySelector(".product-content-info-attrs-row__value").textContent.trim()}))')
  assert actual==expected
  assert await page.locator('#cr-product-inline-codes').evaluate('(e)=>e.previousElementSibling.tagName')=='H1'
  assert await page.locator('#cr-product-inline-codes dd').all_text_contents()==[r['value'] for r in expected if r['name'] in ['Eurocode','Каталожный номер']]
  assert await page.locator('#cr-product-benefits .product-similar-side-item').count()==3
  assert await page.locator('#cr-product-replacement .typical2-steps-item').count()==9
  assert await page.locator('#cr-product-replacement .typical2-steps-items').evaluate('(e)=>getComputedStyle(e).display')=='flex'
  assert await page.locator('#cr-product-replacement .typical2-steps-item').first.evaluate('(e)=>parseFloat(getComputedStyle(e).borderTopWidth)')==2
  assert await page.evaluate('document.querySelector(".product-content").nextElementSibling.id==="cr-product-benefits"')
  assert await page.evaluate('document.querySelector(".departments").closest(".base-wrapper").nextElementSibling.id==="cr-product-replacement-wrapper"')
  assert await page.locator('.product-similar .product-similar-side').count()==0
  for width in [1920,1440,1280,768,390,320]:
   await page.set_viewport_size({'width':width,'height':1000});await page.evaluate('document.fonts.ready')
   await page.locator('[data-spec-view-button=grid]').click()
   assert await page.locator('#cr-product-replacement>.base__title').evaluate('(e)=>getComputedStyle(e).textAlign')=='center'
   baseline=await specs.evaluate('''(current,markup)=>{
     const holder=document.createElement('div');holder.innerHTML=markup;const old=holder.firstElementChild;
     old.style.cssText='position:absolute;visibility:hidden;left:0;top:0;width:'+current.getBoundingClientRect().width+'px';
     current.parentElement.append(old);const height=old.getBoundingClientRect().height;old.remove();return height;
   }''',str(original))
   for view in ['rows','grid','summary','inline','left']:
    await page.locator(f'[data-spec-view-button={view}]').click()
    assert await specs.get_attribute('data-spec-view')==view
    assert await page.locator('[data-spec-view-button][aria-pressed=true]').count()==1
    assert await page.locator('#cr-product-inline-codes').is_visible()==(view=='inline')
    if view=='inline':
     assert await specs.locator('[data-spec-key=eurocode]').is_hidden()
     assert await specs.locator('[data-spec-key=oem]').is_hidden()
     assert 'Eurocode' not in await page.locator('.product>h1').inner_text()
    else:
     assert 'Eurocode' in await page.locator('.product>h1').inner_text()
    height=await specs.evaluate('(e)=>e.getBoundingClientRect().height')
    if view!='left':assert height<baseline,(width,view,height,baseline)
    if view=='left':
     geometry=await page.evaluate('''()=>{
       const specs=document.querySelector('#cr-product-specs');
       const prices=document.querySelector('.product-content-info-prices');
       const s=specs.getBoundingClientRect(),p=prices.getBoundingClientRect();
       return {left:s.x,right:s.right,top:s.y,bottom:s.bottom,priceLeft:p.x,priceTop:p.y,beforePrices:specs.nextElementSibling===prices};
     }''')
     assert geometry['beforePrices'],geometry
     if width>=768:
      assert geometry['right']<geometry['priceLeft'],(width,geometry)
      assert abs(geometry['top']-geometry['priceTop'])<1,(width,geometry)
     else:assert geometry['bottom']<geometry['priceTop'],(width,geometry)
     assert await specs.locator('[data-spec-key=eurocode]').is_visible()
     assert await specs.locator('[data-spec-key=oem]').is_visible()
    assert await page.evaluate('document.documentElement.scrollWidth===innerWidth'),(width,view)
    assert not await specs.locator('button:visible').evaluate_all('(xs)=>xs.some(x=>{const r=x.getBoundingClientRect();return r.left<0||r.right>innerWidth+1})')
    rows.append({'width':width,'view':view,'height':round(height,1),'originalHeight':round(baseline,1),'overflow':False})
  # Keyboard expansion reveals the original two glass codes in the short view.
  await page.locator('[data-spec-view-button=summary]').click()
  assert await specs.locator('[data-spec-key=eurocode]').is_hidden()
  await specs.locator('.cr-spec-code-toggle').focus();await page.keyboard.press('Enter')
  assert await specs.locator('[data-spec-key=eurocode]').is_visible()
  assert await specs.locator('[data-spec-key=oem]').is_visible()
  await page.reload();assert await specs.get_attribute('data-spec-view')=='summary'
  assert await specs.locator('.cr-spec-code-toggle').get_attribute('aria-expanded')=='true'
  await page.goto((ROOT/PRODUCT).as_uri()+'?specs=grid');assert await specs.get_attribute('data-spec-view')=='grid'
  assert await specs.locator('.cr-spec-vehicle a').first.get_attribute('href')=='../../catalog/audi/index.html'
  # The left-hand variant keeps both purchase modes, discounted prices and local forms.
  await page.goto((ROOT/PRODUCT).as_uri()+'?specs=left')
  assert await specs.get_attribute('data-spec-view')=='left'
  await page.reload();assert await specs.get_attribute('data-spec-view')=='left'
  for mode,title,total in [('install','Заказать стекло с установкой','50650'),('glass','Заказать стекло без установки','44650')]:
   await page.locator(f'[data-mode={mode}]').first.click()
   await page.locator('.cr-native-price .cr-buy [data-order]').click()
   assert await page.locator('#cr-order-dialog').is_visible()
   assert await page.locator('#cr-order-title').inner_text()==title
   assert ''.join(c for c in await page.locator('#cr-order-summary .cr-total dd').inner_text() if c.isdigit())==total
   await page.keyboard.press('Escape')
  await page.locator('[data-spec-view-button=grid]').click()
  assert await specs.evaluate('(e)=>e.previousElementSibling.classList.contains("product-content-info-prices")')
  # The added service button selects this product and its installation price.
  await page.locator('[data-mode=glass]').first.click()
  await page.locator('[data-product-service-order]').click()
  assert await page.locator('#cr-order-dialog').is_visible()
  assert await page.locator('#cr-order-title').inner_text()=='Заказать стекло с установкой'
  assert '50' in await page.locator('#cr-order-summary .cr-total dd').inner_text()
  assert ''.join(c for c in await page.locator('#cr-order-summary .cr-price-current').inner_text() if c.isdigit())=='44650'
  assert ''.join(c for c in await page.locator('#cr-order-summary .cr-price-old').inner_text() if c.isdigit())=='49115'
  await page.keyboard.press('Escape')
  # Load every step image while all network access is blocked.
  for image in await page.locator('#cr-product-replacement img').all():
   await image.scroll_into_view_if_needed();await image.evaluate('(e)=>e.decode()')
  assert not await page.locator('#cr-product-replacement img').evaluate_all('(xs)=>xs.some(x=>!x.naturalWidth)')
  assert not errors,errors
  await browser.close()
 result={'passed':True,'sourceAttributesPreserved':len(expected),'sourceReplacementSteps':9,'benefitsBeforeReplacement':True,'replacementAfterCenters':True,'replacementHeadingCentered':True,'serviceButtonOpensCorrectOrder':True,'inlineCodesUnderTitle':True,'characteristicsLeftOfPrices':True,'leftViewPurchaseModes':True,'savedView':True,'layouts':rows,'javascriptErrors':errors}
 print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--browser');args=parser.parse_args()
 asyncio.run(run(args.browser))

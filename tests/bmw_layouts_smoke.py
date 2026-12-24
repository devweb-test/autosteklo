"""Fixed compact BMW grid: source links, search, keyboard and responsive layout."""
import argparse,asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
MODEL='catalog/bmw/3-series/index.html'

async def run(executable=None):
 expected=json.loads((ROOT/'tools/bmw_catalogue_data.json').read_text())['pages']['bmw-3-series']['directory']
 expected_links={r['url'] for r in expected};expected_names={r['name'] for r in expected}
 rows=[];errors=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(**({'executable_path':executable} if executable else {}),args=['--no-sandbox'])
  context=await browser.new_context(viewport={'width':1440,'height':1000})
  await context.route('https://**/*',lambda r:r.abort());await context.route('http://**/*',lambda r:r.abort())
  page=await context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
  await page.goto((ROOT/MODEL).as_uri())
  layout=page.locator('#cr-generation-layout');search=page.locator('#cr-directory-search')
  assert await layout.get_attribute('data-view')=='grid'
  assert await page.locator('.cr-generation-toolbar,[data-generation-view],[data-generation-tab],.cr-generation-family-toggle').count()==0
  assert await layout.locator('.cr-generation-option:visible').count()==27
  assert set(await layout.locator('a').evaluate_all('(xs)=>xs.map(x=>x.href)'))==expected_links
  assert set(await layout.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("aria-label"))'))==expected_names
  products_before=await page.locator('#cr-generations .product-card').evaluate_all('(xs)=>xs.map(x=>x.outerHTML)')
  await layout.locator('a').first.focus();await page.keyboard.press('Tab')
  assert await layout.locator('a').nth(1).evaluate('(e)=>e===document.activeElement')
  await search.fill('2019');assert await layout.locator('.cr-generation-option:visible').count()==1
  assert 'G20' in await layout.locator('.cr-generation-option:visible').get_attribute('aria-label')
  await search.fill('кабриолет');assert await layout.locator('.cr-generation-option:visible').count()==4
  await search.fill('неттакогокузова');assert await page.locator('#cr-directory-empty').is_visible()
  assert await layout.locator('.cr-generation-option:visible').count()==0
  await search.fill('');assert not await page.locator('#cr-directory-empty').is_visible()
  # Old variant URLs and saved preferences cannot bring the selector back.
  await page.evaluate('sessionStorage.setItem("cro:generations:bmw-3-series",JSON.stringify({view:"tabs",tab:"e30"}))')
  for view in ['groups','grid','tabs']:
   await page.goto((ROOT/MODEL).as_uri()+'?view='+view)
   assert await layout.get_attribute('data-view')=='grid'
   assert await layout.locator('.cr-generation-option:visible').count()==27
   assert await page.locator('[data-generation-view],[data-generation-tab]').count()==0
  for width,columns in [(1440,4),(768,3),(390,2),(320,2)]:
   await page.set_viewport_size({'width':width,'height':1000 if width>767 else 844});await page.evaluate('document.fonts.ready')
   assert await page.evaluate('document.documentElement.scrollWidth===innerWidth'),width
   assert not await layout.locator('a:visible').evaluate_all('(xs)=>xs.some(x=>{const r=x.getBoundingClientRect();return r.left<0||r.right>innerWidth+1})'),width
   actual=await layout.locator('.cr-generation-families').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length')
   assert actual==columns,(width,actual)
   rows.append({'view':'grid','width':width,'columns':columns,'overflow':False})
  assert await page.locator('#cr-generations .product-card').evaluate_all('(xs)=>xs.map(x=>x.outerHTML)')==products_before
  assert not errors,errors
  fallback=await browser.new_context(java_script_enabled=False,viewport={'width':1440,'height':1000})
  await fallback.route('https://**/*',lambda r:r.abort());await fallback.route('http://**/*',lambda r:r.abort())
  plain=await fallback.new_page();await plain.goto((ROOT/MODEL).as_uri()+'?view=groups')
  assert await plain.locator('#cr-generation-layout a:visible').count()==27
  assert await plain.locator('#cr-generation-layout-content').evaluate('(e)=>getComputedStyle(e).display')=='grid'
  assert await plain.locator('#cr-generations .product-card').count()==10
  await browser.close()
 print(json.dumps({'passed':True,'sourceLinks':27,'fixedView':'grid','viewSelectorRemoved':True,'legacyChoicesIgnored':True,'layouts':rows,'searchAcrossAllBodies':True,'originalProductCardsUnchanged':True,'noJavaScriptCompactGrid':True,'javascriptErrors':errors},ensure_ascii=False,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--browser');args=parser.parse_args()
 asyncio.run(run(args.browser))

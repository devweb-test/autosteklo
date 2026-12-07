"""BMW generation views: source fidelity, search, persistence, keyboard and layout."""
import argparse,asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
MODEL='catalog/bmw/3-series/index.html'

async def run(executable=None):
 expected=json.loads((ROOT/'tools/bmw_catalogue_data.json').read_text())['pages']['bmw-3-series']['directory']
 expected_links={r['url'] for r in expected}
 expected_names={r['name'] for r in expected}
 rows=[];errors=[]
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(**({'executable_path':executable} if executable else {}),args=['--no-sandbox'])
  context=await browser.new_context(viewport={'width':1440,'height':1000})
  await context.route('https://**/*',lambda r:r.abort());await context.route('http://**/*',lambda r:r.abort())
  page=await context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
  await page.goto((ROOT/MODEL).as_uri())
  layout=page.locator('#cr-generation-layout');search=page.locator('#cr-directory-search')
  assert await layout.get_attribute('data-view')=='groups'
  assert await layout.locator('.cr-generation-family').count()==7
  assert await layout.locator('.cr-generation-option:visible').count()==5
  # Exactly the 27 source links remain, with full original accessible labels.
  assert set(await layout.locator('a').evaluate_all('(xs)=>xs.map(x=>x.href)'))==expected_links
  assert set(await layout.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("aria-label"))'))==expected_names
  products_before=await page.locator('#cr-generations .product-card').evaluate_all('(xs)=>xs.map(x=>x.outerHTML)')
  await page.locator('[data-generation-view="grid"]').click()
  assert await layout.locator('.cr-generation-option:visible').count()==27
  await page.locator('[data-generation-view="groups"]').click()
  toggle=layout.locator('[data-family="e30"] .cr-generation-family-toggle')
  await toggle.focus();await page.keyboard.press('Enter')
  assert await toggle.get_attribute('aria-expanded')=='true'
  assert await layout.locator('.cr-generation-option:visible').count()==8
  assert await layout.locator('.cr-generation-family-toggle[aria-expanded=true]').count()==1
  for view in ['groups','grid','tabs']:
   await page.locator(f'[data-generation-view="{view}"]').click()
   await search.fill('2019');assert await layout.locator('.cr-generation-option:visible').count()==1
   assert 'G20' in await layout.locator('.cr-generation-option:visible').get_attribute('aria-label')
   await search.fill('кабриолет');assert await layout.locator('.cr-generation-option:visible').count()==4
   await search.fill('неттакогокузова');assert await page.locator('#cr-directory-empty').is_visible()
   assert await layout.locator('.cr-generation-option:visible').count()==0
   await search.fill('');assert not await page.locator('#cr-directory-empty').is_visible()
  await layout.locator('[data-generation-tab="e90"]').click()
  assert await layout.locator('.cr-generation-option:visible').count()==4
  assert 'E90' in await layout.locator('.cr-generation-option:visible').first.inner_text()
  await page.reload();assert await layout.get_attribute('data-view')=='tabs'
  assert await layout.locator('[data-generation-tab="e90"]').get_attribute('aria-pressed')=='true'
  await page.goto((ROOT/MODEL).as_uri());assert await layout.get_attribute('data-view')=='tabs'
  await page.goto((ROOT/MODEL).as_uri()+'?view=grid');assert await layout.get_attribute('data-view')=='grid'
  for width in [1440,768,390,320]:
   await page.set_viewport_size({'width':width,'height':1000 if width>767 else 844})
   for view in ['groups','grid','tabs']:
    await page.locator(f'[data-generation-view="{view}"]').click()
    await page.evaluate('document.fonts.ready')
    assert await page.evaluate('document.documentElement.scrollWidth===innerWidth'),(view,width)
    assert not await layout.locator('a:visible,button:visible').evaluate_all('(xs)=>xs.some(x=>{const r=x.getBoundingClientRect();return r.left<0||r.right>innerWidth+1})'),(view,width)
    assert await page.locator('[data-generation-view][aria-pressed=true]').count()==1
    rows.append({'view':view,'width':width,'overflow':False})
  assert await page.locator('#cr-generations .product-card').evaluate_all('(xs)=>xs.map(x=>x.outerHTML)')==products_before
  assert not errors,errors
  # An absent script leaves the original working catalogue in place.
  fallback=await browser.new_context(java_script_enabled=False)
  await fallback.route('https://**/*',lambda r:r.abort());await fallback.route('http://**/*',lambda r:r.abort())
  plain=await fallback.new_page();await plain.goto((ROOT/MODEL).as_uri())
  assert await plain.locator('#cr-generations > a').count()==27
  assert await plain.locator('#cr-generations .product-card').count()==10
  await browser.close()
 print(json.dumps({'passed':True,'sourceLinks':27,'groups':7,'layouts':rows,'searchAcrossAllGroups':True,'savedView':True,'originalProductCardsUnchanged':True,'noJavaScriptFallback':True,'javascriptErrors':errors},ensure_ascii=False,indent=2))

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--browser');args=parser.parse_args()
 asyncio.run(run(args.browser))

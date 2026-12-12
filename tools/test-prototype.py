from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
checks=0
def check(value):
    global checks
    assert value
    checks+=1
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for width,height in [(1440,900),(390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height}); errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.set_content((root/'prototype/index.html').read_text().replace('<link rel="stylesheet" href="style.css">','').replace('<script defer src="topics.js"></script>','').replace('<script defer src="site.js"></script>',''))
        page.add_style_tag(path=str(root/'prototype/style.css'))
        page.add_script_tag(path=str(root/'prototype/topics.js'))
        page.add_script_tag(path=str(root/'prototype/site.js'))
        def go(route):
            page.evaluate('(r)=>location.hash=r',route)
            page.wait_for_function('(r)=>location.hash==="#"+r',arg=route)
            page.wait_for_timeout(80)
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        check(page.locator('h1').inner_text().startswith('Quanto'))
        if width==1440: page.screenshot(path=str(root/'evidence/home-desktop.png'),full_page=True)
        else: page.screenshot(path=str(root/'evidence/home-mobile.png'),full_page=True)
        go('books'); go('topics'); check(page.locator('[data-topic]').count()==43)
        page.locator('[data-area="1"]').click(); check(page.locator('[data-topic]').count()>0); check(page.locator('[data-topic]').count()<43)
        page.locator('[data-topic]').first.click(); page.wait_for_selector('[data-option]'); check(page.locator('#advance').is_disabled())
        if width==390: page.screenshot(path=str(root/'evidence/quiz-mobile.png'),full_page=True)
        page.locator('[data-option="0"]').click(); page.locator('#advance').click(); check('Risposta corretta' in page.locator('[role=status]').inner_text()); check(page.locator('[data-option="0"]').is_disabled())
        go('topics'); page.locator('[data-topic]').first.click(); page.wait_for_selector('[role=status]'); check('Risposta corretta' in page.locator('[role=status]').inner_text()); page.locator('#advance').click()
        for i in [1,1,0,1,1,1,0,1,0]:
            page.locator(f'[data-option="{i}"]').click(); page.locator('#advance').click(); page.locator('#advance').click()
        page.wait_for_selector('.number'); check(page.locator('.number').inner_text()=='10/10')
        go('ranking'); check(page.locator('tbody tr').count()==3); go('login'); page.locator('#nick').fill('Lettore'); page.locator('#nickform button').click(); page.wait_for_function('location.hash==="#profile"'); page.wait_for_function('document.querySelector("h1").textContent==="Lettore"'); check(page.locator('h1').inner_text()=='Lettore'); check(not errors)
        page.close()
    browser.close()
print(f'{checks} browser checks passed (desktop/mobile)')

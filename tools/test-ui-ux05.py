"""Static template contracts. Optional Chromium fixture checks (--browser).
The fixture uses the production CSS but does not execute Twig or PHP.
"""
import argparse, json, re, pathlib, os
root=pathlib.Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--browser',action='store_true');parser.add_argument('--screenshots',type=pathlib.Path);args=parser.parse_args()
checks=0
def check(condition,label):
    global checks
    assert condition,label
    checks+=1;print('PASS',label)
def contracts(source):
    result=[]
    for tag in re.finditer(r'<(form|input|button|textarea|select)\b([^>]*?)>',source,re.S|re.I):
        attrs=dict(re.findall(r'([\w-]+)="([^"]*)"',tag[2]))
        keys={'form':['method','action'],'input':['name','type','value','required','pattern','minlength','maxlength'],'button':['name','value','type'],'textarea':['name'],'select':['name']}[tag[1]]
        entry={k:attrs[k] for k in keys if k in attrs};
        if tag[1]=='input' and re.search(r'\brequired\b',tag[2]):entry['required']=True
        result.append([tag[1],entry])
    return result
if __name__=='__main__':
    expected=json.loads((root/'tools/fixtures/ux05-form-contracts.json').read_text(encoding='utf-8'))
    for p in sorted((root/'templates').rglob('*.twig')):
        name=str(p.relative_to(root)).replace('\\','/');s=p.read_text(encoding='utf-8')
        check(contracts(s)==expected[name],name+' preserves form contract')
        check('|raw' not in s,name+' no raw HTML filter')
    for f in ['identity/nickname.html.twig','identity/settings.html.twig','editorial/question.html.twig']:
        check('form-stack' in (root/'templates'/f).read_text(),f+' uses stacked form')
    check('skip-link' in (root/'templates/base.html.twig').read_text(),'keyboard skip link')
    check('role="region"' in (root/'templates/ranking/_rows.html.twig').read_text(),'keyboard scroll region')
    if args.browser:
        from playwright.sync_api import sync_playwright
        import shutil
        with sync_playwright() as pw:
            exe=os.getenv('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
            browser=pw.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
            page=browser.new_page();html=(root/'tools/fixtures/ux05-components.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="../../public/assets/style.css">','<style>'+ (root/'public/assets/style.css').read_text(encoding='utf-8')+'</style>')
            for w in [320,375,480,768,1024,1440]:
                page.set_viewport_size({'width':w,'height':900});page.set_content(html)
                check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),f'{w}px: no page horizontal overflow')
                check(page.locator('#nickname').bounding_box()['y']+page.locator('#nickname').bounding_box()['height']+12 <= page.locator('#account form button').first.bounding_box()['y'],f'{w}px: input/button spacing')
                check(page.locator('.choice-label input').first.bounding_box()['width']<30,f'{w}px: compact checkbox')
                check(page.locator('.answer-choice').count()==15,f'{w}px: 15 alternatives')
                check(page.evaluate("Array.from(document.querySelectorAll('.answer-choice')).every(e=>e.scrollWidth<=e.clientWidth+1)"),f'{w}px: alternatives wrap')
                check(page.evaluate("Array.from(document.querySelectorAll('button,.button')).every(e=>e.getBoundingClientRect().height>=44)"),f'{w}px: action height at least 44px')
                check(page.evaluate("Array.from(document.querySelectorAll('.board-table,.table-scroll')).every(e=>e.getBoundingClientRect().right<=innerWidth+1)"),f'{w}px: table overflow contained')
                check(page.locator('.board-table').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),f'{w}px: all leaderboard columns visible')
                page.locator('.answer-choice').nth(14).click();check(page.locator('.answer-choice input').nth(14).is_checked(),f'{w}px: last answer selectable')
                page.locator('#nickname').focus();check(page.locator('#nickname').evaluate("e=>getComputedStyle(e).outlineStyle !== 'none'"),f'{w}px: focus visible')
                if args.screenshots and w in [375,1440]:
                    args.screenshots.mkdir(parents=True,exist_ok=True)
                    page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(args.screenshots/f'fixture-account-{w}.png'))
                    page.locator('#ranking').scroll_into_view_if_needed();page.screenshot(path=str(args.screenshots/f'fixture-ranking-{w}.png'))
            browser.close()
    print(f'{checks}/{checks} checks passed')

"""Static template/route contract and optional Chromium CSS-only fixture."""
from pathlib import Path
import argparse,base64,os,shutil
root=Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--browser',action='store_true');args=p.parse_args();n=0

def check(ok,label):
 global n
 assert ok,label
 n+=1;print('PASS',label)
for name in ('question','correction'):
 s=(root/f'templates/quiz/{name}.html.twig').read_text();check('path(\'quiz_media\'' in s and 'alt="{{ m.alt }}"' in s and '|raw' not in s,name+' uses authenticated route and escaped alt');check('m.content' not in s,name+' does not embed bytes')
q=(root/'templates/quiz/question.html.twig').read_text();check('media.explanation' not in q,'question template excludes explanation images')
cor=(root/'templates/quiz/correction.html.twig').read_text();check('media.explanation' in cor,'correction renders explanation images')
if args.browser:
 from playwright.sync_api import sync_playwright
 data='data:image/png;base64,'+base64.b64encode((root/'tools/fixtures/media-r09c4g1.png').read_bytes()).decode()
 img=f'<img class="quiz-media" src="{data}" width="640" height="180" alt="Synthetic diagram">'
 css=(root/'public/assets/style.css').read_text();html='<!doctype html><html lang="it"><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+css+'</style></head><body><main><section class="quiz"><h1>Quiz illustrato</h1>'+img+'<form><fieldset class="options"><legend>Scegli</legend>'+''.join(f'<label class="option answer-choice"><input type="radio" name="option" value="{i}"><span>Alternativa {i}'+img+'</span></label>' for i in range(4))+'</fieldset><button>Conferma risposta</button></form></section></main></body></html>'
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox']);page=browser.new_page()
  for w in (320,375,768,1440):
   page.set_viewport_size({'width':w,'height':900});page.set_content(html,wait_until='load')
   check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),f'{w}px no overflow')
   check(page.locator('.quiz-media').evaluate_all('xs=>xs.every(x=>x.naturalWidth===640 && x.getBoundingClientRect().width <= x.parentElement.getBoundingClientRect().width+1 && Math.abs(x.getBoundingClientRect().width/x.getBoundingClientRect().height-640/180)<0.02)'),f'{w}px all images loaded, proportional and contained')
   page.locator('.answer-choice').last.click();check(page.locator('input[name=option]').last.is_checked(),f'{w}px image option selectable')
  browser.close()
print(f'{n}/{n} checks passed')

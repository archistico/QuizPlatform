"""Static and optional Chromium tests of the production editor JS/CSS.
The fixture expands only the first editorial Twig form with synthetic values; it does not boot Twig/Symfony.
"""
import argparse
import html
import os
from pathlib import Path
import re
import shutil

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--browser', action='store_true')
args = parser.parse_args()
source = (root/'templates/editorial/question.html.twig').read_text(encoding='utf-8')
js = (root/'public/assets/editorial-options.js').read_text(encoding='utf-8')
css = (root/'public/assets/style.css').read_text(encoding='utf-8')
count = 0

def check(ok, label):
    global count
    assert ok, label
    count += 1
    print('PASS', label, flush=True)

check('data-min="{{ min_options }}"' in source and 'data-max="{{ max_options }}"' in source, 'server supplies both limits')
check('name="options[]"' in source and 'name="correct"' in source, 'ordered form contract retained')
check('type="button" class="outline">Aggiungi alternativa' in source, 'add does not submit')
check('<noscript>' in source and 'data-option-add hidden' in source, 'no-JS fallback')
check('src="{{ app.request.basePath }}/assets/editorial-options.js" defer' in source, 'external deferred script only on editor')
check('innerHTML' not in js and 'eval(' not in js, 'DOM API only')

if args.browser:
    from playwright.sync_api import sync_playwright
    form = re.search(r'<form\b.*?</form>', source, re.S).group()
    def fixture(n, correct):
        def expand(match):
            row = match.group(1)
            result = []
            for i in range(1, n+1):
                t = row.replace('{{ loop.index }}', str(i)).replace('{% if o.is_correct %}checked{% endif %}', 'checked' if i == correct else '').replace('{{ inline_source(o.label, o.label_markup) }}', html.escape(f'Alternativa sintetica {i}'))
                result.append(t)
            return ''.join(result)
        content = re.sub(r'{% for o in q.options %}(.*?){% endfor %}', expand, form, flags=re.S)
        for k,v in {'min_options':'2','max_options':'50','q.options|length':str(n),'inline_source(q.prompt, q.prompt_markup)':'Quesito sintetico',"inline_source(q.explanation ?? '', q.explanation_markup)":'','q.id':'1',"csrf_token('edit-question-' ~ id)":'fixture'}.items():
            content = content.replace('{{ '+k+' }}', v)
        content = content.replace('{% if q.has_media %}disabled{% endif %}', '')
        assert '{{' not in content and '{%' not in content
        return '<!doctype html><html lang="it"><head><style>'+css+'</style></head><body><main><h1>Editor</h1>'+content+'</main></body></html>'
    with sync_playwright() as pw:
        exe = os.getenv('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
        browser = pw.chromium.launch(executable_path=exe or None,headless=True)
        page = browser.new_page(viewport={'width':320,'height':900})
        page.set_content(fixture(15,15))
        check(page.locator('[data-option-add]').is_hidden(), 'without JS fixed options remain editable')
        page.add_script_tag(content=js)
        row = page.locator('[data-option-row]')
        payload = lambda: page.evaluate("() => {const f=new FormData(document.querySelector('[data-option-editor]'));return {options:f.getAll('options[]'),correct:f.get('correct')};}")
        check(row.count()==15 and payload()['correct']=='15', 'existing 15 and correct choice retained')
        for w in [320,375,768,1440]:
            page.set_viewport_size({'width':w,'height':900})
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), f'{w}px no horizontal overflow')
            check(page.evaluate("Array.from(document.querySelectorAll('button')).every(e=>e.getBoundingClientRect().height>=44)"), f'{w}px buttons at least 44px')
        page.get_by_role('button',name='Sposta alternativa 15 su',exact=True).click()
        p=payload();check(p['correct']=='14' and p['options'][13]=='Alternativa sintetica 15', 'selected option moved up with solution')
        page.get_by_role('button',name='Sposta alternativa 14 giù',exact=True).click()
        check(payload()['correct']=='15' and payload()['options'][14]=='Alternativa sintetica 15','selected option moved down with solution')
        page.get_by_role('button',name='Rimuovi alternativa 1',exact=True).click()
        check(payload()['correct']=='14' and payload()['options'][13]=='Alternativa sintetica 15','delete preceding option renumbers selection')
        page.get_by_role('button',name='Rimuovi alternativa 14',exact=True).click()
        check(payload()['correct'] is None and not page.locator('form').evaluate('f=>f.checkValidity()'),'delete correct option forces reselection')
        page.get_by_role('button',name='Aggiungi alternativa',exact=True).click()
        check(row.count()==14 and row.last.locator('textarea').evaluate('e=>e===document.activeElement'),'added row focused')
        row.last.locator('textarea').fill('Nuova alternativa <b>testo</b>')
        row.last.locator('input').check()
        p=payload();check(p['correct']=='14' and p['options'][-1]=='Nuova alternativa <b>testo</b>','new correct option serialized literally')
        page.evaluate("() => {const b=document.querySelector('[data-option-add] button'); for(let i=0;i<60;i++)b.click()}")
        check(row.count()==50 and page.get_by_role('button',name='Aggiungi alternativa').is_disabled(),'maximum enforced')
        page.evaluate("() => {for(let i=0;i<60;i++)document.querySelector('[data-option-action=remove]').click()}")
        check(row.count()==2 and row.first.locator('[data-option-action=remove]').is_disabled(),'minimum enforced')
        check(row.first.locator('[data-option-action=up]').is_disabled() and row.last.locator('[data-option-action=down]').is_disabled(),'move boundaries')
        page.set_content(fixture(0,0));page.add_script_tag(content=js)
        page.get_by_role('button',name='Aggiungi alternativa').click();page.get_by_role('button',name='Aggiungi alternativa').click()
        check(row.count()==2 and payload()['correct'] is None,'empty imported draft recoverable')
        browser.close()
print(f'{count}/{count} checks passed')

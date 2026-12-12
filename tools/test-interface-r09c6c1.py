"""Static frontend contracts: titles, contextual accessible names and retained native controls.
Browser and HTTP coverage are separate (UX05/UX06)."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
checks=0
def check(ok,label):
    global checks
    assert ok,label
    checks+=1;print('PASS',label)

def template(name):
    return (root/'templates'/f'{name}.html.twig').read_text(encoding='utf-8')

pages=[];partials=[]
for p in sorted((root/'templates').rglob('*.twig')):
    source=p.read_text(encoding='utf-8')
    if "{% extends 'base.html.twig' %}" in source:
        pages.append(p)
        blocks=re.findall(r'{% block title %}(.*?){% endblock %}',source,re.S)
        check(len(blocks)==1 and blocks[0].strip().endswith(' · Parole.') and blocks[0].strip()!=' · Parole.',f'{p.relative_to(root)} descriptive page title')
    elif p.name!='base.html.twig':partials.append(p.name)
check(len(pages)==23 and sorted(partials)==['_rows.html.twig','abandon.html.twig','active_card.html.twig'],'23 page templates and three partials')
q=template('quiz/question');title=re.search(r'{% block title %}(.*?){% endblock %}',q,re.S)[1]
check(title=='Domanda {{ q.position }} di {{ q.total }} · Parole.','question title reveals position only, no prompt or solution')
for name,labels in {'catalog/books':['Scegli un argomento: {{ book.title }}'],'catalog/book':['Competizione: {{ topic.title }}','Allenamento: {{ topic.title }}','Ripassa errori: {{ topic.title }}','Accedi per giocare: {{ topic.title }}'],'ranking/index':["Apri classifica: {{ board.title }}{% if board.kind == 'topic' %} · {{ board.book_title }}{% endif %}",'Gioca: {{ board.title }} · {{ board.book_title }}','Argomenti: {{ board.book_title }}'],'identity/profile':['Progressi personali: {{ book.title }}','Percorso competitivo: {{ book.title }}']}.items():
    source=template(name)
    for label in labels:check(f'aria-label="{label}"' in source,f'{name} contextual label {label.split(":")[0]}')
check(template('editorial/book').count('<th scope="col">')==4,'editorial audit headers explicitly scoped')
check('type="radio" name="option"' in q and '<legend>Scegli una risposta</legend>' in q,'native radio and fieldset retained')
css=(root/'public/assets/style.css').read_text(encoding='utf-8')
check(not re.search(r'^\.progress(?:\s|\{)',css,re.M) and 'aria-pressed=true' not in css,'obsolete progress and pressed button rules absent')
check('progress { display: block;' in css and '.answer-choice:has(input:checked)' in css,'native progress and checked radio styles retained')
check(css.index('.quiz-media {')<css.index('@media (max-width: 720px)') and css.count('.quiz-media {')==2,'image styles in quiz section, no appended overrides')
base=template('base');check('href="#main"' in base and 'id="main" tabindex="-1"' in base,'skip link target remains focusable')
print(f'{checks}/{checks} checks passed')

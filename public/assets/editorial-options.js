/* Editorial option order is the order of options[] in the submitted form.
 * Preserve the selected ROW across DOM mutations; never guess a replacement answer. */
(() => {
    'use strict';
    const form = document.querySelector('[data-option-editor]');
    if (!form) return;
    const list = form.querySelector('[data-option-list]');
    const status = form.querySelector('[data-option-status]');
    const addBox = form.querySelector('[data-option-add]');
    const add = addBox.querySelector('button');
    const min = Number(form.dataset.min);
    const max = Number(form.dataset.max);
    const rows = () => [...list.querySelectorAll('[data-option-row]')];
    const radio = row => row.querySelector('input[type="radio"]');
    const field = row => row.querySelector('textarea');
    const selected = () => rows().find(row => radio(row).checked) || null;

    function button(action, label, className = 'outline') {
        const el = document.createElement('button');
        el.type = 'button';
        el.dataset.optionAction = action;
        el.className = className;
        el.textContent = label;
        return el;
    }
    function controls(row) {
        const actions = document.createElement('div');
        actions.className = 'editorial-option-actions';
        actions.append(button('up', 'Su'), button('down', 'Giù'), button('remove', 'Rimuovi', 'destructive'));
        row.append(actions);
    }
    function update(keep, message = '') {
        const items = rows();
        items.forEach((row, i) => {
            const n = i + 1;
            const input = radio(row);
            input.value = String(n);
            input.checked = row === keep;
            row.querySelector('[data-correct-label]').textContent = `Alternativa ${n} corretta`;
            field(row).setAttribute('aria-label', `Alternativa ${n}`);
            const up = row.querySelector('[data-option-action="up"]');
            const down = row.querySelector('[data-option-action="down"]');
            const remove = row.querySelector('[data-option-action="remove"]');
            up.disabled = i === 0;
            down.disabled = i === items.length - 1;
            remove.disabled = items.length <= min;
            up.setAttribute('aria-label', `Sposta alternativa ${n} su`);
            down.setAttribute('aria-label', `Sposta alternativa ${n} giù`);
            remove.setAttribute('aria-label', `Rimuovi alternativa ${n}`);
        });
        add.disabled = items.length >= max;
        status.textContent = `${items.length} alternative (da ${min} a ${max}). ${message || (keep ? '' : 'Seleziona la soluzione corretta.')}`.trim();
    }
    function makeRow() {
        const row = document.createElement('div');
        row.className = 'editorial-option';
        row.setAttribute('data-option-row', '');
        const label = document.createElement('label');
        label.className = 'choice-label';
        const input = document.createElement('input');
        input.type = 'radio'; input.name = 'correct'; input.required = true;
        const span = document.createElement('span');
        span.setAttribute('data-correct-label', '');
        label.append(input, span);
        const textarea = document.createElement('textarea');
        textarea.name = 'options[]'; textarea.rows = 2; textarea.required = true;
        row.append(label, textarea);
        controls(row);
        return row;
    }
    rows().forEach(controls);
    update(selected());
    addBox.hidden = false;
    add.addEventListener('click', () => {
        if (rows().length >= max) return;
        const keep = selected();
        const row = makeRow();
        list.append(row);
        update(keep, 'Alternativa aggiunta.');
        field(row).focus();
    });
    list.addEventListener('change', event => {
        if (event.target.matches('input[type="radio"][name="correct"]')) update(selected());
    });
    list.addEventListener('click', event => {
        const control = event.target.closest('button[data-option-action]');
        if (!control || control.disabled) return;
        const row = control.closest('[data-option-row]');
        const items = rows();
        const i = items.indexOf(row);
        let keep = selected();
        if (control.dataset.optionAction === 'remove' && items.length > min) {
            const wasCorrect = row === keep;
            if (wasCorrect) keep = null;
            const next = items[i + 1] || items[i - 1];
            row.remove();
            update(keep, wasCorrect ? 'Soluzione rimossa: seleziona di nuovo la risposta corretta.' : 'Alternativa rimossa.');
            field(next).focus();
        } else if (control.dataset.optionAction === 'up' && i > 0) {
            list.insertBefore(row, items[i - 1]);
            update(keep, `Alternativa spostata in posizione ${i}.`);
            (control.disabled ? field(row) : control).focus();
        } else if (control.dataset.optionAction === 'down' && i < items.length - 1) {
            list.insertBefore(items[i + 1], row);
            update(keep, `Alternativa spostata in posizione ${i + 2}.`);
            (control.disabled ? field(row) : control).focus();
        }
    });
    form.addEventListener('submit', event => {
        const count = rows().length;
        if (count < min || count > max || !selected()) {
            event.preventDefault();
            update(selected(), 'Verifica il numero di alternative e la soluzione corretta.');
            if (!add.disabled) add.focus();
            else if (rows().length) field(rows()[0]).focus();
        }
    });
})();

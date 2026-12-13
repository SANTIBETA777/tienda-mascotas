export function node(tag, className = '', ...children) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.append(...children.filter((child) => child !== null && child !== undefined));
    return element;
}

export function button(label, action, variant = '') {
    const control = node('button', `flet-button ${variant}`, label);
    control.type = 'button';
    control.addEventListener('click', action);
    return control;
}

export function tile(icon) {
    return document.querySelector(`template[data-panel-icon="${icon}"]`)?.content.cloneNode(true);
}

export function surface(title, icon, ...children) {
    return node('section', 'flet-surface flet-panel', node('h2', 'flet-heading', tile(icon), title), ...children);
}

export function table(columns, rows, empty = 'No hay registros para mostrar.') {
    if (!rows.length) return node('p', 'flet-empty', empty);
    const header = node('tr', '', ...columns.map((label) => {
        const th = node('th', '', label);
        th.scope = 'col';
        return th;
    }));
    return node('div', 'flet-table-frame', node('table', 'flet-table', node('thead', '', header),
        node('tbody', '', ...rows.map((cells) => node('tr', '', ...cells.map((cell) => node('td', '', cell)))))));
}

let fieldSequence = 0;
export function field({ key, label, type = 'text', options, value = '', required = false, min, step }) {
    const control = node(options ? 'select' : 'input');
    control.id = `panel-field-${++fieldSequence}`;
    control.name = key;
    control.required = required;
    if (options) {
        for (const [optionValue, text] of options) {
            const option = node('option', '', text);
            option.value = optionValue;
            control.append(option);
        }
    } else {
        control.type = type;
        if (min !== undefined) control.min = min;
        if (step !== undefined) control.step = step;
    }
    control.value = value ?? '';
    const caption = node('label', '', label);
    caption.htmlFor = control.id;
    return node('div', 'flet-field', caption, control);
}

export function values(form) {
    return Object.fromEntries([...new FormData(form)].filter(([, value]) => value !== ''));
}

export function options(items, empty) {
    return [['', empty], ...items.map(({ id, nombre }) => [id, nombre])];
}

export function filterForm(fields, onSubmit, clearLabel = 'Limpiar filtros') {
    const submit = node('button', 'flet-button', 'Aplicar filtros');
    const reset = node('button', 'flet-button flet-button--text', clearLabel);
    reset.type = 'reset';
    const form = node('form', 'flet-panel', node('div', 'flet-filter-grid', ...fields.map(field)),
        node('div', 'flet-actions', submit, reset));
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        onSubmit(values(form));
    });
    form.addEventListener('reset', (event) => {
        event.preventDefault();
        for (const control of form.elements) {
            if (control.name) control.value = '';
        }
        onSubmit({});
    });
    return form;
}

export function pagination(page, last, onChange) {
    const previous = button('Anterior', () => onChange(page - 1), 'flet-button--text');
    const next = button('Siguiente', () => onChange(page + 1), 'flet-button--text');
    previous.disabled = page <= 1;
    next.disabled = page >= last;
    const text = node('span', '', `Página ${page} de ${last}`);
    text.setAttribute('role', 'status');
    return node('div', 'flet-pagination', previous, text, next);
}

export function panelClient(root) {
    const base = new URL('./', root.dataset.panelApi);
    if (base.origin !== location.origin) throw new Error('El origen de la sesión web no coincide.');

    function url(path, filters = {}) {
        const address = new URL(path, base);
        for (const [key, value] of Object.entries(filters)) address.searchParams.set(key, value);
        return address;
    }

    async function request(path, { filters, method = 'GET', data } = {}) {
        const headers = { Accept: 'application/json' };
        const init = { method, headers, credentials: 'same-origin', redirect: 'error', cache: 'no-store' };
        if (method !== 'GET') {
            headers['X-CSRF-TOKEN'] = root.dataset.panelCsrf;
            headers['Content-Type'] = 'application/json';
            init.body = JSON.stringify(data ?? {});
        }
        const response = await fetch(url(path, filters), init);
        if (response.status === 401 || response.status === 419) {
            location.assign(root.dataset.panelLogin);
            throw new Error('Tu sesión ha vencido. Inicia sesión de nuevo.');
        }
        if (response.status === 204) return null;
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            const details = Object.values(result.errors ?? {}).flat().filter((value) => typeof value === 'string');
            throw new Error(details[0] || (response.status === 403 ? 'No tienes permiso para esta operación.' : 'No se pudo completar la operación.'));
        }
        return result;
    }

    async function all(path, filters = {}) {
        const rows = [];
        let page = 1;
        let last;
        do {
            const response = await request(path, { filters: { ...filters, page, per_page: 100 } });
            rows.push(...response.data);
            last = response.meta.last_page;
            page++;
        } while (page <= last);
        return rows;
    }

    return { url, request, all, manage: root.dataset.panelManage === '1' };
}

export function showError(error, retry) {
    const status = node('p', 'flet-alert flet-alert--error', error.message || 'No se pudo completar la consulta.');
    status.setAttribute('role', 'alert');
    return node('div', 'flet-panel', status, retry ? button('Reintentar consulta', retry, 'flet-button--outline') : null);
}

export function modal(title, content) {
    const dialog = node('dialog', 'flet-dialog', node('div', 'flet-panel', node('h2', '', title), content));
    dialog.setAttribute('aria-label', title);
    dialog.addEventListener('close', () => dialog.remove());
    document.body.append(dialog);
    dialog.showModal();
    return dialog;
}

function confirmation(title, description) {
    return new Promise((resolve) => {
        const content = node('div', 'flet-panel', node('p', '', description));
        const dialog = modal(title, content);
        let confirmed = false;
        content.append(node('div', 'flet-actions flet-actions--end',
            button('Cancelar', () => dialog.close(), 'flet-button--text'),
            button('Confirmar', () => { confirmed = true; dialog.close(); })));
        dialog.addEventListener('close', () => resolve(confirmed));
    });
}

export async function deleteRecord(description, action, saved) {
    if (!await confirmation('Confirmar eliminación', description)) return;
    try {
        await action();
        saved();
    } catch (error) {
        const dialog = modal('No se pudo eliminar', showError(error));
        dialog.firstElementChild.append(button('Cerrar', () => dialog.close(), 'flet-button--text'));
    }
}

export function editRecord(title, fields, action, saved) {
    const status = node('div');
    const submit = node('button', 'flet-button', 'Guardar');
    const form = node('form', 'flet-panel', node('div', 'flet-fields', ...fields.map(field)), status);
    const dialog = modal(title, form);
    form.append(node('div', 'flet-actions flet-actions--end', button('Cancelar', () => dialog.close(), 'flet-button--text'), submit));
    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        submit.disabled = true;
        status.replaceChildren();
        try {
            if (!await confirmation('Confirmar operación', `${title}. ¿Deseas guardar los cambios?`)) return;
            await action(values(form));
            dialog.close();
            saved();
        } catch (error) {
            status.replaceChildren(showError(error));
        } finally {
            submit.disabled = false;
        }
    });
}

export function openRecord(title, entries, actions) {
    const details = node('dl', 'flet-detail-grid');
    for (const [label, value] of entries) details.append(node('dt', '', label), node('dd', '', value ?? '—'));
    const controls = node('div', 'flet-actions flet-actions--end');
    const dialog = modal(title, node('div', 'flet-panel', details, controls));
    for (const [label, action] of actions) controls.append(button(label, () => { dialog.close(); action(); }, 'flet-button--outline'));
    controls.append(button('Cerrar', () => dialog.close(), 'flet-button--text'));
}

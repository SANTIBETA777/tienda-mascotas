function prepareTheme() {
    const toggle = document.querySelector('[data-theme-toggle]');
    if (!toggle) return;

    const preferred = window.matchMedia('(prefers-color-scheme: dark)');
    let saved;
    try {
        saved = localStorage.getItem('tienda-web-theme');
    } catch {
        saved = null;
    }

    const applyTheme = (theme) => {
        document.documentElement.dataset.theme = theme;
        const label = theme === 'dark' ? 'Activar tema claro' : 'Activar tema oscuro';
        toggle.setAttribute('aria-label', label);
        toggle.title = label;
    };

    applyTheme(saved === 'light' || saved === 'dark' ? saved : preferred.matches ? 'dark' : 'light');
    preferred.addEventListener('change', ({ matches }) => {
        if (!saved) applyTheme(matches ? 'dark' : 'light');
    });

    toggle.hidden = false;
    toggle.addEventListener('click', () => {
        saved = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
        applyTheme(saved);
        try {
            localStorage.setItem('tienda-web-theme', saved);
        } catch {
            // The current page still keeps the selected theme.
        }
    });
}

function prepareDrawer() {
    const drawer = document.querySelector('[data-drawer]');
    if (!drawer) return;

    document.addEventListener('click', ({ target }) => {
        if (drawer.open && !drawer.contains(target)) drawer.open = false;
    });
    document.addEventListener('keydown', ({ key }) => {
        if (key !== 'Escape' || !drawer.open) return;
        drawer.open = false;
        drawer.querySelector('summary').focus();
    });
}

const searchText = (value) => value.normalize('NFD').replace(/\p{M}/gu, '').trim().toLocaleLowerCase('es');

function prepareCatalog(catalog) {
    const form = catalog.querySelector('[data-catalog-filters]');
    const rows = Array.from(catalog.querySelectorAll('[data-product]'));
    const table = catalog.querySelector('[data-catalog-table]');
    const empty = catalog.querySelector('[data-catalog-empty]');
    const pagination = catalog.querySelector('[data-catalog-pagination]');
    const previous = pagination.querySelector('[data-page-previous]');
    const next = pagination.querySelector('[data-page-next]');
    const status = pagination.querySelector('[data-page-status]');
    const pageSize = 15;
    let page = 1;
    let matching = rows;

    function render() {
        const pageCount = Math.max(1, Math.ceil(matching.length / pageSize));
        const start = (page - 1) * pageSize;
        const visible = new Set(matching.slice(start, start + pageSize));
        for (const row of rows) row.hidden = !visible.has(row);

        if (table) table.hidden = matching.length === 0;
        empty.hidden = matching.length !== 0;
        pagination.hidden = matching.length === 0;
        previous.disabled = page === 1;
        next.disabled = page === pageCount;
        status.textContent = `Página ${page} de ${pageCount}`;
    }

    function filter() {
        const fields = new FormData(form);
        const category = fields.get('categoria');
        const brand = searchText(fields.get('marca'));
        const name = searchText(fields.get('nombre'));
        const availability = fields.get('disponibilidad');
        matching = rows.filter((row) => {
            const inStock = Number(row.dataset.stock) > 0;
            return (!category || row.dataset.category === category)
                && searchText(row.cells[0].textContent).includes(name)
                && searchText(row.cells[1].textContent).includes(brand)
                && (!availability || (availability === 'available') === inStock);
        });
        page = 1;
        render();
    }

    form.hidden = false;
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        filter();
    });
    form.addEventListener('reset', (event) => {
        event.preventDefault();
        for (const control of form.querySelectorAll('input, select')) control.value = '';
        filter();
    });
    previous.addEventListener('click', () => { page -= 1; render(); });
    next.addEventListener('click', () => { page += 1; render(); });
    filter();
    prepareProductDetails(catalog);
    prepareProductCreation(catalog);
}

function prepareProductDetails(catalog) {
    const dialog = catalog.querySelector('[data-product-dialog]');
    const title = dialog.querySelector('[data-detail-title]');
    const values = dialog.querySelector('[data-detail-values]');
    const inventory = dialog.querySelector('[data-detail-inventory]');
    if (!dialog.showModal) return;

    catalog.addEventListener('click', (event) => {
        const link = event.target.closest('[data-product-detail]');
        if (!link) return;
        const product = link.closest('[data-product]');
        const fields = [
            ['ID', product.dataset.productId], ['Marca', product.cells[1].textContent],
            ['Precio', product.cells[2].textContent], ['Existencias', product.cells[3].textContent],
            ['Categoría', product.cells[4].textContent],
        ];
        event.preventDefault();
        title.textContent = product.cells[0].textContent.trim();
        values.replaceChildren();
        for (const [label, value] of fields) {
            const term = document.createElement('dt');
            const detail = document.createElement('dd');
            term.textContent = label;
            detail.textContent = value.trim();
            values.append(term, detail);
        }
        const url = new URL(inventory.href);
        url.searchParams.set('producto', product.dataset.productId);
        inventory.href = url.href;
        dialog.showModal();
    });
}

function prepareProductCreation(catalog) {
    const form = catalog.querySelector('[data-create-form]');
    if (!form) return;

    const panel = catalog.querySelector('[data-create-panel]');
    const cancel = form.querySelector('[data-create-cancel]');
    const dialog = catalog.querySelector('[data-create-dialog]');
    cancel.hidden = false;
    cancel.addEventListener('click', () => {
        panel.open = false;
        panel.querySelector('summary').focus();
    });

    if (!dialog.showModal) return;
    let confirmed = false;
    form.addEventListener('submit', (event) => {
        if (confirmed) return;
        event.preventDefault();
        dialog.returnValue = '';
        dialog.querySelector('[data-create-message]').textContent = `¿Crear «${form.elements.nombre.value.trim()}»?`;
        dialog.showModal();
    });
    dialog.addEventListener('close', () => {
        if (dialog.returnValue !== 'confirm') return;
        confirmed = true;
        form.requestSubmit();
        confirmed = false;
    });
}

async function loadCatalogSummary(section) {
    const content = section.querySelector('[data-summary-content]');
    const url = new URL(section.dataset.catalogSummary, location.href);
    if (url.origin !== location.origin) return;

    content.hidden = false;
    content.textContent = 'Consultando…';
    try {
        const response = await fetch(url, { credentials: 'same-origin' });
        if (!response.ok || response.redirected) throw new Error('Catalog unavailable');
        const page = new DOMParser().parseFromString(await response.text(), 'text/html');
        const summary = page.querySelector('template[data-catalog-summary-content]');
        if (!summary) throw new Error('Catalog summary missing');
        content.replaceChildren(summary.content.cloneNode(true));
    } catch {
        content.textContent = 'No se pudieron consultar los indicadores del catálogo.';
        content.classList.add('flet-alert', 'flet-alert--error');
    }
}

function prepareCategoryChart(chart) {
    const colors = ['var(--flet-primary)', '#009688', 'var(--flet-amber)', '#9c27b0', '#d81b60', '#1e88e5'];
    const items = [...chart.querySelectorAll('[data-chart-count]')];
    const total = items.reduce((sum, item) => sum + Number(item.dataset.chartCount), 0);
    if (!total) return;

    const stops = [];
    let angle = 0;
    for (const [index, item] of items.entries()) {
        const color = colors[index % colors.length];
        const quantity = Number(item.dataset.chartCount);
        const key = item.querySelector('[data-chart-key]');
        key.hidden = false;
        key.style.backgroundColor = color;
        if (!quantity) continue;
        const end = angle + quantity / total * 100;
        stops.push(`${color} ${angle}% ${end}%`);
        angle = end;
    }
    const disk = chart.querySelector('[data-chart-disk]');
    disk.style.backgroundImage = `conic-gradient(${stops.join(', ')})`;
    disk.hidden = false;
}

prepareTheme();
prepareDrawer();
document.querySelectorAll('[data-catalog]').forEach(prepareCatalog);
if (!document.querySelector('[data-panel-api]')) {
    document.querySelectorAll('[data-catalog-summary]').forEach(loadCatalogSummary);
}
document.querySelectorAll('[data-category-chart]').forEach(prepareCategoryChart);

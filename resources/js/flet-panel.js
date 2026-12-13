import { button, deleteRecord, filterForm, node, openRecord, options, panelClient, showError, surface, table, tile, values } from './flet-panel-kit.js';
import { categories, editMovement, inventory, movementKinds, pageLoader, products } from './flet-panel-catalog.js';

const number = new Intl.NumberFormat('es-CO');
const dateTime = new Intl.DateTimeFormat('es-CO', { dateStyle: 'short', timeStyle: 'short' });
const movementName = (movement) => movement.tipo === 'entrada' ? 'Entrada' : 'Salida';
const movementDate = (movement) => movement.created_at ? dateTime.format(new Date(movement.created_at)) : '—';

async function downloadReport(url, format, status, control) {
    control.disabled = true;
    status.replaceChildren(node('p', 'flet-note', 'Preparando reporte…'));
    try {
        const response = await fetch(url, { credentials: 'same-origin', headers: { Accept: 'application/json' } });
        if (!response.ok || response.redirected) throw new Error('No se pudo exportar el reporte. Revisa los filtros y la sesión.');
        const bytes = await response.blob();
        if (!bytes.size) throw new Error('El exportador no devolvió un archivo.');
        const link = node('a');
        const address = URL.createObjectURL(bytes);
        link.href = address;
        link.download = `inventario-${new Date().toISOString().slice(0, 19).replaceAll(':', '-')}.${format}`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(address), 1500);
        status.replaceChildren(node('p', 'flet-alert', 'Reporte listo para descargar.'));
    } catch (error) { status.replaceChildren(showError(error)); }
    finally { control.disabled = false; }
}

async function history(client, target) {
    const products = await client.all('productos');
    const result = node('div', 'flet-panel');
    const exportStatus = node('div');
    exportStatus.setAttribute('aria-live', 'polite');

    function detail(movement, refresh) {
        const actions = [];
        if (client.manage) {
            if (products.some(({ id }) => id === movement.producto_id)) actions.push(['Editar', () => editMovement(client, products, movement, refresh)]);
            actions.push(['Eliminar', () => deleteRecord(`¿Eliminar el movimiento ${movement.id}?`,
                () => client.request(`movimientos-inventario/${movement.id}`, { method: 'DELETE' }), refresh)]);
        }
        openRecord(`Movimiento ${movement.id}`, [['Producto', movement.producto_nombre], ['Tipo', movementName(movement)],
            ['Cantidad', movement.cantidad], ['Motivo', movement.motivo], ['Usuario', movement.usuario?.name], ['Fecha', movementDate(movement)]], actions);
    }

    const load = pageLoader(result, client, 'movimientos-inventario', (rows, refresh) => table(['ID', 'Producto', 'Tipo', 'Cantidad', 'Fecha'],
        rows.map((movement) => [button(String(movement.id), () => detail(movement, refresh), 'flet-button--text flet-row-link'),
            movement.producto_nombre, movementName(movement), movement.cantidad, movementDate(movement)]),
        'No hay movimientos que coincidan con la consulta.'));
    const filters = filterForm([
        { key: 'producto_id', label: 'Producto', options: options(products, 'Todos') },
        { key: 'tipo', label: 'Tipo', options: movementKinds },
        { key: 'desde', label: 'Fecha inicial', type: 'date' },
        { key: 'hasta', label: 'Fecha final', type: 'date' },
    ], (filter) => load(filter));
    const exports = node('div', 'flet-actions', ...[['xlsx', 'Excel'], ['pdf', 'PDF']].map(([format, label]) =>
        button(`Exportar ${label}`, (event) => downloadReport(client.url(`reportes/${format}`, values(filters)), format, exportStatus, event.currentTarget), 'flet-button--outline')));
    target.replaceChildren(node('section', 'flet-surface flet-panel', filters, exports, exportStatus, result));
    return load();
}

async function loadBlock(block, load) {
    block.replaceChildren(node('p', 'flet-note', 'Consultando…'));
    try { block.replaceChildren(await load()); }
    catch (error) { block.replaceChildren(showError(error, () => loadBlock(block, load))); }
}

const indicators = [
    ['total_productos', 'Productos', 'products'], ['total_categorias', 'Categorías', 'categories'], ['productos_disponibles', 'Disponibles', 'check'],
    ['productos_agotados', 'Agotados', 'products'], ['total_unidades', 'Existencias', 'warehouse'], ['valor_total_inventario', 'Valor del inventario', 'chart'],
    ['total_movimientos_entrada', 'Entradas', 'history'], ['total_movimientos_salida', 'Salidas', 'history'],
];
function summaryCards(summary) {
    return node('div', 'flet-metrics flet-dashboard-metrics', ...indicators.map(([key, label, icon]) => node('article', 'flet-metric', tile(icon),
        node('div', '', node('small', '', label), node('strong', '', key === 'valor_total_inventario' ? `$ ${summary[key]}` : number.format(summary[key]))))));
}

function monthPeriods() {
    const now = new Date();
    const label = new Intl.DateTimeFormat('es-CO', { month: 'short', timeZone: 'UTC' });
    return Array.from({ length: 3 }, (_, index) => {
        const date = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - 2 + index, 1));
        return { key: date.toISOString().slice(0, 7), label: label.format(date), entrada: 0, salida: 0 };
    });
}

function activityBlock(items, periods) {
    if (!items.length) return node('p', 'flet-empty', 'No hay movimientos en este período.');
    const byMonth = new Map(periods.map((period) => [period.key, period]));
    for (const { created_at, tipo, cantidad } of items) {
        const period = byMonth.get(created_at?.slice(0, 7));
        if (period && (tipo === 'entrada' || tipo === 'salida')) period[tipo] += cantidad;
    }
    const scale = Math.max(1, ...periods.flatMap(({ entrada, salida }) => [entrada, salida]));
    const legend = node('p', 'flet-muted', 'Entradas y salidas por mes');
    const plot = node('div', 'flet-bar-chart');
    plot.setAttribute('role', 'img');
    plot.setAttribute('aria-label', periods.map(({ label, entrada, salida }) => `${label}: ${entrada} entradas, ${salida} salidas`).join(', '));
    for (const month of periods) {
        const pair = node('div', 'flet-bar-pair');
        for (const key of ['entrada', 'salida']) {
            const bar = node('span', `flet-bar flet-bar--${key}`);
            bar.title = `${key}: ${month[key]}`;
            bar.style.height = `${month[key] / scale * 100}%`;
            pair.append(bar);
        }
        plot.append(node('div', 'flet-bar-group', pair, node('span', '', month.label)));
    }

    const balances = periods.map(({ entrada, salida }) => entrada - salida);
    const magnitude = Math.max(1, ...balances.map(Math.abs));
    const svgElement = (tag) => document.createElementNS('http://www.w3.org/2000/svg', tag);
    const line = svgElement('svg');
    line.setAttribute('viewBox', '0 0 300 112');
    line.setAttribute('class', 'flet-line-chart');
    line.setAttribute('role', 'img');
    line.setAttribute('aria-label', periods.map(({ label }, index) => `${label}: balance ${balances[index]}`).join(', '));
    const zero = svgElement('line');
    for (const [attribute, value] of Object.entries({ x1: 10, y1: 56, x2: 290, y2: 56, class: 'flet-line-zero' })) zero.setAttribute(attribute, value);
    const points = balances.map((balance, index) => [25 + index * 125, 56 - 42 * balance / magnitude]);
    const trace = svgElement('polyline');
    trace.setAttribute('points', points.map((point) => point.join(',')).join(' '));
    line.append(zero, trace);
    for (const [index, [x, y]] of points.entries()) {
        const marker = svgElement('circle');
        marker.setAttribute('cx', x);
        marker.setAttribute('cy', y);
        marker.setAttribute('r', 4);
        const title = svgElement('title');
        title.textContent = `${periods[index].label}: ${balances[index]}`;
        marker.append(title);
        line.append(marker);
    }
    return node('div', 'flet-charts-pair', node('div', 'flet-panel', legend, plot),
        node('div', 'flet-panel', node('p', 'flet-muted', 'Balance neto mensual'), line));
}

function petResources(data, errors) {
    const contents = node('div', 'flet-panel');
    if (data.dog_ceo) {
        const list = node('div', 'flet-resource-list');
        for (const breed of data.dog_ceo) {
            const items = breed.subrazas?.length ? breed.subrazas.join(', ') : 'Sin subrazas';
            list.append(node('details', 'flet-pet-row', node('summary', '', breed.raza), node('p', 'flet-muted', items)));
        }
        contents.append(node('h3', '', 'Razas de perros'), list);
    }
    if (data.cataas) {
        contents.append(node('h3', '', 'CATAAS'), node('p', 'flet-note', `ID: ${data.cataas.id}`),
            node('p', 'flet-muted', (data.cataas.etiquetas ?? []).join(', ') || 'Sin etiquetas'));
    }
    for (const error of Object.values(errors ?? {})) {
        if (typeof error === 'string') contents.append(node('p', 'flet-alert flet-alert--error', error));
    }
    return contents;
}

function dashboard(client, target) {
    const summary = node('div');
    const recent = node('div');
    const activity = node('div');
    const pets = node('div');
    const timeline = node('div', 'flet-dashboard-pair', surface('Actividad mensual', 'chart', activity), surface('Últimos movimientos', 'history', recent));
    const refresh = () => Promise.all([
        loadBlock(summary, async () => summaryCards((await client.request('resumen')).data)),
        loadBlock(recent, async () => table(['Fecha', 'Producto', 'Tipo', 'Cantidad'],
            (await client.request('movimientos-inventario', { filters: { per_page: 5 } })).data
                .map((row) => [movementDate(row), row.producto_nombre, movementName(row), row.cantidad]), 'No hay movimientos recientes.')),
        loadBlock(activity, async () => {
            const periods = monthPeriods();
            const rows = await client.all('movimientos-inventario', { desde: `${periods[0].key}-01`, hasta: new Date().toISOString().slice(0, 10) });
            timeline.classList.toggle('flet-dashboard-pair--full', rows.length > 0);
            return activityBlock(rows, periods);
        }),
    ]);
    const resources = () => loadBlock(pets, async () => {
        const response = await client.request('recursos-mascotas');
        return petResources(response.data, response.errores);
    });
    target.replaceChildren(surface('Indicadores de inventario', 'pets', summary,
        node('div', 'flet-actions', button('Actualizar', refresh, 'flet-button--outline'))), timeline,
        surface('Recursos de mascotas', 'pets', button('Consultar recursos', resources, 'flet-button--outline'), pets));
    return refresh();
}

const root = document.querySelector('[data-panel-api]');
if (root) {
    const target = root.querySelector('[data-panel-content]');
    const fallback = root.querySelector('[data-panel-fallback], [data-catalog-summary]');
    const views = { dashboard, productos: products, categorias: categories, inventario: inventory, historial: history };
    const navigation = (section, filter, value) => {
        const url = new URL(root.dataset.panelProducts);
        url.searchParams.set('seccion', section);
        if (filter) url.searchParams.set(filter, value);
        return url.href;
    };
    const load = async () => {
        target.hidden = false;
        if (!fallback) target.replaceChildren(node('p', 'flet-note', 'Consultando…'));
        try {
            const render = views[root.dataset.panel];
            if (!render) return;
            await render(panelClient(root), target, navigation);
            if (fallback) fallback.hidden = true;
        } catch (error) { target.replaceChildren(showError(error, load)); }
    };
    load();
}

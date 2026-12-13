import { button, deleteRecord, editRecord, field, filterForm, node, openRecord, options, pagination, showError, surface, table, values } from './flet-panel-kit.js';

export const movementKinds = [['', 'Todos'], ['entrada', 'Entrada'], ['salida', 'Salida']];
export const quantity = (key, label, value = '', min = 1) => ({ key, label, value, type: 'number', required: true, min, step: 1 });
const productButton = (name, action) => button(name, action, 'flet-button--text flet-row-link');
const stockLabel = (product) => product.stock > 0 ? `${product.stock} unidades` : 'Agotado';

export function pageLoader(target, client, path, render) {
    let current = {};
    let sequence = 0;
    return async function load(filters = current, page = 1) {
        const requestNumber = ++sequence;
        current = filters;
        target.replaceChildren(node('p', 'flet-note', 'Consultando…'));
        try {
            const result = await client.request(path, { filters: { ...current, page } });
            if (requestNumber !== sequence) return;
            const last = result.meta.last_page;
            if (page > last) return load(current, last);
            target.replaceChildren(pagination(page, last, (next) => load(current, next)), render(result.data, () => load(current, page)));
        } catch (error) {
            if (requestNumber === sequence) target.replaceChildren(showError(error, () => load(current, page)));
        }
    };
}

export async function products(client, target, navigation) {
    const categories = await client.all('categorias');
    const categoriesById = new Map(categories.map(({ id, nombre }) => [id, nombre]));
    const types = [...new Set(categories.map(({ tipo_mascota }) => tipo_mascota).filter(Boolean))];
    const result = node('div', 'flet-panel');
    const initial = new URLSearchParams(location.search).get('categoria');

    function editor(product, refresh) {
        const fields = [
            { key: 'nombre', label: 'Nombre', value: product?.nombre, required: true },
            { key: 'marca', label: 'Marca', value: product?.marca, required: true },
            { key: 'precio', label: 'Precio', value: product?.precio, required: true, type: 'number', min: 0, step: '.01' },
            quantity('stock', product ? 'Existencias' : 'Stock inicial', product?.stock ?? 0, 0),
            { key: 'categoria_id', label: 'Categoría', options: options(categories, 'Selecciona una categoría'), value: product?.categoria_id, required: true },
        ];
        editRecord(product ? 'Editar producto' : 'Crear producto', fields, (data) => {
            const payload = { ...data, categoria_id: Number(data.categoria_id), stock: Number(data.stock) };
            if (product && payload.stock === product.stock) delete payload.stock;
            return client.request(product ? `productos/${product.id}` : 'productos', { method: product ? 'PATCH' : 'POST', data: payload });
        }, refresh);
    }

    function detail(product, refresh) {
        const actions = [['Ver inventario', () => location.assign(navigation('inventario', 'producto', product.id))]];
        if (client.manage) actions.push(
            ['Editar', () => editor(product, refresh)],
            ['Eliminar', () => deleteRecord(`¿Eliminar «${product.nombre}»?`, () => client.request(`productos/${product.id}`, { method: 'DELETE' }), refresh)],
        );
        openRecord(product.nombre, [['ID', product.id], ['Marca', product.marca], ['Precio', product.precio],
            ['Existencias', stockLabel(product)], ['Categoría', categoriesById.get(product.categoria_id)]], actions);
    }

    const load = pageLoader(result, client, 'productos', (rows, refresh) => table(['Nombre', 'Marca', 'Precio', 'Existencias', 'Categoría'],
        rows.map((product) => [productButton(product.nombre, () => detail(product, refresh)), product.marca, product.precio,
            product.stock, categoriesById.get(product.categoria_id) ?? '—']), 'No hay productos para mostrar.'));
    const form = filterForm([
        { key: 'categoria_id', label: 'Categoría', options: options(categories, 'Todas'), value: initial },
        { key: 'tipo_mascota', label: 'Tipo de mascota', options: [['', 'Todos'], ...types.map((type) => [type, type])] },
        { key: 'marca', label: 'Marca', type: 'search' },
        { key: 'disponible', label: 'Disponibilidad', options: [['', 'Todas'], ['true', 'Con existencias'], ['false', 'Sin existencias']] },
    ], (filters) => load(filters));
    if (client.manage) {
        if (categories.length) form.lastElementChild.append(button('Crear producto', () => editor(null, () => load()), 'flet-button--outline'));
        else form.append(node('p', 'flet-note', 'Se necesita una categoría antes de crear un producto.'));
    }
    target.replaceChildren(node('section', 'flet-surface flet-panel', form, result));
    return load(values(form));
}

function categoryChart(categories, products) {
    const totals = new Map();
    for (const product of products) totals.set(product.categoria_id, (totals.get(product.categoria_id) ?? 0) + 1);
    const palette = ['var(--flet-primary)', '#009688', 'var(--flet-amber)', '#9c27b0', '#d81b60', '#1e88e5'];
    let offset = 0;
    const stops = [];
    const legend = node('ul', 'flet-chart-list');
    for (const [index, category] of categories.entries()) {
        const count = totals.get(category.id) ?? 0;
        const color = palette[index % palette.length];
        const key = node('span');
        key.style.backgroundColor = color;
        legend.append(node('li', '', key, `${category.nombre} · ${count}`));
        if (!count) continue;
        const end = offset + count / products.length * 100;
        stops.push(`${color} ${offset}% ${end}%`);
        offset = end;
    }
    const disk = node('div', 'flet-chart-disk');
    disk.setAttribute('aria-hidden', 'true');
    if (stops.length) disk.style.backgroundImage = `conic-gradient(${stops.join(', ')})`;
    return surface('Productos por categoría', 'chart', node('div', 'flet-chart-layout', stops.length ? disk : null, legend));
}

export async function categories(client, target, navigation) {
    const [rows, allProducts] = await Promise.all([client.all('categorias'), client.all('productos')]);
    const result = node('div', 'flet-panel');
    let query = '';
    const refresh = async () => {
        try { await categories(client, target, navigation); }
        catch (error) { target.prepend(showError(error, refresh)); }
    };

    function editor(category) {
        editRecord(category ? 'Editar categoría' : 'Crear categoría', [
            { key: 'nombre', label: 'Nombre', value: category?.nombre, required: true },
            { key: 'tipo_mascota', label: 'Tipo de mascota', value: category?.tipo_mascota, required: true },
            { key: 'descripcion', label: 'Descripción', value: category?.descripcion },
        ], (data) => client.request(category ? `categorias/${category.id}` : 'categorias', {
            method: category ? 'PATCH' : 'POST', data: { ...data, descripcion: data.descripcion ?? null },
        }), refresh);
    }

    function show(category) {
        const actions = [['Ver productos', () => location.assign(navigation('productos', 'categoria', category.id))]];
        if (client.manage) actions.push(
            ['Editar', () => editor(category)],
            ['Eliminar', () => deleteRecord(`¿Eliminar «${category.nombre}»?`, () => client.request(`categorias/${category.id}`, { method: 'DELETE' }), refresh)],
        );
        openRecord(category.nombre, [['Tipo de mascota', category.tipo_mascota], ['Descripción', category.descripcion]], actions);
    }

    function render(page = 1) {
        const filtered = rows.filter((category) => [category.nombre, category.descripcion, category.tipo_mascota].some((value) => value?.toLowerCase().includes(query)));
        const start = (page - 1) * 10;
        result.replaceChildren(pagination(page, Math.max(1, Math.ceil(filtered.length / 10)), render), table(['Nombre', 'Descripción', 'Tipo de mascota'],
            filtered.slice(start, start + 10).map((category) => [productButton(category.nombre, () => show(category)), category.descripcion ?? '—', category.tipo_mascota])));
    }

    const form = filterForm([{ key: 'busqueda', label: 'Nombre, descripción o tipo de mascota', type: 'search' }], (filter) => {
        query = (filter.busqueda ?? '').toLowerCase().trim();
        render();
    });
    if (client.manage) form.lastElementChild.append(button('Crear categoría', () => editor(null), 'flet-button--outline'));
    target.replaceChildren(node('section', 'flet-surface flet-categories-layout',
        node('div', 'flet-panel', form, result), categoryChart(rows, allProducts)));
    render();
}

export function editMovement(client, products, movement, saved) {
    const editing = Boolean(movement?.id);
    const fields = [
        { key: 'producto_id', label: 'Producto', options: options(products, 'Selecciona un producto'), value: movement?.producto_id, required: true },
        { key: 'tipo', label: 'Tipo', options: movementKinds.slice(1), value: movement?.tipo ?? 'entrada', required: true },
        quantity('cantidad', 'Cantidad', movement?.cantidad),
        { key: 'motivo', label: 'Motivo', value: movement?.motivo, required: true },
    ];
    editRecord(editing ? 'Editar movimiento' : 'Registrar movimiento', fields, (data) => client.request(
        editing ? `movimientos-inventario/${movement.id}` : 'movimientos-inventario',
        { method: editing ? 'PATCH' : 'POST', data: { ...data, producto_id: Number(data.producto_id), cantidad: Number(data.cantidad) } },
    ), saved);
}

export async function inventory(client, target) {
    const rows = await client.all('productos');
    const selection = new URLSearchParams(location.search).get('producto');
    const catalog = field({ key: 'producto', label: 'Producto', options: options(rows, 'Selecciona un producto'), value: selection });
    const control = catalog.querySelector('select');
    const result = node('div', 'flet-panel');
    const requestStock = async () => {
        const selected = control.value;
        if (!selected) { result.replaceChildren(); return; }
        result.replaceChildren(node('p', 'flet-note', 'Consultando…'));
        try {
            const { data: current } = await client.request(`productos/${selected}`);
            if (selected !== control.value) return;
            const info = node('div', 'flet-metric', node('div', '', node('strong', '', stockLabel(current)), node('small', '', current.nombre)));
            const movement = (tipo) => editMovement(client, [current], { producto_id: current.id, tipo }, requestStock);
            const actions = node('div', 'flet-actions',
                button('Registrar entrada', () => movement('entrada')),
                button('Registrar salida', () => movement('salida'), 'flet-button--outline'),
                button('Actualizar existencias', () => editRecord('Actualizar existencias', [quantity('stock', 'Stock absoluto', current.stock, 0)],
                    ({ stock }) => client.request(`productos/${current.id}/stock`, { method: 'PATCH', data: { stock: Number(stock) } }), requestStock), 'flet-button--outline'));
            result.replaceChildren(info, actions);
        } catch (error) { result.replaceChildren(showError(error, requestStock)); }
    };
    control.addEventListener('change', requestStock);
    target.replaceChildren(surface('Consultar existencias', 'warehouse', rows.length ? catalog : node('p', 'flet-empty', 'No hay productos para consultar.'), result));
    return requestStock();
}

@php
    $initialCategory = request()->query('categoria');
    $initialCategory = is_string($initialCategory) ? $initialCategory : '';
@endphp

<section class="flet-surface flet-panel" data-catalog>
    <form class="flet-panel" data-catalog-filters hidden>
        <div class="flet-filter-grid">
            <div class="flet-field">
                <label for="filter-category">Categoría</label>
                <select id="filter-category" name="categoria">
                    <option value="">Todas</option>
                    @foreach ($categorias as $categoria)
                        <option value="{{ $categoria->id }}" @selected($initialCategory === (string) $categoria->id)>{{ $categoria->nombre }}</option>
                    @endforeach
                </select>
            </div>
            <div class="flet-field">
                <label for="filter-brand">Marca</label>
                <input id="filter-brand" name="marca" type="search">
            </div>
            <div class="flet-field">
                <label for="filter-availability">Disponibilidad</label>
                <select id="filter-availability" name="disponibilidad">
                    <option value="">Todas</option>
                    <option value="available">Con existencias</option>
                    <option value="out">Sin existencias</option>
                </select>
            </div>
            <div class="flet-field">
                <label for="filter-name">Nombre</label>
                <input id="filter-name" name="nombre" type="search">
            </div>
        </div>
        <div class="flet-actions">
            <button type="submit" class="flet-button"><x-flet-icon name="filter" />Aplicar filtros</button>
            <button type="reset" class="flet-button flet-button--text">Limpiar filtros</button>
        </div>
    </form>

    @can('create', App\Models\Producto::class)
        @if ($categorias->isNotEmpty())
            @include('productos.partials.crear')
        @else
            <p class="flet-note">Se necesita una categoría antes de crear un producto.</p>
        @endif
    @endcan

    <div class="flet-pagination" data-catalog-pagination hidden>
        <button type="button" class="flet-button flet-button--text" data-page-previous>Anterior</button>
        <span data-page-status role="status"></span>
        <button type="button" class="flet-button flet-button--text" data-page-next>Siguiente</button>
    </div>

    <p class="flet-empty" data-catalog-empty @if ($productos->isNotEmpty()) hidden @endif>
        <span class="flet-tile"><x-flet-icon name="products" /></span>No hay productos para mostrar.
    </p>

    @if ($productos->isNotEmpty())
        <div class="flet-table-frame" data-catalog-table>
            <table class="flet-table" aria-label="Catálogo de productos">
                <thead><tr>
                    <th scope="col">Nombre</th>
                    <th scope="col">Marca</th>
                    <th scope="col" class="flet-number">Precio</th>
                    <th scope="col" class="flet-number">Existencias</th>
                    <th scope="col">Categoría</th>
                </tr></thead>
                <tbody>
                    @foreach ($productos as $producto)
                        <tr id="producto-{{ $producto->id }}" data-product data-product-id="{{ $producto->id }}" data-category="{{ $producto->categoria_id }}" data-stock="{{ $producto->stock }}">
                            <th scope="row"><a href="#producto-{{ $producto->id }}" data-product-detail>{{ $producto->nombre }}</a></th>
                            <td>{{ $producto->marca }}</td>
                            <td class="flet-number">{{ $producto->precio }}</td>
                            <td @class(['flet-number', 'flet-stock-empty' => $producto->stock === 0])>{{ $producto->stock }}</td>
                            <td>{{ $producto->categoria->nombre }}</td>
                        </tr>
                    @endforeach
                </tbody>
            </table>
        </div>
    @endif

    <dialog class="flet-dialog" data-product-dialog aria-labelledby="product-detail-title">
        <div class="flet-panel">
            <h2 id="product-detail-title" data-detail-title></h2>
            <dl class="flet-detail-grid" data-detail-values></dl>
            <div class="flet-actions flet-actions--end">
                <a class="flet-button flet-button--outline" href="{{ route('web.productos.index', ['seccion' => 'inventario']) }}" data-detail-inventory>Ver inventario</a>
                <form method="dialog"><button class="flet-button flet-button--text">Cerrar</button></form>
            </div>
        </div>
    </dialog>

    <template data-catalog-summary-content>
        <div class="flet-metrics">
            <article class="flet-metric"><span class="flet-tile"><x-flet-icon name="products" /></span><div><strong>{{ $productos->count() }}</strong><small>Productos</small></div></article>
            <article class="flet-metric"><span class="flet-tile"><x-flet-icon name="categories" /></span><div><strong>{{ $categorias->count() }}</strong><small>Categorías</small></div></article>
        </div>
    </template>
</section>

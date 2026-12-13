<x-flet-shell title="Dashboard" active="dashboard">
    <section class="flet-welcome" aria-labelledby="welcome-title">
        <x-flet-icon name="pets" class="flet-paw" />
        <x-flet-icon name="pets" class="flet-paw flet-paw--secondary" />
        <span class="flet-tile"><x-flet-icon name="person" /></span>
        <div class="flet-welcome-copy">
            <h1 id="welcome-title">¡Bienvenido, {{ auth()->user()->role }}!</h1>
            <p>{{ auth()->user()->name }}</p>
            <div class="flet-session-meta">
                <span class="flet-role"><x-flet-icon name="person" />Rol: {{ ucfirst(auth()->user()->role) }}</span>
                <p>{{ auth()->user()->email }}</p>
            </div>
        </div>
    </section>

    @can('viewAny', App\Models\Producto::class)
        <section class="flet-surface flet-panel" data-catalog-summary="{{ route('web.productos.index') }}" aria-labelledby="summary-title">
            <x-flet-heading icon="pets" id="summary-title">Indicadores del catálogo</x-flet-heading>
            <div data-summary-content aria-live="polite" hidden></div>
            <div class="flet-shortcuts">
                <a href="{{ route('web.productos.index') }}"><span class="flet-tile"><x-flet-icon name="products" /></span>Productos</a>
                <a href="{{ route('web.productos.index', ['seccion' => 'categorias']) }}"><span class="flet-tile"><x-flet-icon name="categories" /></span>Categorías</a>
                <a href="{{ route('web.productos.index', ['seccion' => 'inventario']) }}"><span class="flet-tile"><x-flet-icon name="warehouse" /></span>Inventario</a>
            </div>
        </section>
    @endcan

    @if (Route::has('panel.datos.resumen'))
        <div class="flet-panel" data-panel-content hidden></div>
    @endif

    @can('viewApiDocs')
        <section class="flet-surface flet-panel">
            <x-flet-heading icon="dashboard">Documentación de la API</x-flet-heading>
            <div class="flet-actions">
                <a class="flet-button flet-button--outline" href="{{ url('/docs/api') }}">Scramble v1</a>
                <a class="flet-button flet-button--outline" href="{{ url('/docs/api/v2') }}">Scramble v2</a>
            </div>
        </section>
    @endcan
</x-flet-shell>

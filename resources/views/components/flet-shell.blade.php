@props(['title', 'active'])

<x-flet-document :title="$title . ' · Tienda de Mascotas'">
    <div class="flet-workspace">
        <header class="flet-surface flet-toolbar">
            <details class="flet-drawer" data-drawer>
                <summary class="flet-icon-button" aria-label="Abrir menú" title="Abrir menú"><x-flet-icon name="menu" /></summary>
                <nav class="flet-drawer-menu" aria-label="Menú principal">
                    <div class="flet-drawer-heading"><strong>Tienda de Mascotas</strong><span>{{ ucfirst(auth()->user()->role) }}</span></div>
                    <a href="{{ route('dashboard') }}" @if ($active === 'dashboard') aria-current="page" @endif><x-flet-icon name="dashboard" />Dashboard</a>
                    @can('viewAny', App\Models\Producto::class)
                        <a href="{{ route('web.productos.index') }}" @if ($active === 'productos') aria-current="page" @endif><x-flet-icon name="products" />Productos</a>
                        <a href="{{ route('web.productos.index', ['seccion' => 'categorias']) }}" @if ($active === 'categorias') aria-current="page" @endif><x-flet-icon name="categories" />Categorías</a>
                        <a href="{{ route('web.productos.index', ['seccion' => 'inventario']) }}" @if ($active === 'inventario') aria-current="page" @endif><x-flet-icon name="warehouse" />Inventario</a>
                        @if (Route::has('panel.datos.movimientos-inventario.index'))
                            <a href="{{ route('web.productos.index', ['seccion' => 'historial']) }}" @if ($active === 'historial') aria-current="page" @endif><x-flet-icon name="history" />Historial</a>
                        @endif
                    @endcan
                    <form method="POST" action="{{ route('logout') }}">
                        @csrf
                        <button type="submit"><x-flet-icon name="logout" />Cerrar sesión</button>
                    </form>
                </nav>
            </details>
            <span class="flet-tile flet-brand"><x-flet-icon name="pets" /></span>
            <div class="flet-toolbar-label"><strong>Tienda de Mascotas</strong><span>Gestión de inventario</span></div>
            <x-flet-theme />
        </header>
        <main class="flet-workspace-main"
            @if (Route::has('panel.datos.resumen'))
                data-panel="{{ $active }}" data-panel-api="{{ route('panel.datos.resumen') }}" data-panel-csrf="{{ csrf_token() }}"
                data-panel-login="{{ route('login') }}" data-panel-products="{{ route('web.productos.index') }}"
                data-panel-manage="{{ auth()->user()->can('create', App\Models\Producto::class) ? '1' : '0' }}"
            @endif>
            {{ $slot }}
        </main>
        @if (Route::has('panel.datos.resumen'))
            @foreach (['pets', 'chart', 'history', 'warehouse', 'products', 'categories', 'check'] as $icon)
                <template data-panel-icon="{{ $icon }}"><span class="flet-tile"><x-flet-icon :name="$icon" /></span></template>
            @endforeach
        @endif
    </div>
</x-flet-document>

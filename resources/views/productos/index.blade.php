@php
    $section = match (request()->query('seccion')) {
        'categorias' => 'categorias',
        'inventario' => 'inventario',
        'historial' => Route::has('panel.datos.movimientos-inventario.index') ? 'historial' : 'productos',
        default => 'productos',
    };
    $title = match ($section) {
        'categorias' => 'Categorías',
        'inventario' => 'Inventario',
        'historial' => 'Historial',
        default => 'Productos',
    };
    $icon = match ($section) {
        'categorias' => 'categories',
        'inventario' => 'warehouse',
        'historial' => 'history',
        default => 'products',
    };
@endphp

<x-flet-shell :title="$title" :active="$section">
    <x-flet-heading :icon="$icon" level="h1">{{ $title }}</x-flet-heading>

    @if ($section !== 'historial')
        <div class="flet-panel" data-panel-fallback>
            @if ($section === 'categorias')
                @include('productos.partials.categorias')
            @elseif ($section === 'inventario')
                @include('productos.partials.inventario')
            @else
                @include('productos.partials.catalogo')
            @endif
        </div>
    @endif
    @if (Route::has('panel.datos.resumen'))
        <div class="flet-panel" data-panel-content hidden></div>
    @endif
</x-flet-shell>

@php($productsByCategory = $productos->groupBy('categoria_id'))

<section class="flet-surface flet-panel" aria-labelledby="category-chart-title">
    <x-flet-heading icon="chart" id="category-chart-title">Productos por categoría</x-flet-heading>
    @if ($productos->isNotEmpty())
        <div class="flet-chart-layout" data-category-chart>
            <div class="flet-chart-disk" data-chart-disk hidden aria-hidden="true"></div>
            <ul class="flet-chart-list">
                @foreach ($categorias as $categoria)
                    @php($productCount = $productsByCategory->get($categoria->id)?->count() ?? 0)
                    <li data-chart-count="{{ $productCount }}"><span data-chart-key hidden aria-hidden="true"></span>{{ $categoria->nombre }} · {{ $productCount }}</li>
                @endforeach
            </ul>
        </div>
    @else
        <p class="flet-empty">No hay productos para mostrar.</p>
    @endif
</section>

<section class="flet-surface flet-panel" aria-labelledby="category-list-title">
    <x-flet-heading icon="categories" id="category-list-title">Catálogo de categorías</x-flet-heading>
    <div class="flet-table-frame">
        <table class="flet-table">
            <thead><tr><th scope="col">Nombre</th><th scope="col">Productos</th></tr></thead>
            <tbody>
                @forelse ($categorias as $categoria)
                    <tr>
                        <td>{{ $categoria->nombre }}</td>
                        <td><a href="{{ route('web.productos.index', ['categoria' => $categoria->id]) }}">Ver productos de {{ $categoria->nombre }}</a></td>
                    </tr>
                @empty
                    <tr><td colspan="2">No hay categorías para mostrar.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
</section>

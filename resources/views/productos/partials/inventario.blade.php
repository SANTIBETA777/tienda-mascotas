@php
    $selection = request()->query('producto');
    $selected = is_string($selection) && ctype_digit($selection) ? $productos->firstWhere('id', (int) $selection) : null;
@endphp

<section class="flet-surface flet-panel" aria-labelledby="stock-title">
    <x-flet-heading icon="warehouse" id="stock-title">Consultar existencias</x-flet-heading>

    @if ($productos->isNotEmpty())
        <form class="flet-panel" method="GET" action="{{ route('web.productos.index') }}">
            <input type="hidden" name="seccion" value="inventario">
            <div class="flet-field">
                <label for="inventory-product">Producto</label>
                <select id="inventory-product" name="producto" required>
                    <option value="">Selecciona un producto</option>
                    @foreach ($productos as $producto)
                        <option value="{{ $producto->id }}" @selected($selected?->id === $producto->id)>{{ $producto->nombre }}</option>
                    @endforeach
                </select>
            </div>
            <div class="flet-actions"><button class="flet-button" type="submit">Consultar existencias</button></div>
        </form>
        @if ($selected)
            <div class="flet-metric" role="status">
                <span class="flet-tile"><x-flet-icon name="warehouse" /></span>
                <div><strong>{{ $selected->stock }} unidades</strong><small>{{ $selected->nombre }} · {{ $selected->categoria->nombre }}</small></div>
            </div>
        @elseif (is_string($selection) && $selection !== '')
            <p class="flet-alert flet-alert--error" role="status">El producto seleccionado no está disponible.</p>
        @endif
    @else
        <p class="flet-empty">No hay productos para consultar.</p>
    @endif
</section>

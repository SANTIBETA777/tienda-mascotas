<x-guest-layout>
    <h1 class="text-xl font-semibold">Productos</h1>

    @can('create', App\Models\Producto::class)
        @php
            $valorAnterior = static function (string $campo, string $predeterminado = ''): string {
                $valor = old($campo);

                return is_scalar($valor) ? (string) $valor : $predeterminado;
            };
        @endphp

        <form class="mt-4" method="POST" action="{{ route('web.productos.store') }}">
            @csrf

            <div>
                <x-input-label for="nombre" value="Nombre" />
                <x-text-input id="nombre" name="nombre" class="mt-1 block w-full" :value="$valorAnterior('nombre')" required />
                <x-input-error :messages="$errors->get('nombre')" />
            </div>

            <div class="mt-4">
                <x-input-label for="marca" value="Marca" />
                <x-text-input id="marca" name="marca" class="mt-1 block w-full" :value="$valorAnterior('marca')" required />
                <x-input-error :messages="$errors->get('marca')" />
            </div>

            <div class="mt-4">
                <x-input-label for="precio" value="Precio" />
                <x-text-input id="precio" name="precio" type="number" min="0" step="0.01" class="mt-1 block w-full" :value="$valorAnterior('precio')" required />
                <x-input-error :messages="$errors->get('precio')" />
            </div>

            <div class="mt-4">
                <x-input-label for="stock" value="Stock inicial" />
                <x-text-input id="stock" name="stock" type="number" min="0" step="1" class="mt-1 block w-full" :value="$valorAnterior('stock', '0')" required />
                <x-input-error :messages="$errors->get('stock')" />
            </div>

            <div class="mt-4">
                <x-input-label for="categoria_id" value="Categoría" />
                <select id="categoria_id" name="categoria_id" class="mt-1 block w-full rounded-md" required>
                    <option value="">Selecciona una categoría</option>
                    @foreach ($categorias as $categoria)
                        <option value="{{ $categoria->id }}" @selected($valorAnterior('categoria_id') === (string) $categoria->id)>
                            {{ $categoria->nombre }}
                        </option>
                    @endforeach
                </select>
                <x-input-error :messages="$errors->get('categoria_id')" />
            </div>

            <x-primary-button class="mt-4">Crear producto</x-primary-button>
        </form>
    @endcan

    <div class="mt-6 overflow-x-auto">
        <table class="w-full text-left">
            <thead>
                <tr>
                    <th scope="col" class="px-2 py-2">ID</th>
                    <th scope="col" class="px-2 py-2">Nombre</th>
                    <th scope="col" class="px-2 py-2">Marca</th>
                    <th scope="col" class="px-2 py-2">Precio</th>
                    <th scope="col" class="px-2 py-2">Stock</th>
                    <th scope="col" class="px-2 py-2">Categoría</th>
                </tr>
            </thead>
            <tbody>
                @forelse ($productos as $producto)
                    <tr id="producto-{{ $producto->id }}">
                        <td class="px-2 py-2">{{ $producto->id }}</td>
                        <td class="px-2 py-2">{{ $producto->nombre }}</td>
                        <td class="px-2 py-2">{{ $producto->marca }}</td>
                        <td class="px-2 py-2">{{ $producto->precio }}</td>
                        <td class="px-2 py-2">{{ $producto->stock }}</td>
                        <td class="px-2 py-2">{{ $producto->categoria->nombre }}</td>
                    </tr>
                @empty
                    <tr>
                        <td colspan="6" class="px-2 py-2">No hay productos registrados.</td>
                    </tr>
                @endforelse
            </tbody>
        </table>
    </div>
</x-guest-layout>

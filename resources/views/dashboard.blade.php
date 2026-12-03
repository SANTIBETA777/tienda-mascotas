<x-guest-layout>
    <p>{{ auth()->user()->name }} · {{ auth()->user()->role }}</p>

    @can('viewAny', App\Models\Producto::class)
        <p><a href="{{ route('web.productos.index') }}">Productos</a></p>
    @endcan

    @can('viewApiDocs')
        <p><a href="{{ url('/docs/api') }}">Documentación de la API</a></p>
    @endcan

    <form method="POST" action="{{ route('logout') }}">
        @csrf
        <button type="submit">Cerrar sesión</button>
    </form>
</x-guest-layout>

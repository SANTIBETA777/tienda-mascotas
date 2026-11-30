<x-guest-layout>
    <p>{{ auth()->user()->name }} · {{ auth()->user()->role }}</p>

    @can('viewApiDocs')
        <p><a href="{{ url('/docs/api') }}">Documentación de la API</a></p>
    @endcan

    <form method="POST" action="{{ route('logout') }}">
        @csrf
        <button type="submit">Cerrar sesión</button>
    </form>
</x-guest-layout>

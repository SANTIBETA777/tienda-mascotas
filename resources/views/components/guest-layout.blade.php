@props(['description' => null])

<x-flet-document>
    <main class="flet-guest">
        <div class="flet-surface flet-guest-card">
            <header class="flet-guest-top">
                <x-flet-theme />
                <span class="flet-tile"><x-flet-icon name="pets" /></span>
                <h1><a href="{{ url('/') }}">Tienda de Mascotas</a></h1>
                @if ($description)
                    <p>{{ $description }}</p>
                @endif
            </header>
            {{ $slot }}
        </div>
    </main>
</x-flet-document>

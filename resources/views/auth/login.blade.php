<x-guest-layout description="Accede al catálogo y al inventario con tu cuenta.">
    @if (session('status'))
        <p class="flet-alert" role="status">{{ session('status') }}</p>
    @endif

    <form class="flet-login-form" method="POST" action="{{ route('login') }}">
        @csrf
        <div class="flet-field flet-field--icon">
            <label for="email">Correo electrónico</label>
            <x-flet-icon name="mail" />
            <input id="email" type="email" name="email" value="{{ old('email') }}" placeholder=" " autocomplete="username" required
                @error('email') aria-invalid="true" aria-describedby="email-error" @enderror>
            <x-input-error id="email-error" class="flet-field-errors" :messages="$errors->get('email')" />
        </div>

        <div class="flet-field flet-field--icon">
            <label for="password">Contraseña</label>
            <x-flet-icon name="lock" />
            <input id="password" type="password" name="password" placeholder=" " autocomplete="current-password" required
                @error('password') aria-invalid="true" aria-describedby="password-error" @enderror>
            <x-input-error id="password-error" class="flet-field-errors" :messages="$errors->get('password')" />
        </div>

        @if (Route::has('password.request'))
            <a class="flet-button flet-button--text" href="{{ route('password.request') }}">¿Olvidaste tu contraseña?</a>
        @endif

        <button class="flet-button" type="submit">Iniciar sesión</button>

        <label class="flet-remember" for="remember_me">
            <input id="remember_me" type="checkbox" name="remember">
            <span>Recordarme</span>
        </label>
    </form>
</x-guest-layout>

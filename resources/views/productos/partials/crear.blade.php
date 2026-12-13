@php
    $valorAnterior = static function (string $campo, string $predeterminado = ''): string {
        $valor = old($campo);
        return is_scalar($valor) ? (string) $valor : $predeterminado;
    };
    $campos = [
        'nombre' => ['Nombre', 'text', ''],
        'marca' => ['Marca', 'text', ''],
        'precio' => ['Precio', 'number', ''],
        'stock' => ['Stock inicial', 'number', '0'],
    ];
@endphp

<details class="flet-create" data-create-panel @if ($errors->any()) open @endif>
    <summary class="flet-button flet-button--outline"><x-flet-icon name="add" />Crear producto</summary>
    <form class="flet-panel" method="POST" action="{{ route('web.productos.store') }}" data-create-form>
        @csrf
        <div class="flet-fields">
            @foreach ($campos as $name => [$label, $type, $default])
                <div class="flet-field">
                    <label for="{{ $name }}">{{ $label }}</label>
                    <input id="{{ $name }}" name="{{ $name }}" type="{{ $type }}" value="{{ $valorAnterior($name, $default) }}" required
                        @if ($type === 'number') min="0" step="{{ $name === 'precio' ? '0.01' : '1' }}" @endif
                        @error($name) aria-invalid="true" aria-describedby="{{ $name }}-error" @enderror>
                    <x-input-error id="{{ $name }}-error" class="flet-field-errors" :messages="$errors->get($name)" />
                </div>
            @endforeach
            <div class="flet-field flet-field--wide">
                <label for="categoria_id">Categoría</label>
                <select id="categoria_id" name="categoria_id" required @error('categoria_id') aria-invalid="true" aria-describedby="categoria_id-error" @enderror>
                    <option value="">Selecciona una categoría</option>
                    @foreach ($categorias as $categoria)
                        <option value="{{ $categoria->id }}" @selected($valorAnterior('categoria_id') === (string) $categoria->id)>{{ $categoria->nombre }}</option>
                    @endforeach
                </select>
                <x-input-error id="categoria_id-error" class="flet-field-errors" :messages="$errors->get('categoria_id')" />
            </div>
        </div>
        <div class="flet-actions flet-actions--end">
            <button type="button" class="flet-button flet-button--text" data-create-cancel hidden>Cancelar</button>
            <button type="submit" class="flet-button">Guardar</button>
        </div>
    </form>
</details>

<dialog class="flet-dialog" data-create-dialog aria-labelledby="confirm-title">
    <form method="dialog" class="flet-panel">
        <span class="flet-tile"><x-flet-icon name="check" /></span>
        <h2 id="confirm-title">Confirmar creación</h2>
        <p data-create-message></p>
        <div class="flet-actions flet-actions--end">
            <button class="flet-button flet-button--text" value="cancel">Cancelar</button>
            <button class="flet-button" value="confirm">Confirmar</button>
        </div>
    </form>
</dialog>

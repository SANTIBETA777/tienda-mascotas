<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class StoreProductoRequest extends FormRequest
{
    protected function prepareForValidation(): void
    {
        if (! $this->routeIs('web.productos.store') || $this->isJson()) {
            return;
        }

        foreach (['categoria_id', 'stock'] as $campo) {
            $valor = $this->post($campo);
            if (! is_string($valor) || ! ctype_digit($valor)) {
                continue;
            }

            $entero = filter_var(ltrim($valor, '0') ?: '0', FILTER_VALIDATE_INT);
            if ($entero !== false) {
                $this->merge([$campo => $entero]);
            }
        }
    }

    public function rules(): array
    {
        return [
            'nombre' => ['required', 'string', 'max:150'],
            'marca' => ['required', 'string', 'max:100'],
            'precio' => ['bail', 'required', 'numeric', 'decimal:0,2', 'min:0', 'max:9999999999.99'],
            'stock' => ['sometimes', 'required', 'integer:strict', 'min:0', 'max:4294967295'],
            'categoria_id' => ['bail', 'required', 'integer:strict', 'min:1', 'exists:categorias,id'],
        ];
    }
}

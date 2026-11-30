<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class UpdateProductoRequest extends FormRequest
{
    public function rules(): array
    {
        $presence = $this->isMethod('patch') ? ['sometimes', 'required'] : ['required'];

        return [
            'nombre' => [...$presence, 'string', 'max:150'],
            'marca' => [...$presence, 'string', 'max:100'],
            'precio' => ['bail', ...$presence, 'numeric', 'decimal:0,2', 'min:0', 'max:9999999999.99'],
            'stock' => [...$presence, 'integer:strict', 'min:0', 'max:4294967295'],
            'categoria_id' => ['bail', ...$presence, 'integer:strict', 'min:1', 'exists:categorias,id'],
        ];
    }
}

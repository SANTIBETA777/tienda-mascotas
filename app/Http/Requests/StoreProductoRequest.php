<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class StoreProductoRequest extends FormRequest
{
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

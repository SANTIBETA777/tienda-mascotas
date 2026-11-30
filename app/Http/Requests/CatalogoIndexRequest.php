<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class CatalogoIndexRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'page' => ['sometimes', 'required', 'integer', 'min:1', 'max:2147483647'],
            'per_page' => ['sometimes', 'required', 'integer', 'min:1', 'max:'.config('catalogo.paginacion.maximo')],
        ];
    }

    public function perPage(): int
    {
        return (int) $this->validated('per_page', min(
            config('catalogo.paginacion.por_defecto'),
            config('catalogo.paginacion.maximo'),
        ));
    }
}

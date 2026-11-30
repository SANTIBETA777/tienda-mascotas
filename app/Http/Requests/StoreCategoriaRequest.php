<?php

namespace App\Http\Requests;

use App\Rules\MaxBytes;
use Illuminate\Foundation\Http\FormRequest;

class StoreCategoriaRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'nombre' => ['required', 'string', 'max:150'],
            'descripcion' => ['nullable', 'string', new MaxBytes(65535)],
            'tipo_mascota' => ['required', 'string', 'max:100'],
        ];
    }
}

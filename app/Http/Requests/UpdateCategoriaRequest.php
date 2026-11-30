<?php

namespace App\Http\Requests;

use App\Rules\MaxBytes;
use Illuminate\Foundation\Http\FormRequest;

class UpdateCategoriaRequest extends FormRequest
{
    public function rules(): array
    {
        $presence = $this->isMethod('patch') ? ['sometimes', 'required'] : ['required'];

        return [
            'nombre' => [...$presence, 'string', 'max:150'],
            'descripcion' => ['nullable', 'string', new MaxBytes(65535)],
            'tipo_mascota' => [...$presence, 'string', 'max:100'],
        ];
    }
}

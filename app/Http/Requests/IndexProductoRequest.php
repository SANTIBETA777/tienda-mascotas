<?php

namespace App\Http\Requests;

use Illuminate\Validation\Rule;

class IndexProductoRequest extends CatalogoIndexRequest
{
    public function validationData(): array
    {
        return $this->query();
    }

    public function rules(): array
    {
        return [
            ...parent::rules(),
            'categoria_id' => ['sometimes', 'required', 'integer', 'min:1'],
            'tipo_mascota' => ['sometimes', 'required', 'string', 'max:100'],
            'marca' => ['sometimes', 'required', 'string', 'max:100'],
            'disponible' => ['bail', 'sometimes', 'required', 'string', Rule::in(['true', 'false', '1', '0'])],
        ];
    }

    public function disponible(): ?bool
    {
        return match ($this->validated('disponible')) {
            'true', '1' => true,
            'false', '0' => false,
            default => null,
        };
    }
}

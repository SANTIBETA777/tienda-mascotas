<?php

namespace App\Http\Requests;

class UpdateMovimientoRequest extends StoreMovimientoRequest
{
    public function rules(): array
    {
        $rules = parent::rules();

        return $this->isMethod('patch')
            ? array_map(fn (array $rules): array => ['sometimes', ...$rules], $rules)
            : $rules;
    }
}

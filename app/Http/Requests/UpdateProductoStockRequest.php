<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Validator;

class UpdateProductoStockRequest extends FormRequest
{
    public function validationData(): array
    {
        return $this->isJson() ? $this->json()->all() : [];
    }

    public function rules(): array
    {
        return [
            'stock' => ['bail', 'required', 'integer:strict', 'min:0', 'max:4294967295'],
        ];
    }

    public function after(): array
    {
        return [
            function (Validator $validator): void {
                $extraFields = array_diff(array_keys($this->validationData()), ['stock']);

                foreach ($extraFields as $field) {
                    $validator->errors()->add((string) $field, 'Este campo no está permitido.');
                }
            },
        ];
    }
}

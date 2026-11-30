<?php

namespace App\Http\Requests;

use App\Models\MovimientoInventario;
use Illuminate\Validation\Rule;

class IndexMovimientoRequest extends CatalogoIndexRequest
{
    public function validationData(): array
    {
        return $this->query();
    }

    public function rules(): array
    {
        return [
            ...parent::rules(),
            'producto_id' => ['sometimes', 'required', 'integer', 'min:1'],
            'tipo' => ['sometimes', 'required', 'string', Rule::in([MovimientoInventario::ENTRADA, MovimientoInventario::SALIDA])],
            'desde' => ['sometimes', 'required', 'date_format:Y-m-d'],
            'hasta' => ['sometimes', 'required', 'date_format:Y-m-d', Rule::when($this->has('desde'), 'after_or_equal:desde')],
        ];
    }
}

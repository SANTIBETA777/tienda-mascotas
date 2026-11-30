<?php

namespace App\Http\Requests;

use App\Models\MovimientoInventario;
use App\Services\Inventario;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class StoreMovimientoRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'producto_id' => ['bail', 'required', 'integer:strict', 'min:1', 'exists:productos,id'],
            'tipo' => ['required', 'string', Rule::in([MovimientoInventario::ENTRADA, MovimientoInventario::SALIDA])],
            'cantidad' => ['required', 'integer:strict', 'min:1', 'max:'.Inventario::STOCK_MAXIMO],
            'motivo' => ['required', 'string', 'max:255'],
        ];
    }
}

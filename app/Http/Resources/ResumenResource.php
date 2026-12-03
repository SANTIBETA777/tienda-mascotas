<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class ResumenResource extends JsonResource
{
    public function toArray(Request $request): array
    {
        return [
            'total_categorias' => (int) $this->total_categorias,
            'total_productos' => (int) $this->total_productos,
            'productos_disponibles' => (int) $this->productos_disponibles,
            'productos_agotados' => (int) $this->productos_agotados,
            'total_unidades' => (int) $this->total_unidades,
            'valor_total_inventario' => (string) $this->valor_total_inventario,
            'total_movimientos_entrada' => (int) $this->total_movimientos_entrada,
            'total_movimientos_salida' => (int) $this->total_movimientos_salida,
        ];
    }
}

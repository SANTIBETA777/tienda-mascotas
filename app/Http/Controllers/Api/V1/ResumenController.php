<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Models\Categoria;
use App\Models\MovimientoInventario;
use App\Models\Producto;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;

class ResumenController extends Controller
{
    public function __invoke(): JsonResponse
    {
        $categorias = Categoria::query()->selectRaw('COUNT(*) AS total_categorias');
        $productos = Producto::query()->selectRaw(
            'COUNT(*) AS total_productos,
             COUNT(CASE WHEN stock > 0 THEN 1 END) AS productos_disponibles,
             COUNT(CASE WHEN stock = 0 THEN 1 END) AS productos_agotados,
             COALESCE(SUM(stock), 0) AS total_unidades,
             CAST(COALESCE(SUM(precio * stock), 0) AS DECIMAL(65, 2)) AS valor_total_inventario'
        );
        $movimientos = MovimientoInventario::query()->selectRaw(
            'COUNT(CASE WHEN tipo = ? THEN 1 END) AS total_movimientos_entrada,
             COUNT(CASE WHEN tipo = ? THEN 1 END) AS total_movimientos_salida',
            [MovimientoInventario::ENTRADA, MovimientoInventario::SALIDA],
        );

        $totales = DB::query()->fromSub($productos, 'productos_totales')
            ->crossJoinSub($categorias, 'categorias_totales')
            ->crossJoinSub($movimientos, 'movimientos_totales')->first();

        return response()->json(['data' => [
            'total_categorias' => (int) $totales->total_categorias,
            'total_productos' => (int) $totales->total_productos,
            'productos_disponibles' => (int) $totales->productos_disponibles,
            'productos_agotados' => (int) $totales->productos_agotados,
            'total_unidades' => (int) $totales->total_unidades,
            'valor_total_inventario' => (string) $totales->valor_total_inventario,
            'total_movimientos_entrada' => (int) $totales->total_movimientos_entrada,
            'total_movimientos_salida' => (int) $totales->total_movimientos_salida,
        ]]);
    }
}

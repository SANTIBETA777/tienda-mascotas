<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Resources\ResumenResource;
use App\Models\Categoria;
use App\Models\MovimientoInventario;
use App\Models\Producto;
use Dedoc\Scramble\Attributes\Response;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;

class ResumenController extends Controller
{
    #[Response(type: 'array{data: array{total_categorias: int, total_productos: int, productos_disponibles: int, productos_agotados: int, total_unidades: int, valor_total_inventario: string, total_movimientos_entrada: int, total_movimientos_salida: int}}')]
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

        return response()->json(['data' => ResumenResource::make($totales)->resolve()]);
    }
}

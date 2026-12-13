<?php

use App\Http\Controllers\Api\V1\CategoriaController;
use App\Http\Controllers\Api\V1\MovimientoInventarioController;
use App\Http\Controllers\Api\V1\ProductoController;
use App\Http\Controllers\Api\V1\RecursosMascotasController;
use App\Http\Controllers\Api\V1\ResumenController;
use App\Http\Controllers\WebInventoryReportController;
use App\Models\Categoria;
use App\Models\MovimientoInventario;
use App\Models\Producto;
use Illuminate\Support\Facades\Route;

Route::prefix('panel/datos')->name('panel.datos.')->middleware(['auth:web', 'throttle:60,1,panel-web'])
    ->where(['categoria' => '[0-9]+', 'producto' => '[0-9]+', 'movimiento' => '[0-9]+'])
    ->group(function () {
        Route::apiResource('categorias', CategoriaController::class)
            ->parameters(['categorias' => 'categoria'])
            ->middlewareFor('index', 'can:viewAny,'.Categoria::class)
            ->middlewareFor('show', 'can:view,categoria')
            ->middlewareFor('store', 'can:create,'.Categoria::class)
            ->middlewareFor('update', 'can:update,categoria')
            ->middlewareFor('destroy', 'can:delete,categoria');

        Route::apiResource('productos', ProductoController::class)
            ->parameters(['productos' => 'producto'])
            ->middlewareFor('index', 'can:viewAny,'.Producto::class)
            ->middlewareFor('show', 'can:view,producto')
            ->middlewareFor('store', 'can:create,'.Producto::class)
            ->middlewareFor('update', 'can:update,producto')
            ->middlewareFor('destroy', 'can:delete,producto');
        Route::patch('productos/{producto}/stock', [ProductoController::class, 'updateStock'])
            ->can('updateStock', 'producto')->name('productos.stock.update');

        Route::apiResource('movimientos-inventario', MovimientoInventarioController::class)
            ->parameters(['movimientos-inventario' => 'movimiento'])
            ->middlewareFor('index', 'can:viewAny,'.MovimientoInventario::class)
            ->middlewareFor('show', 'can:view,movimiento')
            ->middlewareFor('store', 'can:create,'.MovimientoInventario::class)
            ->middlewareFor('update', 'can:update,movimiento')
            ->middlewareFor('destroy', 'can:delete,movimiento');

        Route::get('resumen', ResumenController::class)->name('resumen');
        Route::get('recursos-mascotas', RecursosMascotasController::class)->name('recursos');
        Route::get('reportes/{format}', WebInventoryReportController::class)
            ->whereIn('format', ['xlsx', 'pdf'])
            ->can('viewAny', MovimientoInventario::class)->name('reportes');
    });

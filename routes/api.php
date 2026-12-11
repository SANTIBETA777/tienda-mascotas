<?php

use App\Http\Controllers\Api\V1\AuthController;
use App\Http\Controllers\Api\V1\CategoriaController;
use App\Http\Controllers\Api\V1\MovimientoInventarioController;
use App\Http\Controllers\Api\V1\ProductoController;
use App\Http\Controllers\Api\V1\RecursosMascotasController;
use App\Http\Controllers\Api\V1\ResumenController;
use App\Http\Controllers\Api\V2\ProductoController as ProductoV2Controller;
use App\Http\Middleware\LogApiRequests;
use App\Models\Categoria;
use App\Models\MovimientoInventario;
use App\Models\Producto;
use Illuminate\Support\Facades\Route;

Route::prefix('v1')->middleware(LogApiRequests::class)->group(function () {
    Route::controller(AuthController::class)->group(function () {
        Route::middleware('throttle:auth-public')->group(function () {
            Route::post('/login', 'login');
            Route::post('/register', 'register')->middleware('auth:sanctum')->can('registerApiUsers');
        });

        Route::middleware(['auth:sanctum', 'throttle:60,1'])->group(function () {
            Route::get('/me', 'me');
            Route::get('/user', 'user');
            Route::post('/logout', 'logout');
        });
    });

    Route::middleware(['auth:sanctum', 'throttle:60,1,api-v1-operaciones'])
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
            Route::get('resumen', ResumenController::class)->name('resumen.index');
        });

    Route::get('recursos-mascotas', RecursosMascotasController::class)
        ->middleware(['auth:sanctum', 'throttle:30,1,recursos-mascotas'])->name('recursos-mascotas.index');
});

Route::get('v2/productos', ProductoV2Controller::class)
    ->middleware([LogApiRequests::class, 'auth:sanctum', 'throttle:60,1,api-v1-operaciones'])
    ->can('viewAny', Producto::class)
    ->name('api.v2.productos.index');

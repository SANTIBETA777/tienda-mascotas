<?php

use App\Http\Controllers\ProductoWebController;
use App\Models\Producto;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Route;

Route::get('/', function (Request $request): RedirectResponse {
    return redirect()->route($request->user() === null ? 'login' : 'dashboard');
});

Route::view('/dashboard', 'dashboard')->middleware('auth')->name('dashboard');

Route::middleware('auth')->group(function () {
    Route::get('/productos', [ProductoWebController::class, 'index'])
        ->can('viewAny', Producto::class)->name('web.productos.index');
    Route::post('/productos', [ProductoWebController::class, 'store'])
        ->can('create', Producto::class)->name('web.productos.store');
});

Route::get('/ready', function (): JsonResponse {
    try {
        DB::selectOne('SELECT 1');
    } catch (Throwable) {
        return response()->json(['status' => 'unavailable'], 503);
    }

    return response()->json(['status' => 'ready']);
})->withoutMiddleware('web')->name('health.ready');

require __DIR__.'/auth.php';

if (app()->environment(['local', 'testing']) || config('app.web_panel_enabled')) {
    require __DIR__.'/frontend.php';
}

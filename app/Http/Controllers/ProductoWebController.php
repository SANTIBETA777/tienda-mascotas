<?php

namespace App\Http\Controllers;

use App\Http\Requests\StoreProductoRequest;
use App\Models\Categoria;
use App\Models\Producto;
use App\Services\Inventario;
use Illuminate\Http\RedirectResponse;
use Illuminate\View\View;

class ProductoWebController extends Controller
{
    public function index(): View
    {
        return view('productos.index', [
            'productos' => Producto::query()->with('categoria:id,nombre')->orderByDesc('id')->get(),
            'categorias' => Categoria::query()->orderBy('nombre')->orderBy('id')->get(['id', 'nombre']),
        ]);
    }

    public function store(StoreProductoRequest $request, Inventario $inventario): RedirectResponse
    {
        $inventario->crearProducto($request->validated(), $request->user());

        return redirect()->route('web.productos.index');
    }
}

<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\IndexProductoRequest;
use App\Http\Requests\StoreProductoRequest;
use App\Http\Requests\UpdateProductoRequest;
use App\Http\Requests\UpdateProductoStockRequest;
use App\Http\Resources\ProductoResource;
use App\Models\Producto;
use App\Services\CatalogoProductos;
use App\Services\Inventario;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;
use Illuminate\Http\Response;

class ProductoController extends Controller
{
    public function __construct(private readonly Inventario $inventario) {}

    public function index(IndexProductoRequest $request, CatalogoProductos $catalogo): AnonymousResourceCollection
    {
        return ProductoResource::collection($catalogo->paginar($request));
    }

    public function store(StoreProductoRequest $request): JsonResponse
    {
        $producto = $this->inventario->crearProducto($request->validated(), $request->user());

        return (new ProductoResource($producto->refresh()->load('categoria')))->response()->setStatusCode(201);
    }

    public function show(Producto $producto): ProductoResource
    {
        return new ProductoResource($producto->load('categoria'));
    }

    public function update(UpdateProductoRequest $request, Producto $producto): ProductoResource
    {
        $producto = $this->inventario->guardarProducto($producto->id, $request->validated(), $request->user(), 'Ajuste por edición de producto');

        return new ProductoResource($producto->load('categoria'));
    }

    public function updateStock(UpdateProductoStockRequest $request, Producto $producto): ProductoResource
    {
        $producto = $this->inventario->guardarProducto($producto->id, $request->validated(), $request->user(), 'Ajuste de stock');

        return new ProductoResource($producto->load('categoria'));
    }

    public function destroy(Producto $producto): Response
    {
        $producto->delete();

        return response()->noContent();
    }
}

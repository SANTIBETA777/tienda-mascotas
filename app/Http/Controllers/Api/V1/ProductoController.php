<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\IndexProductoRequest;
use App\Http\Requests\StoreProductoRequest;
use App\Http\Requests\UpdateProductoRequest;
use App\Http\Requests\UpdateProductoStockRequest;
use App\Http\Resources\ProductoResource;
use App\Models\Producto;
use App\Models\User;
use App\Services\Inventario;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Database\QueryException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;
use Illuminate\Http\Response;
use Illuminate\Validation\ValidationException;

class ProductoController extends Controller
{
    public function __construct(private readonly Inventario $inventario) {}

    public function index(IndexProductoRequest $request): AnonymousResourceCollection
    {
        $query = Producto::query()->with('categoria');
        $filters = $request->validated();

        if (isset($filters['categoria_id'])) {
            $query->where('categoria_id', $filters['categoria_id']);
        }

        if (isset($filters['tipo_mascota'])) {
            $query->whereHas('categoria', fn (Builder $categoria) => $categoria
                ->where('tipo_mascota', $filters['tipo_mascota']));
        }

        if (isset($filters['marca'])) {
            $query->where('marca', $filters['marca']);
        }

        $disponible = $request->disponible();

        if ($disponible !== null) {
            $query->where('stock', $disponible ? '>' : '=', 0);
        }

        $productos = $query
            ->orderBy('id')
            ->paginate($request->perPage(), page: (int) $request->validated('page', 1))
            ->appends($request->safe()->except('page'));

        return ProductoResource::collection($productos);
    }

    public function store(StoreProductoRequest $request): JsonResponse
    {
        $producto = $this->save(null, $request->validated(), $request->user(), 'Stock inicial');

        return (new ProductoResource($producto->refresh()->load('categoria')))->response()->setStatusCode(201);
    }

    public function show(Producto $producto): ProductoResource
    {
        return new ProductoResource($producto->load('categoria'));
    }

    public function update(UpdateProductoRequest $request, Producto $producto): ProductoResource
    {
        $producto = $this->save($producto->id, $request->validated(), $request->user(), 'Ajuste por edición de producto');

        return new ProductoResource($producto->load('categoria'));
    }

    public function updateStock(UpdateProductoStockRequest $request, Producto $producto): ProductoResource
    {
        $producto = $this->save($producto->id, $request->validated(), $request->user(), 'Ajuste de stock');

        return new ProductoResource($producto->load('categoria'));
    }

    public function destroy(Producto $producto): Response
    {
        $producto->delete();

        return response()->noContent();
    }

    private function save(?int $id, array $data, User $usuario, string $motivo): Producto
    {
        try {
            return $this->inventario->guardarProducto($id, $data, $usuario, $motivo);
        } catch (QueryException $exception) {
            if ((int) ($exception->errorInfo[1] ?? 0) !== 1452
                || ! str_contains($exception->errorInfo[2] ?? '', 'productos_categoria_id_foreign')) {
                throw $exception;
            }

            throw ValidationException::withMessages([
                'categoria_id' => 'La categoría seleccionada ya no existe.',
            ]);
        }
    }
}

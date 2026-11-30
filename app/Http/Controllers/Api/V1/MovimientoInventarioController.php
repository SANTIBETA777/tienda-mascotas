<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\IndexMovimientoRequest;
use App\Http\Requests\StoreMovimientoRequest;
use App\Http\Requests\UpdateMovimientoRequest;
use App\Http\Resources\MovimientoInventarioResource;
use App\Models\MovimientoInventario;
use App\Services\Inventario;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;
use Illuminate\Http\Response;

class MovimientoInventarioController extends Controller
{
    public function __construct(private readonly Inventario $inventario) {}

    public function index(IndexMovimientoRequest $request): AnonymousResourceCollection
    {
        $filtros = $request->validated();
        $query = MovimientoInventario::query()->with('usuario:id,name');

        if (isset($filtros['producto_id'])) {
            $query->where('producto_id', $filtros['producto_id']);
        }
        if (isset($filtros['tipo'])) {
            $query->where('tipo', $filtros['tipo']);
        }
        if (isset($filtros['desde'])) {
            $query->where('created_at', '>=', $filtros['desde'].' 00:00:00');
        }
        if (isset($filtros['hasta'])) {
            $query->where('created_at', '<=', $filtros['hasta'].' 23:59:59');
        }

        $movimientos = $query->latest()->orderByDesc('id')
            ->paginate($request->perPage(), page: (int) $request->validated('page', 1))
            ->appends($request->safe()->except('page'));

        return MovimientoInventarioResource::collection($movimientos);
    }

    public function store(StoreMovimientoRequest $request): JsonResponse
    {
        $movimiento = $this->inventario->registrar($request->validated(), $request->user());

        return (new MovimientoInventarioResource($movimiento->load('usuario:id,name')))->response()->setStatusCode(201);
    }

    public function show(MovimientoInventario $movimiento): MovimientoInventarioResource
    {
        return new MovimientoInventarioResource($movimiento->load('usuario:id,name'));
    }

    public function update(UpdateMovimientoRequest $request, MovimientoInventario $movimiento): MovimientoInventarioResource
    {
        $movimiento = $this->inventario->editar($movimiento->id, $request->validated());

        return new MovimientoInventarioResource($movimiento->load('usuario:id,name'));
    }

    public function destroy(MovimientoInventario $movimiento): Response
    {
        $this->inventario->eliminar($movimiento->id);

        return response()->noContent();
    }
}

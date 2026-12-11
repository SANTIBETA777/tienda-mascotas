<?php

namespace App\Services;

use App\Http\Requests\IndexProductoRequest;
use App\Models\Producto;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Pagination\LengthAwarePaginator;

class CatalogoProductos
{
    /**
     * @return LengthAwarePaginator<int, Producto>
     */
    public function paginar(IndexProductoRequest $request): LengthAwarePaginator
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

        return $query
            ->orderBy('id')
            ->paginate($request->perPage(), page: (int) $request->validated('page', 1))
            ->appends($request->safe()->except('page'));
    }
}

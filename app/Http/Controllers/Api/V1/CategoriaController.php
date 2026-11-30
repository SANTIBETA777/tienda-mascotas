<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\CatalogoIndexRequest;
use App\Http\Requests\StoreCategoriaRequest;
use App\Http\Requests\UpdateCategoriaRequest;
use App\Http\Resources\CategoriaResource;
use App\Models\Categoria;
use Illuminate\Database\QueryException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;
use Illuminate\Http\Response;

class CategoriaController extends Controller
{
    public function index(CatalogoIndexRequest $request): AnonymousResourceCollection
    {
        $categorias = Categoria::query()
            ->orderBy('id')
            ->paginate($request->perPage())
            ->appends($request->safe()->only(['per_page']));

        return CategoriaResource::collection($categorias);
    }

    public function store(StoreCategoriaRequest $request): JsonResponse
    {
        $categoria = Categoria::create($request->validated());

        return (new CategoriaResource($categoria))->response()->setStatusCode(201);
    }

    public function show(Categoria $categoria): CategoriaResource
    {
        return new CategoriaResource($categoria);
    }

    public function update(UpdateCategoriaRequest $request, Categoria $categoria): CategoriaResource
    {
        $data = $request->validated();

        if ($request->isMethod('put')) {
            $data += ['descripcion' => null];
        }

        $categoria->update($data);

        return new CategoriaResource($categoria);
    }

    public function destroy(Categoria $categoria): Response
    {
        try {
            $categoria->delete();
        } catch (QueryException $exception) {
            if ((int) ($exception->errorInfo[1] ?? 0) !== 1451
                || ! str_contains($exception->errorInfo[2] ?? '', 'productos_categoria_id_foreign')) {
                throw $exception;
            }

            abort(409, 'No se puede eliminar una categoría que contiene productos.');
        }

        return response()->noContent();
    }
}

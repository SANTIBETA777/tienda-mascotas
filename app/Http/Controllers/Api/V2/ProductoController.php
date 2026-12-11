<?php

namespace App\Http\Controllers\Api\V2;

use App\Http\Controllers\Controller;
use App\Http\Requests\IndexProductoRequest;
use App\Http\Resources\ProductoResource;
use App\Http\Resources\V2\ProductoCollection;
use App\Services\CatalogoProductos;
use Dedoc\Scramble\Attributes\Response;

class ProductoController extends Controller
{
    /**
     * Listar y filtrar productos con paginación v2
     *
     * Disponible para administrador y empleado mediante un token Sanctum de POST /api/v1/login.
     * Combina categoría, tipo de mascota, marca y disponibilidad. Los enlaces conservan los filtros.
     * Mantiene los productos de v1 en data y sustituye links y meta por paginacion.
     * Comparte la cuota de 60 consultas por minuto por usuario con las operaciones de catálogo e inventario de v1.
     */
    #[Response(type: 'array{data: list<\\'.ProductoResource::class.'>, paginacion: array{pagina: int, por_pagina: int, ultima_pagina: int, total: int, anterior: string|null, siguiente: string|null}}')]
    public function __invoke(IndexProductoRequest $request, CatalogoProductos $catalogo): ProductoCollection
    {
        return new ProductoCollection($catalogo->paginar($request));
    }
}

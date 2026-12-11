<?php

namespace App\Http\Resources\V2;

use App\Http\Resources\ProductoResource;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\ResourceCollection;

class ProductoCollection extends ResourceCollection
{
    public $collects = ProductoResource::class;

    /**
     * @param  array{current_page: int, per_page: int, last_page: int, total: int, prev_page_url: ?string, next_page_url: ?string}  $paginated
     * @param  array{links: array<string, ?string>, meta: array<string, mixed>}  $default
     * @return array{paginacion: array{pagina: int, por_pagina: int, ultima_pagina: int, total: int, anterior: ?string, siguiente: ?string}}
     */
    public function paginationInformation(Request $request, array $paginated, array $default): array
    {
        return [
            'paginacion' => [
                'pagina' => $paginated['current_page'],
                'por_pagina' => $paginated['per_page'],
                'ultima_pagina' => $paginated['last_page'],
                'total' => $paginated['total'],
                'anterior' => $paginated['prev_page_url'],
                'siguiente' => $paginated['next_page_url'],
            ],
        ];
    }
}

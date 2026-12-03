<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class RecursosMascotasResource extends JsonResource
{
    public function toArray(Request $request): array
    {
        return [
            'dog_ceo' => $this->resource['dog_ceo'],
            'cataas' => $this->resource['cataas'],
        ];
    }
}

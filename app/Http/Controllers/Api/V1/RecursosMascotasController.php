<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Resources\RecursosMascotasResource;
use App\Services\RecursosMascotas;
use Dedoc\Scramble\Attributes\Response;
use Illuminate\Http\JsonResponse;

class RecursosMascotasController extends Controller
{
    #[Response(status: 200, type: 'array{data: array{dog_ceo: list<array{raza: string, subrazas: list<string>}>|null, cataas: array{id: string, url: string, etiquetas: list<string>}|null}, errores: object}')]
    #[Response(status: 503, type: 'array{data: array{dog_ceo: null, cataas: null}, errores: object}')]
    public function __invoke(RecursosMascotas $recursos): JsonResponse
    {
        $data = [
            'dog_ceo' => $recursos->razas(),
            'cataas' => $recursos->gato(),
        ];
        $errores = [];

        foreach ($data as $proveedor => $resultado) {
            if ($resultado === null) {
                $errores[$proveedor] = 'Proveedor temporalmente no disponible.';
            }
        }

        $contenido = ['data' => RecursosMascotasResource::make($data)->resolve(), 'errores' => (object) $errores];

        if (count($errores) === count($data)) {
            return response()->json($contenido, 503);
        }

        return response()->json($contenido);
    }
}

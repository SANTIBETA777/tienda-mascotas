<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Services\RecursosMascotas;
use Illuminate\Http\JsonResponse;

class RecursosMascotasController extends Controller
{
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

        $contenido = ['data' => $data, 'errores' => (object) $errores];

        if (count($errores) === count($data)) {
            return response()->json($contenido, 503);
        }

        return response()->json($contenido);
    }
}

<?php

use Dedoc\Scramble\Http\Middleware\RestrictedDocsAccess;
use Dedoc\Scramble\SecurityDocumentation\MiddlewareAuthSecurityStrategy;

return [
    'api_path' => 'api/v1',
    'info' => [
        'version' => '1.0.0',
        'description' => 'API de la tienda de mascotas. Permite gestionar categorías y productos, '
            .'consultar el catálogo por tipo de mascota, marca y disponibilidad, y fijar existencias. '
            .'Usa el token Bearer de Sanctum para acceder a las operaciones protegidas.',
    ],
    'ui' => [
        'title' => 'API REST - Tienda de Mascotas',
    ],
    'dev_tools' => ['enabled' => false],
    'middleware' => ['web', RestrictedDocsAccess::class],
    'security_strategy' => MiddlewareAuthSecurityStrategy::class,
];

<?php

namespace App\Documentation;

use App\Http\Requests\StoreCategoriaRequest;
use App\Http\Requests\StoreProductoRequest;
use App\Http\Requests\UpdateCategoriaRequest;
use App\Http\Requests\UpdateMovimientoRequest;
use App\Http\Requests\UpdateProductoRequest;
use App\Http\Requests\UpdateProductoStockRequest;
use Dedoc\Scramble\Contracts\DocumentTransformer;
use Dedoc\Scramble\OpenApiContext;
use Dedoc\Scramble\Support\Generator\Combined\AnyOf;
use Dedoc\Scramble\Support\Generator\Header;
use Dedoc\Scramble\Support\Generator\MediaType;
use Dedoc\Scramble\Support\Generator\OpenApi;
use Dedoc\Scramble\Support\Generator\Operation;
use Dedoc\Scramble\Support\Generator\Reference;
use Dedoc\Scramble\Support\Generator\RequestBodyObject;
use Dedoc\Scramble\Support\Generator\Response;
use Dedoc\Scramble\Support\Generator\Schema;
use Dedoc\Scramble\Support\Generator\Tag;
use Dedoc\Scramble\Support\Generator\Types\ArrayType;
use Dedoc\Scramble\Support\Generator\Types\IntegerType;
use Dedoc\Scramble\Support\Generator\Types\NumberType;
use Dedoc\Scramble\Support\Generator\Types\ObjectType;
use Dedoc\Scramble\Support\Generator\Types\StringType;
use Illuminate\Validation\ValidationException;

class TiendaApiDocumentation implements DocumentTransformer
{
    private const GRUPOS = [
        'auth' => 'Autenticación',
        'categorias' => 'Categorías',
        'productos' => 'Productos',
        'movimientos-inventario' => 'Inventario',
        'resumen' => 'Inventario',
        'recursos-mascotas' => 'Recursos externos',
    ];

    private const OPERACIONES = [
        'auth.register' => ['Registrar un empleado', 'Solo administrador. Crea una cuenta de empleado y emite su primer token. Límite de cinco solicitudes por minuto por IP.'],
        'auth.login' => ['Iniciar sesión', 'Verifica las credenciales y emite un token Bearer de 24 horas con el nombre del dispositivo. Las credenciales incorrectas devuelven 422. Límite de cinco solicitudes por minuto por IP.'],
        'auth.me' => ['Consultar mi perfil', 'Devuelve el perfil y el rol del usuario del token. Comparte el límite de 60 solicitudes por minuto por usuario con /user y /logout.'],
        'auth.user' => ['Consultar mi perfil mediante el alias', 'Alias protegido de GET /me. Devuelve el perfil y el rol del usuario.'],
        'auth.logout' => ['Cerrar sesión', 'Revoca exclusivamente el token presentado. Los demás tokens siguen activos. Comparte el límite con /me y /user.'],
        'categorias.index' => ['Listar categorías', 'Devuelve categorías paginadas en orden de identificador.'],
        'categorias.store' => ['Crear una categoría', 'La descripción se puede omitir o enviar como null.'],
        'categorias.show' => ['Consultar una categoría', 'Busca una categoría por su identificador.'],
        'categorias.update' => ['Reemplazar una categoría', 'PUT exige nombre y tipo de mascota. Si se omite la descripción, se guarda null.'],
        'categorias.patch' => ['Actualizar parte de una categoría', 'PATCH conserva los campos omitidos. Enviar descripcion como null la borra.'],
        'categorias.destroy' => ['Eliminar una categoría', 'Si la categoría tiene productos, la operación devuelve 409 y conserva los registros.'],
        'productos.index' => ['Listar y filtrar productos', 'Combina los filtros enviados con AND. Marca y tipo de mascota usan igualdad según la colación MySQL. Los enlaces conservan los filtros.'],
        'productos.store' => ['Crear un producto', 'La categoría debe existir. Si se omite el stock, empieza en cero. Si es positivo, se registra como entrada inicial.'],
        'productos.show' => ['Consultar un producto', 'Devuelve el producto y su categoría. El precio se devuelve como cadena decimal de dos posiciones.'],
        'productos.update' => ['Reemplazar un producto', 'PUT exige nombre, marca, precio, stock y categoría. Si cambia el stock, se registra la diferencia.'],
        'productos.patch' => ['Actualizar parte de un producto', 'PATCH cambia solo los campos enviados. Si cambia el stock, se registra la diferencia.'],
        'productos.destroy' => ['Eliminar un producto', 'Elimina el producto y responde sin cuerpo.'],
        'productos.stock.update' => ['Fijar las existencias', 'Envía únicamente stock en JSON como entero de 0 a 4294967295. La cantidad es absoluta y se registra solo la diferencia. Repetirla no duplica el movimiento.'],
        'movimientos-inventario.index' => ['Listar movimientos', 'Administrador y empleado. Lista paginada con filtros combinables por producto, tipo y fecha de registro.'],
        'movimientos-inventario.store' => ['Registrar un movimiento', 'Administrador y empleado. Una entrada aumenta el stock y una salida lo disminuye. El responsable es el usuario del token.'],
        'movimientos-inventario.show' => ['Consultar un movimiento', 'Administrador y empleado. Devuelve el movimiento y su responsable. Si el producto se eliminó, conserva su nombre y devuelve producto_id nulo.'],
        'movimientos-inventario.update' => ['Reemplazar un movimiento', 'Solo administrador. Revierte el efecto anterior y aplica el nuevo dentro de una transacción.'],
        'movimientos-inventario.patch' => ['Editar parte de un movimiento', 'Solo administrador. Conserva los campos omitidos y recalcula el stock según la diferencia.'],
        'movimientos-inventario.destroy' => ['Eliminar un movimiento', 'Solo administrador. Revierte el efecto si el producto existe y responde sin cuerpo. Rechaza la operación si el stock resultante no es válido.'],
        'resumen.index' => ['Consultar el resumen', 'Administrador y empleado. Cuenta categorías, productos y movimientos. El valor del inventario es la suma exacta de precio por stock, como cadena decimal.'],
        'recursos-mascotas.index' => ['Consultar recursos públicos de mascotas', 'Administrador y empleado. Límite de 30 solicitudes por minuto por usuario. Dog CEO devuelve razas y subrazas. CATAAS devuelve metadatos y la URL de una imagen. La caché dura 60 minutos para Dog CEO y 5 para CATAAS. Si falla un proveedor, su recurso es null y el otro se devuelve con 200. Si fallan ambos, responde 503.'],
    ];

    private const CATEGORIA = [
        'nombre' => 'Alimento',
        'descripcion' => 'Alimentos y premios.',
        'tipo_mascota' => 'Perro',
    ];

    private const PRODUCTO = [
        'nombre' => 'Alimento seco',
        'marca' => 'Purina',
        'precio' => '123.40',
        'stock' => 8,
        'categoria_id' => 1,
    ];

    private const MOVIMIENTO = ['producto_id' => 42, 'tipo' => 'entrada', 'cantidad' => 3, 'motivo' => 'Recepción de mercancía'];

    private const FECHAS = [
        'created_at' => '2026-11-29T14:00:00.000000Z',
        'updated_at' => '2026-11-29T14:00:00.000000Z',
    ];

    public function handle(OpenApi $document, OpenApiContext $context): void
    {
        $document->tags = [
            new Tag(self::GRUPOS['auth'], 'Registro, inicio y cierre de sesión, y perfil del usuario.'),
            new Tag(self::GRUPOS['categorias'], 'Gestión de las categorías del catálogo.'),
            new Tag(self::GRUPOS['productos'], 'Catálogo, filtros y actualización de existencias.'),
            new Tag(self::GRUPOS['resumen'], 'Movimientos de entrada y salida e indicadores de existencias.'),
            new Tag(self::GRUPOS['recursos-mascotas'], 'Datos de Dog CEO y recursos visuales de CATAAS.'),
        ];

        $this->refinarEsquemas($document);

        foreach ($document->paths as $path) {
            if (isset($path->operations['put']) && ! isset($path->operations['patch'])) {
                $put = $path->operations['put'];
                $patchId = match ($put->operationId) {
                    'categorias.update' => 'categorias.patch',
                    'productos.update' => 'productos.patch',
                    'movimientos-inventario.update' => 'movimientos-inventario.patch',
                    default => null,
                };

                if ($patchId !== null) {
                    $patch = (clone $put)->setMethod('patch')->setOperationId($patchId);
                    $patch->responses = array_map(fn ($response) => clone $response, $put->responses);
                    $path->addOperation($patch);
                }
            }

            foreach ($path->operations as $operation) {
                $id = $operation->operationId;

                if (! isset(self::OPERACIONES[$id])) {
                    continue;
                }

                [$summary, $description] = self::OPERACIONES[$id];
                $description .= match ($id) {
                    'categorias.store', 'categorias.update', 'categorias.patch', 'categorias.destroy',
                    'productos.store', 'productos.update', 'productos.patch', 'productos.destroy' => ' Solo administrador.',
                    'categorias.index', 'categorias.show', 'productos.index', 'productos.show', 'productos.stock.update' => ' Disponible para administrador y empleado.',
                    default => '',
                };
                $operation->setTags([self::GRUPOS[strtok($id, '.')]])
                    ->summary($summary)
                    ->description($description);

                $this->documentarParametros($operation);
                $this->documentarSolicitud($document, $operation);

                if ($id === 'movimientos-inventario.destroy') {
                    $operation->addResponse(new Reference('responses', '\\'.ValidationException::class, $document->components));
                }
                if (in_array($id, ['movimientos-inventario.update', 'movimientos-inventario.patch'], true)) {
                    $conflict = (new ObjectType)
                        ->addProperty('message', (new StringType)->examples(['El producto se eliminó y el movimiento es histórico.']))
                        ->setRequired(['message']);
                    $operation->addResponse(Response::make(409)->setContent('application/json', Schema::fromType($conflict)));
                }

                $this->documentarRespuesta($document, $operation, $path->path);

                if ($id === 'recursos-mascotas.index') {
                    $this->documentarRecursosExternos($operation);
                }
            }
        }
    }

    private function refinarEsquemas(OpenApi $document): void
    {
        $components = $document->components;

        foreach ([StoreCategoriaRequest::class, UpdateCategoriaRequest::class] as $name) {
            $components->getSchema($name)->type->getProperty('descripcion')
                ->setDescription('Texto opcional de hasta 65 535 bytes UTF-8.');
        }

        foreach ([StoreProductoRequest::class, UpdateProductoRequest::class] as $name) {
            $type = $components->getSchema($name)->type;
            $inferred = $type->getProperty('precio');
            $numeric = new class extends NumberType
            {
                public function serializeAs31(): mixed
                {
                    return [...parent::serializeAs31(), 'multipleOf' => 0.01];
                }
            };
            $union = new AnyOf;
            $union->setItems([
                $numeric->setMin($inferred->min)->setMax($inferred->max),
                (new StringType)->pattern('^[+]?(?:0*[0-9]{1,10}(?:\.[0-9]{0,2})?|\.[0-9]{1,2})$'),
            ]);
            $type->addProperty('precio', $union->setDescription(
                'Importe de 0 a 9999999999.99 con hasta dos decimales. Acepta número o cadena decimal.',
            ));
            $type->getProperty('categoria_id')->setDescription('Identificador de una categoría existente.');
        }

        $components->getSchema(StoreProductoRequest::class)->type->getProperty('stock')->default(0);
        $components->getSchema('User')->type->getProperty('email')->format('email');
        $components->getSchema('User')->type->addProperty('role', (new StringType)->enum(['administrador', 'empleado']));
        $components->getSchema('User')->type->addRequired(['role']);
        $components->getSchema('ProductoResource')->type->getProperty('precio')
            ->pattern('^[0-9]{1,10}\.[0-9]{2}$')
            ->setDescription('Cadena decimal de dos posiciones para conservar la precisión.')
            ->examples(['123.40']);

        $movimiento = $components->getSchema('MovimientoInventarioResource')->type;
        $movimiento->getProperty('tipo')->enum(['entrada', 'salida']);
        $movimiento->getProperty('cantidad')->setMin(1)->setMax(4294967295);
        $movimiento->addRequired(['usuario']);

        foreach (['CategoriaResource', 'ProductoResource', 'MovimientoInventarioResource'] as $name) {
            $resource = $components->getSchema($name)->type;
            $resource->getProperty('created_at')->format('date-time');
            $resource->getProperty('updated_at')->format('date-time');
        }

        $stock = $components->getSchema(UpdateProductoStockRequest::class)->type;
        $closed = new class extends ObjectType
        {
            public function serializeAs31(): mixed
            {
                return [...parent::serializeAs31(), 'additionalProperties' => false];
            }
        };
        $components->addSchema(UpdateProductoStockRequest::class, Schema::fromType(
            $closed->addProperty('stock', $stock->getProperty('stock'))->setRequired(['stock']),
        ));

        foreach ($components->responses as $name => $response) {
            if (! $response instanceof Response) {
                continue;
            }

            $details = match (class_basename($name)) {
                'ValidationException' => [
                    'Datos inválidos. El objeto errors contiene los mensajes por campo.',
                    ['message' => 'The field is required.', 'errors' => ['campo' => ['The field is required.']]],
                ],
                'AuthenticationException' => ['Se requiere un token Bearer válido.', ['message' => 'Unauthenticated.']],
                'AuthorizationException' => ['El usuario autenticado carece del permiso necesario.', ['message' => 'This action is unauthorized.']],
                'ModelNotFoundException' => ['El registro solicitado no existe.', ['message' => 'Not Found']],
                default => null,
            };

            if ($details !== null) {
                [$description, $example] = $details;
                $response->setDescription($description)
                    ->addContent('application/json', $response->getMediaType('application/json')->setExample($example));
            }
        }
    }

    private function documentarParametros(Operation $operation): void
    {
        $defaultPerPage = min(config('catalogo.paginacion.por_defecto'), config('catalogo.paginacion.maximo'));
        $details = [
            'page' => ['Página solicitada, desde 1.', 1, 1],
            'per_page' => ['Cantidad de registros por página.', $defaultPerPage, $defaultPerPage],
            'tipo_mascota' => ['Tipo de mascota de la categoría. Coincidencia exacta según la colación MySQL.', 'perro', null],
            'marca' => ['Marca del producto. Coincidencia exacta según la colación MySQL.', 'Purina', null],
            'categoria_id' => ['Identificador de la categoría del producto.', 1, null],
            'disponible' => ['true o 1 selecciona stock mayor que cero. false o 0 selecciona agotados. Si se omite, incluye ambos estados.', 'true', null],
            'categoria' => ['Identificador de la categoría.', 1, null],
            'producto' => ['Identificador del producto.', 42, null],
            'producto_id' => ['Identificador del producto asociado.', 42, null],
            'movimiento' => ['Identificador del movimiento de inventario.', 12, null],
            'tipo' => ['Tipo de movimiento.', 'entrada', null],
            'desde' => ['Primer día incluido, con formato AAAA-MM-DD.', '2026-11-01', null],
            'hasta' => ['Último día incluido, con formato AAAA-MM-DD.', '2026-11-29', null],
        ];

        foreach ($operation->parameters as $parameter) {
            if (! isset($details[$parameter->name])) {
                continue;
            }

            [$description, $example, $default] = $details[$parameter->name];
            $parameter->description($description)->example($example);

            if ($default !== null) {
                $parameter->schema->type->default($default);
            }
        }
    }

    private function documentarSolicitud(OpenApi $document, Operation $operation): void
    {
        $login = ['email' => 'cliente@example.test', 'password' => '<tu-contraseña>'];
        $example = match ($operation->operationId) {
            'auth.register' => ['name' => 'Cliente de ejemplo', ...$login, 'password_confirmation' => '<tu-contraseña>'],
            'auth.login' => [...$login, 'device_name' => 'Móvil de ejemplo'],
            'categorias.store', 'categorias.update' => self::CATEGORIA,
            'categorias.patch' => ['descripcion' => null],
            'productos.store', 'productos.update' => self::PRODUCTO,
            'productos.patch' => ['precio' => '123.40'],
            'productos.stock.update' => ['stock' => 8],
            'movimientos-inventario.store', 'movimientos-inventario.update' => self::MOVIMIENTO,
            'movimientos-inventario.patch' => ['cantidad' => 3],
            default => null,
        };

        if ($example === null) {
            return;
        }

        $schema = match ($operation->operationId) {
            'auth.register', 'auth.login' => $this->esquemaCredenciales($operation->operationId === 'auth.register'),
            'categorias.patch' => $this->esquemaParcial($document, UpdateCategoriaRequest::class),
            'productos.patch' => $this->esquemaParcial($document, UpdateProductoRequest::class),
            'movimientos-inventario.patch' => $this->esquemaParcial($document, UpdateMovimientoRequest::class),
            default => $operation->requestBodyObject->getContent('application/json')->schema,
        };

        $operation->addRequestBodyObject(RequestBodyObject::make()->required($operation->method !== 'patch'
            || $operation->operationId === 'productos.stock.update')
            ->addContent('application/json', new MediaType(schema: $schema, example: $example)));
    }

    private function esquemaCredenciales(bool $registration): Schema
    {
        $password = (new StringType)->format('password')
            ->setDescription('Hasta 72 bytes UTF-8 y sin bytes nulos.');
        $fields = ['email', 'password'];
        $type = (new ObjectType)
            ->addProperty('email', (new StringType)->format('email')->setMax(191))
            ->addProperty('password', $password);

        if ($registration) {
            $password->setMin(8);
            $type->addProperty('name', (new StringType)->setMax(255));
            $type->addProperty('password_confirmation', (new StringType)->format('password')->setDescription('Debe ser igual a password.'));
            $fields = ['name', ...$fields, 'password_confirmation'];
            $type->getProperty('email')->setDescription('Correo que todavía no está registrado.');
        } else {
            $type->addProperty('device_name', (new StringType)->setMax(255)->setDescription('Nombre del dispositivo asociado al token.'));
            $fields[] = 'device_name';
        }

        return Schema::fromType($type->setRequired($fields));
    }

    private function esquemaParcial(OpenApi $document, string $schemaName): Schema
    {
        $type = $document->components->getSchema($schemaName)->type;

        return Schema::fromType($type->clone()->setRequired([]));
    }

    private function documentarRespuesta(OpenApi $document, Operation $operation, string $path): void
    {
        $categoria = ['id' => 1, ...self::CATEGORIA, ...self::FECHAS];
        $producto = ['id' => 42, ...self::PRODUCTO, 'categoria' => $categoria, ...self::FECHAS];
        $registeredUser = ['id' => 7, 'name' => 'Cliente de ejemplo', 'email' => 'cliente@example.test', 'role' => 'empleado', ...self::FECHAS];
        $user = [...$registeredUser, 'email_verified_at' => null];
        $movimiento = [
            'id' => 12, ...self::MOVIMIENTO, 'producto_nombre' => $producto['nombre'],
            'usuario_id' => $user['id'], 'usuario' => ['id' => $user['id'], 'name' => $user['name']],
            ...self::FECHAS,
        ];
        $example = match ($operation->operationId) {
            'auth.register' => ['user' => $registeredUser, 'access_token' => '<token-emitido>', 'token_type' => 'Bearer'],
            'auth.login' => ['user' => $user, 'access_token' => '<token-emitido>', 'token_type' => 'Bearer'],
            'auth.me', 'auth.user' => $user,
            'categorias.index' => $this->pagina($categoria, $document, $path),
            'productos.index' => $this->pagina($producto, $document, $path),
            'categorias.patch' => ['data' => array_replace($categoria, ['descripcion' => null])],
            'categorias.store', 'categorias.show', 'categorias.update' => ['data' => $categoria],
            'productos.store', 'productos.show', 'productos.update', 'productos.patch', 'productos.stock.update' => ['data' => $producto],
            'movimientos-inventario.index' => $this->pagina($movimiento, $document, $path),
            'movimientos-inventario.store', 'movimientos-inventario.show',
            'movimientos-inventario.update', 'movimientos-inventario.patch' => ['data' => $movimiento],
            'resumen.index' => ['data' => [
                'total_categorias' => 1, 'total_productos' => 1, 'productos_disponibles' => 1,
                'productos_agotados' => 0, 'total_unidades' => 8, 'valor_total_inventario' => '987.20',
                'total_movimientos_entrada' => 1, 'total_movimientos_salida' => 0,
            ]],
            default => null,
        };
        $description = [
            200 => 'Operación exitosa.',
            201 => 'Registro creado.',
            204 => 'Operación exitosa sin cuerpo.',
            401 => 'Se requiere un token Bearer válido.',
            403 => 'El usuario autenticado carece del permiso necesario.',
            409 => $operation->operationId === 'categorias.destroy'
                ? 'La categoría contiene productos y no se puede eliminar.'
                : 'El producto del movimiento fue eliminado.',
            429 => 'Se superó el límite de solicitudes. Reintenta cuando termine la ventana.',
        ];

        foreach ($operation->responses as $response) {
            if (! $response instanceof Response) {
                continue;
            }

            $code = (int) $response->code;
            $response->setDescription($description[$code] ?? $response->description);

            if ($code === 429) {
                $response->addHeader('Retry-After', new Header(
                    description: 'Segundos que faltan para poder reintentar.',
                    schema: Schema::fromType((new IntegerType)->setMin(0)),
                    example: 30,
                ));
            }

            if ($example === null || ! in_array($code, [200, 201], true)) {
                continue;
            }

            $media = $response->getMediaType('application/json');
            $type = $media->schema instanceof Schema ? $media->schema->type : null;

            if ($operation->operationId === 'auth.login') {
                $type->addProperty('user', $document->components->getSchemaReference('User'));
            }
            if ($operation->operationId === 'auth.register') {
                $userType = $document->components->getSchema('User')->type->clone();
                unset($userType->properties['email_verified_at']);
                $userType->setRequired(array_values(array_diff($userType->required, ['email_verified_at'])));
                $type->addProperty('user', $userType);
            }
            if (in_array($operation->operationId, ['categorias.index', 'productos.index', 'movimientos-inventario.index'], true)) {
                $type->getProperty('meta')->getProperty('links')->items
                    ->addProperty('page', (new IntegerType)->nullable(true));
            }
            if ($operation->operationId === 'resumen.index') {
                $type->getProperty('data')->getProperty('valor_total_inventario')
                    ->pattern('^[0-9]+\.[0-9]{2}$');
            }

            $response->addContent('application/json', $media->setExample($example));
        }
    }

    private function documentarRecursosExternos(Operation $operation): void
    {
        $raza = (new ObjectType)
            ->addProperty('raza', new StringType)
            ->addProperty('subrazas', (new ArrayType)->setItems(new StringType))
            ->setRequired(['raza', 'subrazas']);
        $gato = (new ObjectType)
            ->addProperty('id', new StringType)
            ->addProperty('url', (new StringType)->format('uri'))
            ->addProperty('etiquetas', (new ArrayType)->setItems(new StringType))
            ->setRequired(['id', 'url', 'etiquetas'])
            ->nullable(true);
        $data = (new ObjectType)
            ->addProperty('dog_ceo', (new ArrayType)->setItems($raza)->nullable(true))
            ->addProperty('cataas', $gato)
            ->setRequired(['dog_ceo', 'cataas']);
        $errores = (new ObjectType)->addProperty('dog_ceo', new StringType)->addProperty('cataas', new StringType);
        $schema = Schema::fromType((new ObjectType)
            ->addProperty('data', $data)->addProperty('errores', $errores)->setRequired(['data', 'errores']));

        $operation->responses = array_values(array_filter($operation->responses, fn ($response): bool => ! $response instanceof Response || ! in_array((int) $response->code, [200, 503], true)));

        $operation->addResponse(Response::make(200)->setDescription('Al menos un proveedor disponible.')
            ->addContent('application/json', new MediaType(schema: $schema, example: [
                'data' => [
                    'dog_ceo' => [['raza' => 'bulldog', 'subrazas' => ['boston', 'english', 'french']]],
                    'cataas' => ['id' => '7cxyM6cXHhhegkt5', 'url' => 'https://cataas.com/cat/7cxyM6cXHhhegkt5', 'etiquetas' => ['sleep']],
                ],
                'errores' => (object) [],
            ])));
        $operation->addResponse(Response::make(503)->setDescription('Ambos proveedores están temporalmente fuera de servicio.')
            ->addContent('application/json', new MediaType(schema: $schema, example: [
                'data' => ['dog_ceo' => null, 'cataas' => null],
                'errores' => [
                    'dog_ceo' => 'Proveedor temporalmente no disponible.',
                    'cataas' => 'Proveedor temporalmente no disponible.',
                ],
            ])));
    }

    private function pagina(array $item, OpenApi $document, string $path): array
    {
        $url = rtrim($document->servers[0]->url, '/').'/'.ltrim($path, '/');

        return [
            'data' => [$item],
            'links' => ['first' => $url.'?page=1', 'last' => $url.'?page=1', 'prev' => null, 'next' => null],
            'meta' => [
                'current_page' => 1,
                'from' => 1,
                'last_page' => 1,
                'links' => [
                    ['url' => null, 'label' => 'Previous', 'page' => null, 'active' => false],
                    ['url' => $url.'?page=1', 'label' => '1', 'page' => 1, 'active' => true],
                    ['url' => null, 'label' => 'Next', 'page' => null, 'active' => false],
                ],
                'path' => $url,
                'per_page' => min(config('catalogo.paginacion.por_defecto'), config('catalogo.paginacion.maximo')),
                'to' => 1,
                'total' => 1,
            ],
        ];
    }
}

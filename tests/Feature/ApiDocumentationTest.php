<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Tests\TestCase;

class ApiDocumentationTest extends TestCase
{
    use DatabaseTransactions;

    public function test_documentation_view_loads_in_the_local_environment(): void
    {
        $this->app->instance('env', 'local');

        $this->get('/docs/api')
            ->assertOk()
            ->assertSee('API REST - Tienda de Mascotas');
        $this->get('/docs/api/v2')
            ->assertOk()
            ->assertSee('API REST v2 - Tienda de Mascotas');
    }

    public function test_production_guests_cannot_view_the_documentation_or_specification(): void
    {
        $this->app->instance('env', 'production');

        $this->get('/docs/api')->assertForbidden();
        $this->getJson('/docs/api.json')->assertForbidden();
        $this->get('/docs/api/v2')->assertForbidden();
        $this->getJson('/docs/api/v2.json')->assertForbidden();
    }

    public function test_only_administrators_can_use_breeze_sessions_to_view_docs_in_production(): void
    {
        $this->app->instance('env', 'production');

        $this->actingAs(User::factory()->create(), 'web');
        $this->get('/docs/api')->assertForbidden();
        $this->getJson('/docs/api.json')->assertForbidden();
        $this->get('/docs/api/v2')->assertForbidden();
        $this->getJson('/docs/api/v2.json')->assertForbidden();

        $this->actingAs(User::factory()->administrator()->create(), 'web');
        $this->get('/docs/api')->assertOk();
        $this->getJson('/docs/api.json')->assertOk();
        $this->get('/docs/api/v2')->assertOk();
        $this->getJson('/docs/api/v2.json')->assertOk();
    }

    public function test_v2_openapi_only_documents_the_new_catalog_contract(): void
    {
        $v1 = $this->specification();
        $v2 = $this->getJson('/docs/api/v2.json')->assertOk()->json();

        $this->assertMatchesRegularExpression('/^3\.1\.\d+$/', $v2['openapi']);
        $this->assertSame('2.0.0', $v2['info']['version']);
        $this->assertStringEndsWith('/api/v2', $v2['servers'][0]['url']);
        $this->assertSame(['/productos'], array_keys($v2['paths']));
        $this->assertSame(['get'], array_keys($v2['paths']['/productos']));
        $operation = $v2['paths']['/productos']['get'];
        $this->assertNotEmpty($operation['summary']);
        $this->assertStringContainsString('/api/v1/login', $operation['description']);

        $scheme = array_key_first($v2['components']['securitySchemes']);
        $this->assertSame('bearer', $v2['components']['securitySchemes'][$scheme]['scheme']);
        $this->assertSame([[$scheme => []]], $operation['security'] ?? $v2['security']);
        $this->assertEqualsCanonicalizing([200, 401, 403, 422, 429], array_keys($operation['responses']));
        $this->assertEqualsCanonicalizing(
            ['categoria_id', 'tipo_mascota', 'marca', 'disponible', 'page', 'per_page'],
            array_column($operation['parameters'], 'name'),
        );

        $schema = $this->resolve($v2, $operation['responses'][200]['content']['application/json']['schema']);
        $this->assertEqualsCanonicalizing(['data', 'paginacion'], array_keys($schema['properties']));
        $this->assertEqualsCanonicalizing(
            ['pagina', 'por_pagina', 'ultima_pagina', 'total', 'anterior', 'siguiente'],
            array_keys($schema['properties']['paginacion']['properties']),
        );
        $item = $this->resolve($v2, $schema['properties']['data']['items']);
        $this->assertEqualsCanonicalizing(
            array_keys($v1['components']['schemas']['ProductoResource']['properties']),
            array_keys($item['properties']),
        );
        $this->assertSame('string', $item['properties']['precio']['type']);

        array_walk_recursive($v2, function (mixed $value, string|int $key) use ($v2): void {
            if ($key === '$ref') {
                $this->assertNotEmpty($this->resolve($v2, ['$ref' => $value]));
            }
        });
    }

    public function test_openapi_matches_the_explicit_api_routes_and_security(): void
    {
        $spec = $this->specification();

        $this->assertMatchesRegularExpression('/^3\.1\.\d+$/', $spec['openapi']);
        $this->assertSame('API REST - Tienda de Mascotas', $spec['info']['title']);
        $this->assertSame('1.0.0', $spec['info']['version']);
        $this->assertStringEndsWith('/api/v1', $spec['servers'][0]['url']);
        $this->assertSame(['Autenticación', 'Categorías', 'Productos', 'Inventario', 'Recursos externos'], array_column($spec['tags'], 'name'));

        $scheme = array_key_first($spec['components']['securitySchemes']);
        $this->assertSame('http', $spec['components']['securitySchemes'][$scheme]['type']);
        $this->assertSame('bearer', $spec['components']['securitySchemes'][$scheme]['scheme']);
        $this->assertSame([[$scheme => []]], $spec['security']);

        $runtime = [];
        foreach ($this->app['router']->getRoutes() as $route) {
            if (! str_starts_with($route->uri(), 'api/v1/')) {
                continue;
            }

            foreach (array_diff($route->methods(), ['HEAD']) as $method) {
                $runtime[$method.' '.substr($route->uri(), strlen('api/v1'))] = in_array('auth:sanctum', $route->gatherMiddleware(), true);
            }
        }

        $documented = [];
        $operationIds = [];
        foreach ($spec['paths'] as $path => $methods) {
            preg_match_all('/\{([^}]+)\}/', $path, $segments);

            foreach ($methods as $method => $operation) {
                $documented[strtoupper($method).' '.$path] = ($operation['security'] ?? $spec['security']) !== [];
                $operationIds[] = $operation['operationId'];
                $this->assertNotEmpty($operation['summary']);
                $this->assertNotEmpty($operation['description']);
                $this->assertNotEmpty($operation['responses']);

                $parameters = array_filter($operation['parameters'] ?? [], fn (array $param): bool => $param['in'] === 'path');
                $this->assertSame($segments[1], array_values(array_column($parameters, 'name')));
                foreach ($parameters as $parameter) {
                    $this->assertTrue($parameter['required']);
                }
            }
        }

        ksort($runtime);
        ksort($documented);
        $this->assertCount(26, $documented);
        $this->assertSame($runtime, $documented);
        $this->assertSame(['POST /login'], array_keys(array_filter($documented, fn (bool $protected): bool => ! $protected)));
        $this->assertCount(26, array_unique($operationIds));

        array_walk_recursive($spec, function (mixed $value, string|int $key) use ($spec): void {
            if ($key === '$ref') {
                $this->assertNotEmpty($this->resolve($spec, ['$ref' => $value]));
            }
        });
    }

    public function test_specification_describes_validation_pagination_and_all_response_codes(): void
    {
        $spec = $this->specification();
        $paths = $spec['paths'];

        $codes = [
            '/register' => ['post' => [201, 401, 403, 422, 429]],
            '/login' => ['post' => [200, 422, 429]],
            '/me' => ['get' => [200, 401, 429]],
            '/user' => ['get' => [200, 401, 429]],
            '/logout' => ['post' => [204, 401, 429]],
            '/categorias' => ['get' => [200, 401, 403, 422, 429], 'post' => [201, 401, 403, 422, 429]],
            '/categorias/{categoria}' => ['get' => [200, 401, 403, 404, 429], 'put' => [200, 401, 403, 404, 422, 429], 'patch' => [200, 401, 403, 404, 422, 429], 'delete' => [204, 401, 403, 404, 409, 429]],
            '/productos' => ['get' => [200, 401, 403, 422, 429], 'post' => [201, 401, 403, 422, 429]],
            '/productos/{producto}' => ['get' => [200, 401, 403, 404, 429], 'put' => [200, 401, 403, 404, 422, 429], 'patch' => [200, 401, 403, 404, 422, 429], 'delete' => [204, 401, 403, 404, 429]],
            '/productos/{producto}/stock' => ['patch' => [200, 401, 403, 404, 422, 429]],
            '/movimientos-inventario' => ['get' => [200, 401, 403, 422, 429], 'post' => [201, 401, 403, 422, 429]],
            '/movimientos-inventario/{movimiento}' => [
                'get' => [200, 401, 403, 404, 429], 'put' => [200, 401, 403, 404, 409, 422, 429],
                'patch' => [200, 401, 403, 404, 409, 422, 429], 'delete' => [204, 401, 403, 404, 422, 429],
            ],
            '/resumen' => ['get' => [200, 401, 429]],
            '/recursos-mascotas' => ['get' => [200, 401, 429, 503]],
        ];
        foreach ($codes as $path => $operations) {
            foreach ($operations as $method => $expected) {
                $responses = $paths[$path][$method]['responses'];
                $this->assertEqualsCanonicalizing($expected, array_keys($responses));
                foreach ($responses as $code => $response) {
                    $response = $this->resolve($spec, $response);
                    $this->assertNotEmpty($response['description']);
                    if ($code === 204) {
                        $this->assertArrayNotHasKey('content', $response);
                    }
                    if (in_array($code, [200, 201], true)) {
                        $this->assertArrayHasKey('example', $response['content']['application/json']);
                    }
                }
            }
        }

        $this->assertEqualsCanonicalizing(['name', 'email', 'password', 'password_confirmation'], $this->body($spec, '/register', 'post')['required']);
        $this->assertSame(['email', 'password', 'device_name'], $this->body($spec, '/login', 'post')['required']);
        $this->assertSame(['administrador', 'empleado'], $spec['components']['schemas']['User']['properties']['role']['enum']);
        $movimiento = $this->body($spec, '/movimientos-inventario', 'post');
        $this->assertSame(['producto_id', 'tipo', 'cantidad', 'motivo'], $movimiento['required']);
        $this->assertArrayNotHasKey('usuario_id', $movimiento['properties']);
        $this->assertArrayNotHasKey('required', $this->body($spec, '/movimientos-inventario/{movimiento}', 'patch'));
        $this->assertSame('string', $paths['/resumen']['get']['responses'][200]['content']['application/json']['schema']['properties']['data']['properties']['valor_total_inventario']['type']);
        $this->assertSame(['nombre', 'tipo_mascota'], $this->body($spec, '/categorias/{categoria}', 'put')['required']);
        $this->assertSame(['nombre', 'marca', 'precio', 'stock', 'categoria_id'], $this->body($spec, '/productos/{producto}', 'put')['required']);
        $this->assertArrayNotHasKey('required', $this->body($spec, '/categorias/{categoria}', 'patch'));
        $this->assertArrayNotHasKey('required', $this->body($spec, '/productos/{producto}', 'patch'));

        $stock = $this->body($spec, '/productos/{producto}/stock', 'patch');
        $this->assertFalse($stock['additionalProperties']);
        $this->assertSame(['stock'], $stock['required']);
        $this->assertSame(['stock'], array_keys($stock['properties']));
        $this->assertSame(0, $stock['properties']['stock']['minimum']);
        $this->assertSame(4294967295, $stock['properties']['stock']['maximum']);

        $filters = array_column($paths['/productos']['get']['parameters'], null, 'name');
        $this->assertSame(['true', 'false', '1', '0'], $filters['disponible']['schema']['enum']);
        $this->assertSame(100, $filters['marca']['schema']['maxLength']);
        $this->assertSame(100, $filters['tipo_mascota']['schema']['maxLength']);
        $this->assertSame(15, $filters['per_page']['schema']['default']);
        $this->assertSame(100, $filters['per_page']['schema']['maximum']);

        $login = $paths['/login']['post']['responses'][200]['content']['application/json']['schema'];
        $this->assertSame('#/components/schemas/User', $login['properties']['user']['$ref']);
        $this->assertArrayNotHasKey('password', $spec['components']['schemas']['User']['properties']);
    }

    public function test_price_schema_matches_the_real_product_response(): void
    {
        $spec = $this->specification();
        $price = $spec['components']['schemas']['ProductoResource']['properties']['precio'];
        $this->assertSame('string', $price['type']);

        $categoria = Categoria::create(['nombre' => 'Alimentos', 'tipo_mascota' => 'Perro']);
        $producto = Producto::create([
            'nombre' => 'Alimento seco',
            'marca' => 'Purina',
            'precio' => '123.40',
            'categoria_id' => $categoria->id,
        ]);
        $token = User::factory()->create()->createToken('documentacion');

        $response = $this->withToken($token->plainTextToken)->getJson('/api/v1/productos/'.$producto->id)
            ->assertOk()
            ->assertJsonPath('data.precio', '123.40');

        $this->assertMatchesRegularExpression('~'.$price['pattern'].'~', $response->json('data.precio'));
        $this->assertTrue(in_array('123.40', $price['examples'], true));
    }

    public function test_registration_schema_matches_the_real_user_representation(): void
    {
        $spec = $this->specification();
        $schema = $spec['paths']['/register']['post']['responses'][201]['content']['application/json']['schema'];
        $password = 'fixture-for-docs';
        $token = User::factory()->administrator()->create()->createToken('documentacion');
        $user = $this->withToken($token->plainTextToken)->postJson('/api/v1/register', [
            'name' => 'Cliente de ejemplo',
            'email' => 'documentacion@example.test',
            'password' => $password,
            'password_confirmation' => $password,
        ])->assertCreated()->json('user');

        $this->assertEqualsCanonicalizing($schema['properties']['user']['required'], array_keys($user));
        $this->assertSame(User::EMPLOYEE, $user['role']);
    }

    private function specification(): array
    {
        $this->app->instance('env', 'local');

        return $this->getJson('/docs/api.json')->assertOk()->assertHeader('Content-Type', 'application/json')->json();
    }

    private function body(array $spec, string $path, string $method): array
    {
        return $this->resolve($spec, $spec['paths'][$path][$method]['requestBody']['content']['application/json']['schema']);
    }

    private function resolve(array $spec, array $value): array
    {
        if (! isset($value['$ref'])) {
            return $value;
        }

        $this->assertStringStartsWith('#/', $value['$ref']);
        $target = $spec;
        foreach (explode('/', substr($value['$ref'], 2)) as $part) {
            $part = str_replace(['~1', '~0'], ['/', '~'], $part);
            $this->assertArrayHasKey($part, $target);
            $target = $target[$part];
        }

        return $target;
    }
}

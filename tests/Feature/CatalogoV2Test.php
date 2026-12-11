<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Facades\Gate;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\TestCase;

class CatalogoV2Test extends TestCase
{
    use DatabaseTransactions;

    public function test_v2_rejects_missing_invalid_and_unauthorized_credentials(): void
    {
        $this->getJson('/api/v2/productos')->assertUnauthorized();
        $this->withToken('token-invalido')->getJson('/api/v2/productos')->assertUnauthorized();

        Gate::before(fn (User $user, string $ability): ?bool => $ability === 'viewAny' ? false : null);
        $token = User::factory()->create()->createToken('catalogo-v2')->plainTextToken;
        $this->withToken($token)->getJson('/api/v2/productos')->assertForbidden();
    }

    public static function roles(): array
    {
        return [
            'administrador' => [User::ADMINISTRATOR],
            'empleado' => [User::EMPLOYEE],
        ];
    }

    #[DataProvider('roles')]
    public function test_both_roles_get_the_same_filtered_products_as_v1_with_the_new_pagination(string $role): void
    {
        $user = User::factory()->create(['role' => $role]);
        $this->withToken($user->createToken('catalogo-v2')->plainTextToken);

        $perros = Categoria::create(['nombre' => 'Alimentos v2', 'tipo_mascota' => 'Perro']);
        $gatos = Categoria::create(['nombre' => 'Alimentos felinos v2', 'tipo_mascota' => 'Gato']);
        $primero = $this->crearProducto($perros, 'Primero');
        $segundo = $this->crearProducto($perros, 'Segundo');
        $agotado = $this->crearProducto($perros, 'Agotado', stock: 0);
        $this->crearProducto($perros, 'Otra marca', marca: 'Otra');
        $this->crearProducto($gatos, 'Otra categoría');

        $filtros = [
            'categoria_id' => (string) $perros->id,
            'tipo_mascota' => 'Perro',
            'marca' => 'Purina-V2',
            'disponible' => '1',
            'per_page' => '1',
        ];
        $query = '?'.http_build_query($filtros);
        $v1 = $this->getJson('/api/v1/productos'.$query)->assertOk()->json();
        $v2 = $this->getJson('/api/v2/productos'.$query)->assertOk()
            ->assertExactJsonStructure(['data' => ['*' => [
                'id', 'nombre', 'marca', 'precio', 'stock', 'categoria_id', 'categoria', 'created_at', 'updated_at',
            ]], 'paginacion' => ['pagina', 'por_pagina', 'ultima_pagina', 'total', 'anterior', 'siguiente']])
            ->assertJsonPath('data.0.id', $primero->id)
            ->assertJsonPath('data.0.precio', '1200.50')
            ->assertJsonPath('paginacion.pagina', 1)
            ->assertJsonPath('paginacion.por_pagina', 1)
            ->assertJsonPath('paginacion.ultima_pagina', 2)
            ->assertJsonPath('paginacion.total', 2)
            ->assertJsonPath('paginacion.anterior', null)
            ->json();

        $this->assertSame(['data', 'links', 'meta'], array_keys($v1));
        $this->assertSame($v1['data'], $v2['data']);
        $this->assertSame('/api/v2/productos', parse_url($v2['paginacion']['siguiente'], PHP_URL_PATH));
        parse_str(parse_url($v2['paginacion']['siguiente'], PHP_URL_QUERY), $enlace);
        $this->assertEquals([...$filtros, 'page' => '2'], $enlace);

        $this->getJson($v2['paginacion']['siguiente'])->assertOk()
            ->assertJsonPath('data.0.id', $segundo->id)
            ->assertJsonPath('paginacion.pagina', 2)
            ->assertJsonPath('paginacion.siguiente', null);

        $filtros['disponible'] = 'false';
        $this->getJson('/api/v2/productos?'.http_build_query($filtros))->assertOk()
            ->assertJsonPath('data.0.id', $agotado->id)
            ->assertJsonPath('paginacion.total', 1);
    }

    public function test_v2_reuses_validation_and_returns_an_empty_collection(): void
    {
        $token = User::factory()->create()->createToken('catalogo-v2')->plainTextToken;
        $this->withToken($token);

        $this->getJson('/api/v2/productos?disponible=quizas&categoria_id=0&page=0&per_page=0')
            ->assertUnprocessable()
            ->assertJsonValidationErrors(['disponible', 'categoria_id', 'page', 'per_page']);

        $this->getJson('/api/v2/productos?marca=catalogo-v2-sin-resultados')->assertOk()
            ->assertJsonPath('data', [])
            ->assertJsonPath('paginacion.total', 0);
    }

    public function test_v2_shares_the_v1_catalog_rate_limit(): void
    {
        $token = User::factory()->create()->createToken('catalogo-v2')->plainTextToken;
        $this->withToken($token);
        $this->freezeTime();

        for ($index = 0; $index < 59; $index++) {
            $this->getJson('/api/v1/productos')->assertOk();
        }

        $this->getJson('/api/v2/productos')->assertOk()->assertHeader('X-RateLimit-Remaining', '0');
        $this->getJson('/api/v2/productos')->assertTooManyRequests()->assertHeader('Retry-After');
        $this->getJson('/api/v1/productos')->assertTooManyRequests();
    }

    private function crearProducto(Categoria $categoria, string $nombre, int $stock = 3, string $marca = 'Purina-V2'): Producto
    {
        return Producto::create([
            'nombre' => $nombre,
            'marca' => $marca,
            'precio' => '1200.50',
            'stock' => $stock,
            'categoria_id' => $categoria->id,
        ]);
    }
}

<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Arr;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class ProductoOperacionesTest extends TestCase
{
    use DatabaseTransactions;

    private const PRODUCTOS = '/api/v1/productos';

    public function test_filters_by_exact_pet_type_using_the_mysql_collation(): void
    {
        $this->autenticar();
        $perro = $this->producto($this->categoria('Perro'));
        $this->producto($this->categoria('Perro grande'));
        $this->producto($this->categoria('Gato'));

        $this->assertProductos(['tipo_mascota' => 'perro'], $perro);
    }

    public function test_filters_by_exact_brand_using_the_mysql_collation(): void
    {
        $this->autenticar();
        $categoria = $this->categoria('Perro');
        $purina = $this->producto($categoria, 'Purina');
        $this->producto($categoria, 'Purina Pro');
        $zero = $this->producto($categoria, '0');

        $this->assertProductos(['marca' => 'purina'], $purina);
        $this->assertProductos(['marca' => '0'], $zero);
    }

    public function test_filters_available_products(): void
    {
        $this->autenticar();
        $categoria = $this->categoria('Perro');
        $first = $this->producto($categoria, stock: 1);
        $this->producto($categoria, stock: 0);
        $second = $this->producto($categoria, stock: 2);

        $this->assertProductos(['disponible' => 'true'], $first, $second);
    }

    public function test_filters_out_of_stock_products(): void
    {
        $this->autenticar();
        $categoria = $this->categoria('Perro');
        $first = $this->producto($categoria, stock: 0);
        $this->producto($categoria, stock: 1);
        $second = $this->producto($categoria, stock: 0);

        $this->assertProductos(['disponible' => 'false'], $first, $second);
    }

    public function test_combines_all_product_filters(): void
    {
        $this->autenticar();
        $perro = $this->categoria('Perro');
        $gato = $this->categoria('Gato');
        $matching = $this->producto($perro);
        $this->producto($perro, stock: 0);
        $this->producto($perro, 'Otra marca');
        $this->producto($gato);

        $this->assertProductos([
            'tipo_mascota' => 'perro',
            'marca' => 'Purina',
            'disponible' => 'true',
        ], $matching);
    }

    public function test_filters_without_matches_return_an_empty_page(): void
    {
        $this->autenticar();
        $this->producto($this->categoria('Perro'));

        $this->getJson($this->listUrl(['marca' => 'Otra marca']))
            ->assertOk()
            ->assertJsonPath('data', [])
            ->assertJsonPath('meta.total', 0);
    }

    public function test_rejects_invalid_filter_and_pagination_parameters(): void
    {
        $this->autenticar();

        foreach ([
            ['tipo_mascota', str_repeat('p', 101)],
            ['tipo_mascota', ['Perro']],
            ['marca', str_repeat('m', 101)],
            ['marca', ''],
            ['disponible', 'yes'],
            ['disponible', '2'],
            ['disponible', ['true']],
            ['page', '0'],
            ['per_page', '101'],
        ] as [$field, $value]) {
            $this->getJson($this->listUrl([$field => $value]))
                ->assertUnprocessable()
                ->assertJsonValidationErrors($field);
        }
    }

    public function test_distinguishes_boolean_url_forms_from_an_absent_filter(): void
    {
        $this->autenticar();
        $categoria = $this->categoria('Perro');
        $available = $this->producto($categoria, stock: 3);
        $soldOut = $this->producto($categoria, stock: 0);

        foreach (['true', '1'] as $value) {
            $this->assertProductos(['disponible' => $value], $available);
        }
        foreach (['false', '0'] as $value) {
            $this->assertProductos(['disponible' => $value], $soldOut);
        }
        $this->assertProductos([], $available, $soldOut);
    }

    public function test_filtered_pagination_links_keep_all_filters_including_zero(): void
    {
        $this->autenticar();
        $categoria = $this->categoria('Perro');
        $first = $this->producto($categoria, stock: 0);
        $second = $this->producto($categoria, stock: 0);
        $third = $this->producto($categoria, stock: 0);
        $this->producto($categoria, stock: 1);
        $this->producto($this->categoria('Gato'), stock: 0);

        $filters = [
            'tipo_mascota' => 'perro',
            'marca' => 'Purina',
            'disponible' => '0',
            'per_page' => '2',
        ];
        $response = $this->getJson($this->listUrl([...$filters, 'page' => 1]))
            ->assertOk()
            ->assertJsonPath('meta.total', 3)
            ->assertJsonPath('meta.per_page', 2)
            ->assertJsonPath('meta.current_page', 1)
            ->assertJsonCount(2, 'data')
            ->assertJsonPath('data.0.id', $first->id)
            ->assertJsonPath('data.1.id', $second->id);

        $next = $response->json('links.next');
        $this->assertIsString($next);
        parse_str((string) parse_url($next, PHP_URL_QUERY), $params);
        $this->assertEquals([...$filters, 'page' => '2'], $params);

        $this->getJson($next)
            ->assertOk()
            ->assertJsonPath('meta.current_page', 2)
            ->assertJsonPath('meta.total', 3)
            ->assertJsonCount(1, 'data')
            ->assertJsonPath('data.0.id', $third->id);
    }

    public function test_filtered_products_eager_load_categories_in_a_single_query(): void
    {
        $this->autenticar();
        $this->producto($this->categoria('Perro'));
        $this->producto($this->categoria('Perro'));

        DB::enableQueryLog();

        try {
            $this->getJson($this->listUrl(['tipo_mascota' => 'perro']))
                ->assertOk()
                ->assertJsonCount(2, 'data')
                ->assertJsonPath('data.0.categoria.tipo_mascota', 'Perro')
                ->assertJsonPath('data.1.categoria.tipo_mascota', 'Perro');

            $queries = array_filter(DB::getQueryLog(), fn (array $entry): bool => str_starts_with(
                $entry['query'],
                'select * from `categorias`',
            ));
            $this->assertCount(1, $queries);
        } finally {
            DB::disableQueryLog();
            DB::flushQueryLog();
        }
    }

    public function test_stock_update_returns_product_resource_and_accepts_the_column_maximum(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));

        $this->patchJson($this->stockUrl($producto), ['stock' => 4294967295])
            ->assertOk()
            ->assertJsonPath('data.id', $producto->id)
            ->assertJsonPath('data.stock', 4294967295)
            ->assertJsonPath('data.precio', '123.40')
            ->assertJsonPath('data.categoria.id', $producto->categoria_id);

        $this->assertSame(4294967295, $producto->fresh()->stock);
    }

    public function test_stock_can_be_set_to_zero(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));

        $this->patchJson($this->stockUrl($producto), ['stock' => 0])
            ->assertOk()
            ->assertJsonPath('data.stock', 0);

        $this->assertSame(0, $producto->fresh()->stock);
    }

    public function test_rejects_stock_values_outside_the_integer_column_contract(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));

        foreach ([-1, 1.5, 4294967296, null, true, '12'] as $stock) {
            $this->patchJson($this->stockUrl($producto), ['stock' => $stock])
                ->assertUnprocessable()
                ->assertJsonValidationErrors('stock');
        }

        $this->patchJson($this->stockUrl($producto))
            ->assertUnprocessable()
            ->assertJsonValidationErrors('stock');
        $this->assertSame(5, $producto->fresh()->stock);
    }

    public function test_stock_update_requires_the_quantity_in_the_json_body(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));
        $uri = $this->stockUrl($producto);

        $this->patchJson($uri.'?stock=12')
            ->assertUnprocessable()
            ->assertJsonValidationErrors('stock');
        $this->patch($uri, ['stock' => 12], ['Accept' => 'application/json'])
            ->assertUnprocessable()
            ->assertJsonValidationErrors('stock');

        $this->assertSame(5, $producto->fresh()->stock);
    }

    public function test_stock_update_for_an_unknown_product_returns_not_found(): void
    {
        $this->autenticar();

        $this->patchJson(self::PRODUCTOS.'/'.PHP_INT_MAX.'/stock', ['stock' => 12])
            ->assertNotFound();
    }

    public function test_stock_update_rejects_additional_fields_and_does_not_write(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));
        $original = $producto->fresh()->getAttributes();

        $this->patchJson($this->stockUrl($producto), [
            'stock' => 12,
            'nombre' => 'Cambio no permitido',
            'precio' => '0.01',
            'otro' => null,
        ])
            ->assertUnprocessable()
            ->assertJsonValidationErrors(['nombre', 'precio', 'otro']);

        $this->assertSame($original, $producto->fresh()->getAttributes());
    }

    public function test_stock_update_preserves_the_other_product_attributes(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));
        $original = Arr::except($producto->fresh()->getAttributes(), ['stock', 'updated_at']);

        $this->patchJson($this->stockUrl($producto), ['stock' => 12])->assertOk();

        $stored = $producto->fresh();
        $this->assertSame(12, $stored->stock);
        $this->assertSame($original, Arr::except($stored->getAttributes(), ['stock', 'updated_at']));
    }

    public function test_repeating_a_stock_request_does_not_increment_the_quantity(): void
    {
        $this->autenticar();
        $producto = $this->producto($this->categoria('Perro'));

        for ($attempt = 0; $attempt < 2; $attempt++) {
            $this->patchJson($this->stockUrl($producto), ['stock' => 12])
                ->assertOk()
                ->assertJsonPath('data.stock', 12);
        }

        $this->assertSame(12, $producto->fresh()->stock);
    }

    public function test_filtered_list_and_stock_update_require_authentication(): void
    {
        $producto = $this->producto($this->categoria('Perro'));

        $this->getJson($this->listUrl(['tipo_mascota' => 'perro']))->assertUnauthorized();
        $this->patchJson($this->stockUrl($producto), ['stock' => 12])->assertUnauthorized();

        $this->assertSame(5, $producto->fresh()->stock);
    }

    private function autenticar(): void
    {
        $token = User::factory()->create()->createToken('operaciones-producto');
        $this->withToken($token->plainTextToken);
    }

    private function categoria(string $tipoMascota): Categoria
    {
        return Categoria::create(['nombre' => 'Alimentos', 'tipo_mascota' => $tipoMascota]);
    }

    private function producto(Categoria $categoria, string $marca = 'Purina', int $stock = 5): Producto
    {
        return $categoria->productos()->create([
            'nombre' => 'Alimento seco',
            'marca' => $marca,
            'precio' => '123.40',
            'stock' => $stock,
        ]);
    }

    private function listUrl(array $filters): string
    {
        return self::PRODUCTOS.($filters === [] ? '' : '?'.http_build_query($filters));
    }

    private function stockUrl(Producto $producto): string
    {
        return self::PRODUCTOS.'/'.$producto->id.'/stock';
    }

    private function assertProductos(array $filters, Producto ...$expected): void
    {
        $response = $this->getJson($this->listUrl($filters))->assertOk();

        $this->assertSame(
            array_map(fn (Producto $producto): int => $producto->id, $expected),
            array_column($response->json('data'), 'id'),
        );
    }
}

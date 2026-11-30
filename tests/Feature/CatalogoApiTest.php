<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class CatalogoApiTest extends TestCase
{
    use DatabaseTransactions;

    private const CATEGORIAS = '/api/v1/categorias';

    private const PRODUCTOS = '/api/v1/productos';

    private const CATEGORIA_FIELDS = ['id', 'nombre', 'descripcion', 'tipo_mascota', 'created_at', 'updated_at'];

    private const PRODUCTO_FIELDS = [
        'id', 'nombre', 'marca', 'precio', 'stock', 'categoria_id',
        'categoria' => self::CATEGORIA_FIELDS,
        'created_at', 'updated_at',
    ];

    public function test_category_crud_returns_a_consistent_resource(): void
    {
        $this->autenticar();

        $created = $this->postJson(self::CATEGORIAS, $this->categoriaData())
            ->assertCreated()
            ->assertExactJsonStructure(['data' => self::CATEGORIA_FIELDS])
            ->assertJsonPath('data.descripcion', 'Alimentos y premios.');
        $id = $created->json('data.id');
        $uri = self::CATEGORIAS.'/'.$id;

        $this->getJson($uri)->assertOk()->assertExactJson($created->json());
        $this->putJson($uri, ['nombre' => 'Accesorios', 'tipo_mascota' => 'Gato'])
            ->assertOk()
            ->assertExactJsonStructure(['data' => self::CATEGORIA_FIELDS])
            ->assertJsonPath('data.nombre', 'Accesorios')
            ->assertJsonPath('data.tipo_mascota', 'Gato')
            ->assertJsonPath('data.descripcion', null);

        $this->deleteJson($uri)->assertNoContent();
        $this->getJson($uri)->assertNotFound();
        $this->assertDatabaseMissing('categorias', ['id' => $id]);
    }

    public function test_product_crud_preserves_price_precision_and_returns_the_category(): void
    {
        $this->autenticar();
        $firstCategory = Categoria::create($this->categoriaData());
        $secondCategory = Categoria::create($this->categoriaData(['nombre' => 'Accesorios']));

        $created = $this->postJson(self::PRODUCTOS, $this->productoData($firstCategory))
            ->assertCreated()
            ->assertExactJsonStructure(['data' => self::PRODUCTO_FIELDS])
            ->assertJsonPath('data.precio', '123.40')
            ->assertJsonPath('data.stock', 0)
            ->assertJsonPath('data.categoria.id', $firstCategory->id);
        $id = $created->json('data.id');
        $uri = self::PRODUCTOS.'/'.$id;

        $this->getJson($uri)->assertOk()->assertExactJson($created->json());
        $this->putJson($uri, $this->productoData($secondCategory, [
            'nombre' => 'Juguete',
            'marca' => 'Otra marca',
            'precio' => '33.10',
            'stock' => 7,
        ]))
            ->assertOk()
            ->assertExactJsonStructure(['data' => self::PRODUCTO_FIELDS])
            ->assertJsonPath('data.nombre', 'Juguete')
            ->assertJsonPath('data.marca', 'Otra marca')
            ->assertJsonPath('data.precio', '33.10')
            ->assertJsonPath('data.stock', 7)
            ->assertJsonPath('data.categoria_id', $secondCategory->id)
            ->assertJsonPath('data.categoria.id', $secondCategory->id);

        $this->deleteJson($uri)->assertNoContent();
        $this->getJson($uri)->assertNotFound();
        $this->assertDatabaseMissing('productos', ['id' => $id]);
    }

    public function test_category_rejects_missing_or_oversized_fields(): void
    {
        $this->autenticar();

        $this->postJson(self::CATEGORIAS)
            ->assertUnprocessable()
            ->assertJsonValidationErrors(['nombre', 'tipo_mascota']);
        $this->postJson(self::CATEGORIAS, [
            'nombre' => str_repeat('n', 151),
            'tipo_mascota' => str_repeat('t', 101),
            'descripcion' => str_repeat("\u{1F415}", 16384),
        ])->assertUnprocessable()->assertJsonValidationErrors(['nombre', 'tipo_mascota', 'descripcion']);

        $this->assertDatabaseCount('categorias', 0);
    }

    public function test_category_put_is_complete_and_patch_changes_only_the_supplied_fields(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        $uri = self::CATEGORIAS.'/'.$categoria->id;

        $this->putJson($uri, ['nombre' => 'Cambio'])
            ->assertUnprocessable()
            ->assertJsonValidationErrors('tipo_mascota');
        $this->patchJson($uri, ['nombre' => 'Cambio'])
            ->assertOk()
            ->assertJsonPath('data.nombre', 'Cambio')
            ->assertJsonPath('data.descripcion', $categoria->descripcion)
            ->assertJsonPath('data.tipo_mascota', $categoria->tipo_mascota);
        $this->patchJson($uri, ['descripcion' => null])
            ->assertOk()
            ->assertJsonPath('data.descripcion', null);
        $this->patchJson($uri, ['nombre' => null])
            ->assertUnprocessable()
            ->assertJsonValidationErrors('nombre');
    }

    public function test_product_rejects_missing_or_oversized_fields(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());

        $this->postJson(self::PRODUCTOS)
            ->assertUnprocessable()
            ->assertJsonValidationErrors(['nombre', 'marca', 'precio', 'categoria_id']);
        $this->postJson(self::PRODUCTOS, $this->productoData($categoria, [
            'nombre' => str_repeat('n', 151),
            'marca' => str_repeat('m', 101),
        ]))->assertUnprocessable()->assertJsonValidationErrors(['nombre', 'marca']);

        $this->assertDatabaseCount('productos', 0);
    }

    public function test_product_put_is_complete_and_patch_changes_only_the_supplied_fields(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        $producto = Producto::create($this->productoData($categoria, ['stock' => 10]));
        $uri = self::PRODUCTOS.'/'.$producto->id;

        $this->putJson($uri, $this->productoData($categoria))
            ->assertUnprocessable()
            ->assertJsonValidationErrors('stock');
        $this->putJson($uri, ['nombre' => 'Cambio'])
            ->assertUnprocessable()
            ->assertJsonValidationErrors(['marca', 'precio', 'stock', 'categoria_id']);
        $this->patchJson($uri, ['stock' => 0])
            ->assertOk()
            ->assertJsonPath('data.stock', 0)
            ->assertJsonPath('data.precio', '123.40')
            ->assertJsonPath('data.nombre', $producto->nombre)
            ->assertJsonPath('data.marca', $producto->marca)
            ->assertJsonPath('data.categoria_id', $categoria->id);
        $this->patchJson($uri, ['stock' => null])
            ->assertUnprocessable()
            ->assertJsonValidationErrors('stock');
    }

    public function test_product_validates_price_and_stock_against_the_column_limits(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        $producto = Producto::create($this->productoData($categoria));

        foreach ([
            ['precio', '-0.01'], ['precio', '10000000000.00'], ['precio', '1.001'],
            ['stock', -1], ['stock', 4294967296], ['stock', 1.5], ['stock', true],
        ] as [$field, $value]) {
            $this->postJson(self::PRODUCTOS, $this->productoData($categoria, [$field => $value]))
                ->assertUnprocessable()
                ->assertJsonValidationErrors($field);
            $this->patchJson(self::PRODUCTOS.'/'.$producto->id, [$field => $value])
                ->assertUnprocessable()
                ->assertJsonValidationErrors($field);
        }

        $this->postJson(self::PRODUCTOS, $this->productoData($categoria, [
            'precio' => '9999999999.99',
            'stock' => 4294967295,
        ]))
            ->assertCreated()
            ->assertJsonPath('data.precio', '9999999999.99')
            ->assertJsonPath('data.stock', 4294967295);
    }

    public function test_product_requires_an_existing_category_on_create_and_update(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        $producto = Producto::create($this->productoData($categoria));

        $this->postJson(self::PRODUCTOS, $this->productoData($categoria, ['categoria_id' => PHP_INT_MAX]))
            ->assertUnprocessable()
            ->assertJsonValidationErrors('categoria_id');
        $this->patchJson(self::PRODUCTOS.'/'.$producto->id, ['categoria_id' => PHP_INT_MAX])
            ->assertUnprocessable()
            ->assertJsonValidationErrors('categoria_id');
    }

    public function test_missing_and_malformed_resource_ids_return_not_found(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        $producto = Producto::create($this->productoData($categoria));

        foreach ([self::CATEGORIAS => $categoria->id, self::PRODUCTOS => $producto->id] as $endpoint => $id) {
            $uri = $endpoint.'/'.PHP_INT_MAX;
            $this->getJson($uri)->assertNotFound();
            $this->putJson($uri)->assertNotFound();
            $this->patchJson($uri)->assertNotFound();
            $this->deleteJson($uri)->assertNotFound();
            $this->getJson($endpoint.'/'.$id.'abc')->assertNotFound();
        }
    }

    public function test_category_with_products_cannot_be_deleted(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        $producto = Producto::create($this->productoData($categoria));

        $this->deleteJson(self::CATEGORIAS.'/'.$categoria->id)
            ->assertConflict()
            ->assertJsonPath('message', 'No se puede eliminar una categoría que contiene productos.');

        $this->assertModelExists($categoria);
        $this->assertModelExists($producto);
    }

    public function test_delete_conflicts_if_a_product_appears_during_deletion(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        Categoria::deleting(function (Categoria $deleting) {
            Producto::create($this->productoData($deleting));
        });

        $this->deleteJson(self::CATEGORIAS.'/'.$categoria->id)->assertConflict();

        $this->assertModelExists($categoria);
        $this->assertDatabaseHas('productos', ['categoria_id' => $categoria->id]);
    }

    public function test_product_returns_validation_error_if_category_disappears_after_validation(): void
    {
        $this->autenticar();
        $categoria = Categoria::create($this->categoriaData());
        Producto::creating(function (Producto $producto) {
            Categoria::whereKey($producto->categoria_id)->delete();
        });

        $this->postJson(self::PRODUCTOS, $this->productoData($categoria))
            ->assertUnprocessable()
            ->assertJsonValidationErrors('categoria_id');

        $this->assertDatabaseCount('productos', 0);
    }

    public function test_every_catalog_endpoint_requires_authentication(): void
    {
        foreach ([self::CATEGORIAS, self::PRODUCTOS] as $endpoint) {
            $this->getJson($endpoint)->assertUnauthorized();
            $this->postJson($endpoint)->assertUnauthorized();
            $this->getJson($endpoint.'/1')->assertUnauthorized();
            $this->putJson($endpoint.'/1')->assertUnauthorized();
            $this->patchJson($endpoint.'/1')->assertUnauthorized();
            $this->deleteJson($endpoint.'/1')->assertUnauthorized();
        }
    }

    public function test_both_lists_paginate_and_honor_the_configured_limit(): void
    {
        $this->autenticar();
        $categories = [];
        $products = [];

        for ($index = 1; $index <= 16; $index++) {
            $categoria = Categoria::create($this->categoriaData(['nombre' => 'Categoría '.$index]));
            $categories[] = $categoria->id;
            $products[] = Producto::create($this->productoData($categoria))->id;
        }

        foreach ([self::CATEGORIAS => $categories, self::PRODUCTOS => $products] as $endpoint => $ids) {
            $this->getJson($endpoint)
                ->assertOk()
                ->assertJsonStructure(['data', 'links' => ['first', 'last', 'prev', 'next'], 'meta' => ['current_page', 'per_page', 'total']])
                ->assertJsonCount(15, 'data')
                ->assertJsonPath('meta.per_page', 15)
                ->assertJsonPath('meta.total', 16)
                ->assertJsonPath('data.0.id', $ids[0]);
            $this->getJson($endpoint.'?page=2&per_page=5')
                ->assertOk()
                ->assertJsonCount(5, 'data')
                ->assertJsonPath('meta.current_page', 2)
                ->assertJsonPath('meta.per_page', 5)
                ->assertJsonPath('data.0.id', $ids[5]);
            $this->getJson($endpoint.'?per_page=100')->assertOk()->assertJsonCount(16, 'data');
            $this->getJson($endpoint.'?per_page=101')->assertUnprocessable()->assertJsonValidationErrors('per_page');
            $this->getJson($endpoint.'?page=0')->assertUnprocessable()->assertJsonValidationErrors('page');
        }

        config(['catalogo.paginacion.maximo' => 3]);
        $this->getJson(self::PRODUCTOS)->assertOk()->assertJsonPath('meta.per_page', 3);
        $this->getJson(self::PRODUCTOS.'?per_page=4')->assertUnprocessable()->assertJsonValidationErrors('per_page');
    }

    public function test_product_list_loads_categories_in_one_query(): void
    {
        $this->autenticar();

        for ($index = 1; $index <= 3; $index++) {
            $categoria = Categoria::create($this->categoriaData(['nombre' => 'Categoría '.$index]));
            Producto::create($this->productoData($categoria));
        }

        DB::enableQueryLog();

        try {
            $this->getJson(self::PRODUCTOS)
                ->assertOk()
                ->assertJsonCount(3, 'data')
                ->assertJsonStructure(['data' => ['*' => self::PRODUCTO_FIELDS]])
                ->assertJsonPath('data.0.categoria.nombre', 'Categoría 1')
                ->assertJsonPath('data.2.categoria.nombre', 'Categoría 3');

            $categoryQueries = array_filter(
                DB::getQueryLog(),
                fn (array $entry): bool => str_contains($entry['query'], 'from `categorias`'),
            );
            $this->assertCount(1, $categoryQueries);
        } finally {
            DB::disableQueryLog();
            DB::flushQueryLog();
        }
    }

    private function autenticar(): void
    {
        $token = User::factory()->administrator()->create()->createToken('catalogo');
        $this->withToken($token->plainTextToken);
    }

    private function categoriaData(array $changes = []): array
    {
        return [
            'nombre' => 'Alimentos',
            'descripcion' => 'Alimentos y premios.',
            'tipo_mascota' => 'Perro',
            ...$changes,
        ];
    }

    private function productoData(Categoria $categoria, array $changes = []): array
    {
        return [
            'nombre' => 'Alimento seco',
            'marca' => 'Marca de prueba',
            'precio' => '123.40',
            'categoria_id' => $categoria->id,
            ...$changes,
        ];
    }
}

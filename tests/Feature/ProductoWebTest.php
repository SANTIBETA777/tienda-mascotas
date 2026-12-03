<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\MovimientoInventario;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Tests\TestCase;

class ProductoWebTest extends TestCase
{
    use DatabaseTransactions;

    public function test_guests_are_redirected_to_breeze(): void
    {
        $this->get('/productos')->assertRedirectToRoute('login');
        $this->post('/productos')->assertRedirectToRoute('login');
    }

    public function test_employee_can_list_products_but_cannot_create_them(): void
    {
        $categoria = $this->categoria();
        $producto = Producto::create($this->datos($categoria, 'Producto visible'));
        $this->actingAs(User::factory()->create(), 'web');

        $this->get('/dashboard')->assertOk()->assertSee(route('web.productos.index'));
        $this->get('/productos')->assertOk()
            ->assertSeeHtml('id="producto-'.$producto->id.'"')
            ->assertDontSee('Crear producto');
        $this->post('/productos', $this->datos($categoria, 'Alta sin permiso'))->assertForbidden();

        $this->assertDatabaseMissing('productos', ['nombre' => 'Alta sin permiso']);
    }

    public function test_product_created_on_the_web_is_visible_by_the_same_id_through_the_api(): void
    {
        $administrador = User::factory()->administrator()->create();
        $lectorApi = User::factory()->create();
        $categoria = $this->categoria();
        $this->actingAs($administrador, 'web');
        $this->get('/productos')->assertOk()
            ->assertSee('Crear producto')
            ->assertSeeHtml('name="_token"')
            ->assertSeeHtml('value="'.$categoria->id.'"');

        $this->post('/productos', [
            ...$this->datos($categoria),
            'categoria_id' => (string) $categoria->id,
            'stock' => '007',
        ])->assertRedirectToRoute('web.productos.index');

        $producto = Producto::where('nombre', 'Alimento de sincronización')->sole();
        $this->app->make('auth')->forgetGuards();
        $this->withToken($lectorApi->createToken('lector-sincronizacion')->plainTextToken)
            ->getJson('/api/v1/productos/'.$producto->id)
            ->assertOk()
            ->assertJsonPath('data.id', $producto->id)
            ->assertJsonPath('data.nombre', 'Alimento de sincronización')
            ->assertJsonPath('data.precio', '123.40')
            ->assertJsonPath('data.stock', 7)
            ->assertJsonPath('data.categoria.id', $categoria->id);

        $movimiento = $producto->movimientos()->sole();
        $this->assertSame(MovimientoInventario::ENTRADA, $movimiento->tipo);
        $this->assertSame(7, $movimiento->cantidad);
        $this->assertSame('Stock inicial', $movimiento->motivo);
        $this->assertSame($administrador->id, $movimiento->usuario_id);
    }

    public function test_product_created_through_the_api_is_visible_by_the_same_id_on_the_web(): void
    {
        $administrador = User::factory()->administrator()->create();
        $empleado = User::factory()->create();
        $categoria = $this->categoria();
        $nombre = 'Producto <especial> desde la API';

        $response = $this->withToken($administrador->createToken('alta-sincronizacion')->plainTextToken)
            ->postJson('/api/v1/productos', $this->datos($categoria, $nombre))
            ->assertCreated();

        $this->flushHeaders();
        $this->app->make('auth')->forgetGuards();
        $this->actingAs($empleado, 'web')->get('/productos')
            ->assertOk()
            ->assertSeeHtml('id="producto-'.$response->json('data.id').'"')
            ->assertSee($nombre)
            ->assertDontSeeHtml($nombre)
            ->assertSee('123.40')
            ->assertSee($categoria->nombre);
    }

    public function test_web_creation_accepts_zero_stock_without_an_initial_movement(): void
    {
        $this->actingAs(User::factory()->administrator()->create(), 'web');
        $categoria = $this->categoria();

        $this->post('/productos', [
            ...$this->datos($categoria),
            'categoria_id' => (string) $categoria->id,
            'stock' => '0',
        ])->assertRedirectToRoute('web.productos.index');

        $producto = Producto::where('nombre', 'Alimento de sincronización')->sole();
        $this->assertSame(0, $producto->stock);
        $this->assertFalse($producto->movimientos()->exists());
    }

    public function test_web_creation_rejects_invalid_fields_and_an_unknown_category(): void
    {
        $this->actingAs(User::factory()->administrator()->create(), 'web');
        $categoria = $this->categoria();

        $this->from('/productos')->post('/productos', [
            ...$this->datos($categoria, 'Alta inválida'),
            'marca' => '',
            'precio' => '123.456',
            'stock' => '1e2',
            'categoria_id' => (string) PHP_INT_MAX,
        ])->assertRedirectToRoute('web.productos.index')
            ->assertSessionHasErrors(['marca', 'precio', 'stock', 'categoria_id']);

        $this->assertDatabaseMissing('productos', ['nombre' => 'Alta inválida']);
        $this->assertDatabaseMissing('movimientos_inventario', ['producto_nombre' => 'Alta inválida']);
    }

    public function test_web_creation_returns_a_validation_error_if_the_category_disappears_after_validation(): void
    {
        $this->actingAs(User::factory()->administrator()->create(), 'web');
        $categoria = $this->categoria();
        Producto::creating(function (Producto $producto): void {
            Categoria::whereKey($producto->categoria_id)->delete();
        });

        $this->from('/productos')->post('/productos', [
            ...$this->datos($categoria, 'Alta con carrera de categoría'),
            'categoria_id' => (string) $categoria->id,
            'stock' => '7',
        ])->assertRedirectToRoute('web.productos.index')
            ->assertSessionHasErrors(['categoria_id' => 'La categoría seleccionada ya no existe.']);

        $this->assertModelExists($categoria);
        $this->assertDatabaseMissing('productos', ['nombre' => 'Alta con carrera de categoría']);
        $this->assertDatabaseMissing('movimientos_inventario', ['producto_nombre' => 'Alta con carrera de categoría']);
    }

    public function test_api_and_web_json_keep_strict_integer_validation(): void
    {
        $administrador = User::factory()->administrator()->create();
        $categoria = $this->categoria();
        $datos = [
            ...$this->datos($categoria, 'Alta con tipos incorrectos'),
            'categoria_id' => (string) $categoria->id,
            'stock' => '7',
        ];

        $this->withToken($administrador->createToken('tipos-estrictos')->plainTextToken)
            ->postJson('/api/v1/productos', $datos)
            ->assertUnprocessable()->assertJsonValidationErrors(['stock', 'categoria_id']);

        $this->flushHeaders();
        $this->app->make('auth')->forgetGuards();
        $this->actingAs($administrador, 'web')->postJson('/productos', $datos)
            ->assertUnprocessable()->assertJsonValidationErrors(['stock', 'categoria_id']);

        $this->assertDatabaseMissing('productos', ['nombre' => 'Alta con tipos incorrectos']);
    }

    private function categoria(): Categoria
    {
        return Categoria::create(['nombre' => 'Alimentos', 'tipo_mascota' => 'Perro']);
    }

    /**
     * @return array{nombre: string, marca: string, precio: string, stock: int, categoria_id: int}
     */
    private function datos(Categoria $categoria, string $nombre = 'Alimento de sincronización'): array
    {
        return [
            'nombre' => $nombre,
            'marca' => 'Marca de prueba',
            'precio' => '123.40',
            'stock' => 7,
            'categoria_id' => $categoria->id,
        ];
    }
}

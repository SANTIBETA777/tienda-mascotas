<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\MovimientoInventario;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Facades\DB;
use Illuminate\Testing\TestResponse;
use Tests\TestCase;

class InventarioTest extends TestCase
{
    use DatabaseTransactions;

    private const MOVIMIENTOS = '/api/v1/movimientos-inventario';

    public function test_employee_records_entries_and_exits_as_the_authenticated_user(): void
    {
        $usuario = $this->autenticar();
        $otro = User::factory()->create();
        $producto = $this->producto(stock: 2);

        $entrada = $this->registrar($producto, 'entrada', 4, ['usuario_id' => $otro->id])
            ->assertCreated()->assertJsonPath('data.usuario_id', $usuario->id)
            ->assertJsonPath('data.usuario.id', $usuario->id)->assertJsonMissingPath('data.usuario.email');
        $this->assertSame(6, $producto->refresh()->stock);

        $this->registrar($producto, 'salida', 6)->assertCreated();
        $this->assertSame(0, $producto->refresh()->stock);
        $this->getJson(self::MOVIMIENTOS.'/'.$entrada->json('data.id'))
            ->assertOk()->assertJsonPath('data.tipo', 'entrada')->assertJsonPath('data.producto_id', $producto->id);
        $this->getJson(self::MOVIMIENTOS)->assertOk()->assertJsonCount(2, 'data');
    }

    public function test_rejects_insufficient_stock_overflow_and_invalid_movement_data(): void
    {
        $this->autenticar();
        $producto = $this->producto(stock: 2);
        $this->registrar($producto, 'salida', 3)->assertUnprocessable()->assertJsonValidationErrors('cantidad');
        $this->registrar($producto, 'entrada', 4294967295)->assertUnprocessable()->assertJsonValidationErrors('cantidad');
        $this->registrar($producto, 'salida', 0)->assertUnprocessable()->assertJsonValidationErrors('cantidad');

        $this->postJson(self::MOVIMIENTOS, ['producto_id' => PHP_INT_MAX, 'tipo' => 'otro', 'cantidad' => 1.5])
            ->assertUnprocessable()->assertJsonValidationErrors(['producto_id', 'tipo', 'cantidad', 'motivo']);
        $this->assertSame(2, $producto->refresh()->stock);
        $this->assertDatabaseCount('movimientos_inventario', 0);
    }

    public function test_admin_edits_the_net_effect_and_invalid_edit_or_delete_leaves_stock_unchanged(): void
    {
        $responsable = $this->autenticar();
        $producto = $this->producto();
        $entrada = $this->registrar($producto, 'entrada', 10)->assertCreated()->json('data.id');
        $salida = $this->registrar($producto, 'salida', 8)->assertCreated()->json('data.id');
        $this->autenticar(administrador: true);

        $uri = self::MOVIMIENTOS.'/'.$entrada;
        $this->patchJson($uri, ['cantidad' => 9])
            ->assertOk()->assertJsonPath('data.cantidad', 9)->assertJsonPath('data.usuario_id', $responsable->id);
        $this->assertSame(1, $producto->refresh()->stock);
        $this->patchJson($uri, ['cantidad' => 7])->assertUnprocessable()->assertJsonValidationErrors('cantidad');
        $this->deleteJson($uri)->assertUnprocessable()->assertJsonValidationErrors('cantidad');

        $this->assertSame(1, $producto->refresh()->stock);
        $this->assertSame(9, MovimientoInventario::findOrFail($entrada)->cantidad);

        $this->deleteJson(self::MOVIMIENTOS.'/'.$salida)->assertNoContent();
        $this->assertSame(9, $producto->refresh()->stock);
        $this->deleteJson($uri)->assertNoContent();
        $this->assertSame(0, $producto->refresh()->stock);
    }

    public function test_admin_can_move_an_entry_to_another_product_and_reverse_an_exit(): void
    {
        $this->autenticar(administrador: true);
        $origen = $this->producto(stock: 10);
        $destino = $this->producto(stock: 3);
        $id = $this->registrar($origen, 'entrada', 2)->assertCreated()->json('data.id');
        $uri = self::MOVIMIENTOS.'/'.$id;

        $this->putJson($uri, ['producto_id' => $destino->id, 'tipo' => 'salida', 'cantidad' => 4, 'motivo' => 'Corrección'])
            ->assertUnprocessable()->assertJsonValidationErrors('cantidad');
        $this->assertSame(12, $origen->refresh()->stock);
        $this->assertSame(3, $destino->refresh()->stock);
        $this->assertSame($origen->id, MovimientoInventario::findOrFail($id)->producto_id);

        $this->putJson($uri, ['producto_id' => $destino->id, 'tipo' => 'salida', 'cantidad' => 2, 'motivo' => 'Corrección'])
            ->assertOk()->assertJsonPath('data.producto_id', $destino->id)->assertJsonPath('data.tipo', 'salida');
        $this->assertSame(10, $origen->refresh()->stock);
        $this->assertSame(1, $destino->refresh()->stock);
        $this->deleteJson($uri)->assertNoContent();
        $this->assertSame(3, $destino->refresh()->stock);
        $this->getJson($uri)->assertNotFound();
    }

    public function test_deleting_a_product_keeps_its_movement_history_without_stock_to_reverse(): void
    {
        $this->autenticar(administrador: true);
        $producto = $this->producto();
        $entrada = $this->registrar($producto, 'entrada', 3)->assertCreated()->json('data.id');
        $uri = self::MOVIMIENTOS.'/'.$entrada;

        $this->deleteJson('/api/v1/productos/'.$producto->id)->assertNoContent();
        $this->getJson($uri)->assertOk()->assertJsonPath('data.producto_id', null)
            ->assertJsonPath('data.producto_nombre', $producto->nombre);
        $this->patchJson($uri, ['cantidad' => 2])->assertConflict();
        $this->deleteJson($uri)->assertNoContent();
    }

    public function test_product_endpoints_log_initial_stock_and_each_absolute_delta_once(): void
    {
        $usuario = $this->autenticar(administrador: true);
        $categoria = Categoria::create(['nombre' => 'Alimento', 'tipo_mascota' => 'Perro']);
        $id = $this->postJson('/api/v1/productos', [
            'categoria_id' => $categoria->id, 'nombre' => 'Alimento seco',
            'marca' => 'Marca de prueba', 'precio' => '10.00', 'stock' => 5,
        ])->assertCreated()->assertJsonPath('data.stock', 5)->json('data.id');
        $uri = '/api/v1/productos/'.$id;

        $this->patchJson($uri.'/stock', ['stock' => 7])->assertOk()->assertJsonPath('data.stock', 7);
        $this->patchJson($uri.'/stock', ['stock' => 7])->assertOk();
        $this->patchJson($uri, ['stock' => 3])->assertOk()->assertJsonPath('data.stock', 3);
        $this->patchJson($uri, ['nombre' => 'Alimento actualizado'])->assertOk();

        $movimientos = MovimientoInventario::where('producto_id', $id)->orderBy('id')->get();
        $this->assertSame(['entrada', 'entrada', 'salida'], $movimientos->pluck('tipo')->all());
        $this->assertSame([5, 2, 4], $movimientos->pluck('cantidad')->all());
        $this->assertSame([$usuario->id, $usuario->id, $usuario->id], $movimientos->pluck('usuario_id')->all());
        $this->assertSame(3, Producto::findOrFail($id)->stock);
    }

    public function test_filters_combine_and_keep_date_limits_in_pagination_links(): void
    {
        $this->autenticar();
        $producto = $this->producto();
        $otro = $this->producto();
        $crear = function (Producto $producto, string $tipo, string $fecha): int {
            $id = $this->registrar($producto, $tipo, 1)->assertCreated()->json('data.id');
            DB::table('movimientos_inventario')->where('id', $id)->update(['created_at' => $fecha]);

            return $id;
        };

        $primero = $crear($producto, 'entrada', '2026-11-01 00:00:00');
        $ultimo = $crear($producto, 'entrada', '2026-11-05 23:59:59');
        $crear($producto, 'entrada', '2026-11-06 00:00:00');
        $crear($producto, 'salida', '2026-11-02 10:00:00');
        $crear($otro, 'entrada', '2026-11-02 10:00:00');

        $query = ['producto_id' => $producto->id, 'tipo' => 'entrada', 'desde' => '2026-11-01', 'hasta' => '2026-11-05', 'per_page' => 1];
        $pagina = $this->getJson(self::MOVIMIENTOS.'?'.http_build_query($query))->assertOk()
            ->assertJsonPath('data.0.id', $ultimo)->assertJsonPath('meta.total', 2)->assertJsonCount(1, 'data');
        $next = $pagina->json('links.next');
        foreach (['producto_id', 'tipo', 'desde', 'hasta', 'per_page'] as $key) {
            $this->assertStringContainsString($key.'='.$query[$key], $next);
        }
        $this->getJson($next)->assertOk()->assertJsonPath('data.0.id', $primero);
        $this->getJson(self::MOVIMIENTOS.'?hasta=2026-11-05')->assertOk()->assertJsonPath('meta.total', 4);
        $this->getJson(self::MOVIMIENTOS.'?desde=2026-11-05&hasta=2026-11-01')
            ->assertUnprocessable()->assertJsonValidationErrors('hasta');
        $this->getJson(self::MOVIMIENTOS.'?tipo=otro&desde=2026-02-30')
            ->assertUnprocessable()->assertJsonValidationErrors(['tipo', 'desde']);
    }

    public function test_anonymous_access_is_blocked_and_employee_cannot_update_or_delete(): void
    {
        $this->getJson(self::MOVIMIENTOS)->assertUnauthorized();
        $this->postJson(self::MOVIMIENTOS)->assertUnauthorized();
        $this->getJson('/api/v1/resumen')->assertUnauthorized();
        $this->autenticar();
        $producto = $this->producto();
        $id = $this->registrar($producto, 'entrada', 2)->assertCreated()->json('data.id');
        $uri = self::MOVIMIENTOS.'/'.$id;

        $this->putJson($uri)->assertForbidden();
        $this->patchJson($uri)->assertForbidden();
        $this->deleteJson($uri)->assertForbidden();
        $this->assertSame(2, $producto->refresh()->stock);
    }

    public function test_summary_returns_consistent_real_counts_and_an_exact_decimal_value(): void
    {
        $this->autenticar();
        $this->getJson('/api/v1/resumen')->assertOk()
            ->assertJsonPath('data.total_productos', 0)->assertJsonPath('data.valor_total_inventario', '0.00');
        $disponible = $this->producto(stock: 2, precio: '12.30');
        $agotado = $this->producto(stock: 4, precio: '0.10');
        $this->registrar($disponible, 'entrada', 3)->assertCreated();
        $this->registrar($agotado, 'salida', 4)->assertCreated();

        $this->getJson('/api/v1/resumen')->assertOk()->assertExactJson(['data' => [
            'total_categorias' => 2, 'total_productos' => 2, 'productos_disponibles' => 1,
            'productos_agotados' => 1, 'total_unidades' => 5, 'valor_total_inventario' => '61.50',
            'total_movimientos_entrada' => 1, 'total_movimientos_salida' => 1,
        ]]);
    }

    private function autenticar(bool $administrador = false): User
    {
        $this->app->make('auth')->forgetGuards();
        $factory = User::factory();
        $usuario = ($administrador ? $factory->administrator() : $factory)->create();
        $this->withToken($usuario->createToken('pruebas-inventario')->plainTextToken);

        return $usuario;
    }

    private function producto(int $stock = 0, string $precio = '10.00'): Producto
    {
        $categoria = Categoria::create(['nombre' => 'Alimento', 'tipo_mascota' => 'Perro']);

        return $categoria->productos()->create([
            'nombre' => 'Alimento seco', 'marca' => 'Marca de prueba', 'precio' => $precio, 'stock' => $stock,
        ]);
    }

    private function registrar(Producto $producto, string $tipo, int $cantidad, array $extra = []): TestResponse
    {
        return $this->postJson(self::MOVIMIENTOS, [
            'producto_id' => $producto->id, 'tipo' => $tipo, 'cantidad' => $cantidad,
            'motivo' => 'Operación de prueba', ...$extra,
        ]);
    }
}

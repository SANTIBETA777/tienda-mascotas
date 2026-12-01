<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use Closure;
use Illuminate\Database\QueryException;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class CatalogoTest extends TestCase
{
    use DatabaseTransactions;

    public function test_categories_and_products_are_related_in_both_directions(): void
    {
        $categoria = $this->crearCategoria();
        $primero = $categoria->productos()->create($this->datosProducto());
        $segundo = $categoria->productos()->create($this->datosProducto());
        $this->crearCategoria()->productos()->create($this->datosProducto());

        $this->assertEqualsCanonicalizing(
            [$primero->id, $segundo->id],
            $categoria->productos->modelKeys(),
        );
        $this->assertTrue($primero->categoria->is($categoria));
        $this->assertSame($categoria->id, $segundo->categoria_id);
    }

    public function test_category_description_is_optional(): void
    {
        $categoria = $this->crearCategoria()->refresh();

        $this->assertNull($categoria->descripcion);
        $this->assertSame('Perro', $categoria->tipo_mascota);
    }

    public function test_product_keeps_two_decimal_places_and_stock_defaults_to_zero(): void
    {
        $producto = $this->crearCategoria()->productos()->create($this->datosProducto())->refresh();

        $this->assertSame('123.40', $producto->precio);
        $this->assertSame(0, $producto->stock);
    }

    public function test_product_accepts_zero_price_and_positive_stock(): void
    {
        $producto = $this->crearCategoria()->productos()->create([
            ...$this->datosProducto(),
            'precio' => '0.00',
            'stock' => 8,
        ])->refresh();

        $this->assertSame('0.00', $producto->precio);
        $this->assertSame(8, $producto->stock);
    }

    public function test_database_rejects_a_product_with_an_unknown_category(): void
    {
        $this->assertMySqlRejects(1452, fn () => Producto::create([
            ...$this->datosProducto(),
            'categoria_id' => 0,
        ]));

        $this->assertDatabaseCount('productos', 0);
    }

    public function test_database_restricts_deletion_of_a_category_with_products(): void
    {
        $categoria = $this->crearCategoria();
        $producto = $categoria->productos()->create($this->datosProducto());

        $this->assertMySqlRejects(1451, fn () => $categoria->delete());

        $this->assertModelExists($categoria);
        $this->assertModelExists($producto);
    }

    public function test_database_rejects_a_negative_price(): void
    {
        $categoria = $this->crearCategoria();
        $constraintViolationCode = DB::connection()->isMaria() ? 4025 : 3819;

        $this->assertMySqlRejects($constraintViolationCode, fn () => DB::table('productos')->insert([
            ...$this->datosProducto(),
            'precio' => '-0.01',
            'categoria_id' => $categoria->id,
        ]));

        $this->assertDatabaseCount('productos', 0);
    }

    public function test_database_rejects_a_negative_stock(): void
    {
        $categoria = $this->crearCategoria();

        $this->assertMySqlRejects(1264, fn () => DB::table('productos')->insert([
            ...$this->datosProducto(),
            'stock' => -1,
            'categoria_id' => $categoria->id,
        ]));

        $this->assertDatabaseCount('productos', 0);
    }

    private function crearCategoria(): Categoria
    {
        return Categoria::create([
            'nombre' => 'Alimento',
            'tipo_mascota' => 'Perro',
        ]);
    }

    private function datosProducto(): array
    {
        return [
            'nombre' => 'Alimento seco',
            'marca' => 'Marca de prueba',
            'precio' => '123.40',
        ];
    }

    private function assertMySqlRejects(int $code, Closure $write): void
    {
        try {
            $write();
        } catch (QueryException $exception) {
            $this->assertSame($code, (int) ($exception->errorInfo[1] ?? 0));

            return;
        }

        $this->fail('MySQL accepted a write that should violate a constraint.');
    }
}

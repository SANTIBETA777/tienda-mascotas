<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Facades\Process;
use Tests\TestCase;
use ZipArchive;

class FrontendPanelTest extends TestCase
{
    use DatabaseTransactions;

    public function test_panel_requires_a_breeze_session(): void
    {
        $this->getJson('/panel/datos/resumen')->assertUnauthorized();
        $this->get('/panel/datos/reportes/xlsx')->assertRedirectToRoute('login');
    }

    public function test_employee_can_read_the_panel_but_cannot_create_catalog_entries(): void
    {
        $this->actingAs(User::factory()->create(), 'web');

        $this->getJson('/panel/datos/resumen')->assertOk()->assertJsonStructure(['data' => ['total_productos', 'total_unidades']]);
        $this->getJson('/panel/datos/movimientos-inventario')->assertOk();
        $this->postJson('/panel/datos/categorias')->assertForbidden();
        $this->postJson('/panel/datos/productos')->assertForbidden();
    }

    public function test_administrator_reuses_catalog_validation_and_persistence(): void
    {
        $this->actingAs(User::factory()->administrator()->create(), 'web');
        $this->postJson('/panel/datos/categorias', ['nombre' => ''])->assertUnprocessable()->assertJsonValidationErrors('nombre');

        $category = $this->postJson('/panel/datos/categorias', [
            'nombre' => 'Catálogo de prueba',
            'tipo_mascota' => 'Gato',
        ])->assertCreated()->json('data.id');

        $this->assertModelExists(Categoria::findOrFail($category));
        $this->getJson('/panel/datos/categorias/'.$category)->assertOk()->assertJsonPath('data.nombre', 'Catálogo de prueba');
    }

    public function test_report_uses_existing_movement_filters_and_rejects_unknown_formats(): void
    {
        $this->actingAs(User::factory()->create(), 'web');

        $this->getJson('/panel/datos/reportes/xlsx?tipo=incorrecto')->assertUnprocessable()->assertJsonValidationErrors('tipo');
        $this->getJson('/panel/datos/reportes/zip')->assertNotFound();
    }

    public function test_panel_and_mobile_api_see_changes_to_the_same_product(): void
    {
        $category = Categoria::create(['nombre' => 'Sincronización', 'tipo_mascota' => 'Gato']);
        $employee = User::factory()->create();
        $administrator = User::factory()->administrator()->create();
        $this->actingAs($administrator, 'web');
        $id = $this->postJson('/panel/datos/productos', [
            'nombre' => 'Producto compartido',
            'marca' => 'Prueba de sincronización',
            'precio' => '12.30',
            'stock' => 1,
            'categoria_id' => $category->id,
        ])->assertCreated()->json('data.id');

        $this->app['auth']->forgetGuards();
        $this->withToken($employee->createToken('cliente móvil de prueba')->plainTextToken)
            ->patchJson('/api/v1/productos/'.$id.'/stock', ['stock' => 4])
            ->assertOk()->assertJsonPath('data.stock', 4);

        $this->app['auth']->forgetGuards();
        $this->withoutToken()->actingAs($employee, 'web')
            ->getJson('/panel/datos/productos/'.$id)->assertOk()->assertJsonPath('data.stock', 4);
    }

    public function test_report_download_serves_the_exporter_output_privately(): void
    {
        $python = base_path(PHP_OS_FAMILY === 'Windows' ? 'mobile/.venv/Scripts/python.exe' : 'mobile/.venv/bin/python');
        if (! is_file($python)) {
            $this->markTestSkipped('The local Flet environment is required for report availability.');
        }

        $this->actingAs(User::factory()->create(), 'web');
        Process::fake(['*' => Process::result(output: '%PDF-fixture')]);

        $this->get('/panel/datos/reportes/pdf?tipo=entrada')->assertOk()
            ->assertHeader('Content-Type', 'application/pdf')->assertSee('%PDF-fixture');
        Process::assertRan(fn ($process): bool => str_contains($process->input, '"tipo":"entrada"'));
    }

    public function test_real_excel_contains_filtered_movements_from_the_panel(): void
    {
        $python = base_path(PHP_OS_FAMILY === 'Windows' ? 'mobile/.venv/Scripts/python.exe' : 'mobile/.venv/bin/python');
        if (! is_file($python) || ! class_exists(ZipArchive::class)) {
            $this->markTestSkipped('The local Flet environment and ZIP extension are required.');
        }

        $category = Categoria::create(['nombre' => 'Reportes locales', 'tipo_mascota' => 'Perro']);
        $this->actingAs(User::factory()->administrator()->create(), 'web');
        $product = $this->postJson('/panel/datos/productos', [
            'nombre' => 'Producto para el reporte filtrado',
            'marca' => 'Local',
            'precio' => '10.00',
            'stock' => 4,
            'categoria_id' => $category->id,
        ])->assertCreated()->json('data.id');
        $this->postJson('/panel/datos/movimientos-inventario', [
            'producto_id' => $product,
            'tipo' => 'salida',
            'cantidad' => 1,
            'motivo' => 'Salida incluida en el reporte',
        ])->assertCreated();

        $download = $this->get('/panel/datos/reportes/xlsx?producto_id='.$product.'&tipo=salida')->assertOk();
        $file = tempnam(storage_path('framework/testing'), 'panel-xlsx-');
        $this->assertIsString($file);
        $workbook = new ZipArchive;
        try {
            file_put_contents($file, $download->getContent());
            $this->assertTrue($workbook->open($file));
            $history = $workbook->getFromName('xl/worksheets/sheet2.xml');
            $this->assertIsString($history);
            $this->assertStringContainsString('Salida incluida en el reporte', $history);
            $this->assertStringNotContainsString('Stock inicial', $history);
        } finally {
            if ($workbook->numFiles > 0) {
                $workbook->close();
            }
            unlink($file);
        }
    }
}

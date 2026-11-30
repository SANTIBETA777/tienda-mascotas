<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use App\Services\OperationalTelemetry;
use Database\Seeders\DatabaseSeeder;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Str;
use Sentry\Event;
use Tests\TestCase;

class ProductionReadinessTest extends TestCase
{
    use DatabaseTransactions;

    public function test_web_registration_requires_an_explicit_nonproduction_opt_in(): void
    {
        config(['auth.demo_registration' => false]);
        $this->get('/register')->assertForbidden();
        $this->post('/register')->assertForbidden();

        $this->app->instance('env', 'production');
        config(['auth.demo_registration' => true]);
        $this->get('/register')->assertForbidden();
        $csrf = Str::random(40);
        $this->withSession(['_token' => $csrf])->post('/register', ['_token' => $csrf])->assertForbidden();
        $this->get('/login')->assertOk();
    }

    public function test_default_production_seeding_creates_no_accounts(): void
    {
        $count = User::count();
        $this->app->instance('env', 'production');

        $this->artisan('db:seed', ['--class' => DatabaseSeeder::class, '--force' => true])->assertSuccessful();

        $this->assertSame($count, User::count());
    }

    public function test_interactive_provisioning_creates_one_administrator_with_a_hash(): void
    {
        User::where('role', User::ADMINISTRATOR)->update(['role' => User::EMPLOYEE]);
        $password = Str::random(24);
        $email = 'aprovisionamiento@example.test';

        $this->artisan('usuarios:aprovisionar-administrador')
            ->expectsQuestion('Nombre', 'Administrador de prueba')
            ->expectsQuestion('Correo', $email)
            ->expectsQuestion('Contraseña', $password)
            ->expectsQuestion('Confirma la contraseña', $password)
            ->assertSuccessful();

        $user = User::where('email', $email)->firstOrFail();
        $this->assertSame(User::ADMINISTRATOR, $user->role);
        $this->assertTrue(Hash::check($password, $user->password));
        $this->artisan('usuarios:aprovisionar-administrador')->assertFailed();
    }

    public function test_product_category_filter_and_validation_are_applied_to_api_queries(): void
    {
        $category = Categoria::create(['nombre' => 'Prueba Preparación', 'tipo_mascota' => 'Perro']);
        $other = Categoria::create(['nombre' => 'Otra categoría', 'tipo_mascota' => 'Perro']);
        $fields = ['nombre' => 'Producto temporal', 'marca' => 'Filtro', 'precio' => '15.00', 'stock' => 1];
        $product = Producto::create($fields + ['categoria_id' => $category->id]);
        Producto::create($fields + ['categoria_id' => $other->id]);
        $token = User::factory()->create()->createToken('fixture')->plainTextToken;

        $this->withToken($token)->getJson('/api/v1/productos?marca=Filtro&categoria_id='.$category->id)
            ->assertOk()->assertJsonPath('meta.total', 1)->assertJsonPath('data.0.id', $product->id);
        $this->withToken($token)->getJson('/api/v1/productos?categoria_id=0')
            ->assertUnprocessable()->assertJsonValidationErrors('categoria_id');
    }

    public function test_api_telemetry_sends_only_operational_fields(): void
    {
        $url = 'https://logs.example.test/';
        config(['services.better_stack.logs_url' => $url, 'services.better_stack.source_token' => 'fixture']);
        Http::preventStrayRequests();
        Http::fake([$url => Http::response([], 202)]);
        $token = User::factory()->create()->createToken('fixture')->plainTextToken;

        $this->withToken($token)->getJson('/api/v1/me?example=must-not-be-logged')->assertOk();

        Http::assertSent(fn (Request $request): bool => $request->url() === $url
            && $request['route'] === 'api/v1/me'
            && $request['status'] === 200
            && array_keys($request->data()) === ['dt', 'message', 'method', 'route', 'status']);
    }

    public function test_sentry_event_retains_only_safe_fields(): void
    {
        $source = Event::createEvent()->setMessage('fixture secret')->setRequest(['headers' => ['Authorization' => 'fixture']]);
        $filtered = OperationalTelemetry::filterSentryEvent($source);

        $this->assertSame((string) $source->getId(), (string) $filtered->getId());
        $this->assertSame([], $filtered->getRequest());
        $this->assertSame('Excepcion de Laravel', $filtered->getMessage());
    }

    public function test_readiness_exposes_only_service_state(): void
    {
        $this->getJson('/ready')->assertOk()->assertExactJson(['status' => 'ready']);
    }
}

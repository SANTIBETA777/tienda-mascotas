<?php

namespace Tests\Feature;

use App\Logging\BetterStackHandler;
use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use App\Services\OperationalTelemetry;
use Database\Seeders\DatabaseSeeder;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\File;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Str;
use RuntimeException;
use Sentry\ClientBuilder;
use Sentry\Event;
use Sentry\ExceptionDataBag;
use Sentry\Options;
use Sentry\Serializer\PayloadSerializer;
use Sentry\Transport\Result;
use Sentry\Transport\ResultStatus;
use Sentry\Transport\TransportInterface;
use Sentry\UserDataBag;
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
        $url = $this->configureBetterStack();
        Http::fake([$url => Http::response([], 202)]);
        $token = User::factory()->create()->createToken('fixture')->plainTextToken;

        $this->withToken($token)->getJson('/api/v1/me?example=must-not-be-logged')->assertOk();
        $this->withHeaders(['Cookie' => 'cookie=private-fixture', 'X-Custom' => 'private-fixture'])
            ->postJson('/api/v1/login?unused=private-fixture', [
                'email' => 'private-fixture@example.test',
                'password' => 'private-fixture',
                'device_name' => 'private-fixture',
            ])->assertUnprocessable();

        Http::assertSent(fn (Request $request): bool => $request->url() === $url
            && $request['route'] === 'api/v1/me'
            && $request['status'] === 200
            && $request->hasHeader('Authorization', 'Bearer fixture-source-token')
            && ! str_contains($request->body(), $token)
            && array_keys($request->data()) === ['dt', 'message', 'method', 'route', 'status']);
        Http::assertSent(fn (Request $request): bool => $request['route'] === 'api/v1/login'
            && $request['status'] === 422
            && ! $request->hasHeader('Cookie') && ! $request->hasHeader('X-Custom')
            && ! str_contains($request->body(), 'private-fixture'));
        Http::assertSentCount(2);
    }

    public function test_better_stack_failures_preserve_the_response_and_local_backup(): void
    {
        $localChannel = config('logging.channels.api_telemetry_local');
        $url = $this->configureBetterStack();
        $prefix = sys_get_temp_dir().DIRECTORY_SEPARATOR.'tienda-api-'.Str::uuid();
        config(['logging.channels.api_telemetry_local' => array_replace($localChannel, ['path' => $prefix.'.log'])]);
        $statuses = [402, 403, 500, null];
        Http::fake([$url => static function () use (&$statuses) {
            $status = array_shift($statuses);
            if ($status === null) {
                throw new ConnectionException('private-provider-fixture');
            }

            return Http::response(['message' => 'private-provider-fixture'], $status);
        }]);
        $token = User::factory()->create()->createToken('fixture')->plainTextToken;

        try {
            for ($attempt = 0; $attempt < 4; $attempt++) {
                $this->withToken($token)->getJson('/api/v1/me')->assertOk();
            }
            $this->assertSame([], $statuses);
            $files = glob($prefix.'-*.log');
            $this->assertCount(1, $files);
            $log = File::get($files[0]);
            $this->assertSame(4, substr_count($log, 'api.request'));
            $this->assertStringNotContainsString('private-provider-fixture', $log);
            $this->assertStringNotContainsString($token, $log);
        } finally {
            Log::channel('api_telemetry_local')->getLogger()->close();
            File::delete(glob($prefix.'-*.log') ?: []);
        }
    }

    public function test_better_stack_rejects_unregistered_routes_and_untrusted_destinations_and_caps_volume(): void
    {
        $url = $this->configureBetterStack();
        Http::fake([$url => Http::response([], 202)]);
        $channel = Log::channel('better_stack');
        $channel->info('api.request', ['method' => 'GET', 'route' => 'api/v1/productos/123', 'status' => 200]);

        config(['services.better_stack.logs_url' => 'https://example.test/']);
        $channel->info('api.request', ['method' => 'GET', 'route' => 'api/v1/me', 'status' => 200]);
        config(['services.better_stack.logs_url' => $url]);

        Cache::store('file')->put('operational-logs:budget', [
            'hour' => now()->utc()->format('Y-m-d-H'),
            'count' => BetterStackHandler::MAX_EVENTS_PER_HOUR,
        ], 7200);
        $channel->info('api.request', ['method' => 'GET', 'route' => 'api/v1/me', 'status' => 200]);
        Http::assertNothingSent();

        $this->travel(1)->hours();
        $channel->info('api.request', ['method' => 'GET', 'route' => 'api/v1/productos/{producto}', 'status' => 200, 'password' => 'private-fixture']);
        Http::assertSentCount(1);
        Http::assertSent(fn (Request $request): bool => $request['route'] === 'api/v1/productos/{producto}'
            && ! str_contains($request->body(), 'private-fixture'));
    }

    public function test_better_stack_probe_checks_the_ingestion_response(): void
    {
        $url = $this->configureBetterStack();
        Http::fake([$url => Http::sequence()->push([], 202)->push([], 402)]);
        $handler = app(BetterStackHandler::class);

        $this->assertTrue($handler->sendProbe());
        $this->assertFalse($handler->sendProbe());
        Http::assertSent(fn (Request $request): bool => array_keys($request->data()) === ['dt', 'message']
            && $request['message'] === 'integracion.academica');
    }

    public function test_sentry_event_retains_only_safe_fields(): void
    {
        $this->app->instance('env', 'production');
        $release = str_repeat('a', 40);
        config([
            'sentry.dsn' => 'https://public@example.invalid/123',
            'sentry.release' => $release,
        ]);
        $fixture = 'dato-sensible-de-prueba';
        $source = Event::createEvent()
            ->setMessage($fixture)
            ->setRequest(['url' => 'https://example.test/'.$fixture, 'headers' => ['Authorization' => $fixture, 'Cookie' => $fixture]])
            ->setUser(UserDataBag::createFromArray(['email' => $fixture]))
            ->setExtra(['password' => $fixture])
            ->setServerName($fixture)
            ->setExceptions([new ExceptionDataBag(new RuntimeException($fixture))]);
        $transport = $this->createMock(TransportInterface::class);
        $transport->expects($this->once())->method('send')->willReturnCallback(function (Event $filtered) use ($source, $release, $fixture): Result {
            $this->assertSame((string) $source->getId(), (string) $filtered->getId());
            $this->assertSame('production', $filtered->getEnvironment());
            $this->assertSame($release, $filtered->getRelease());
            $this->assertSame(['tienda-mascotas-laravel', 'RuntimeException'], $filtered->getFingerprint());
            $this->assertSame(['exception_type' => 'RuntimeException'], $filtered->getTags());
            $this->assertSame('Excepcion de Laravel', $filtered->getMessage());
            $this->assertSame([], $filtered->getExceptions());
            $this->assertStringNotContainsString($fixture, (new PayloadSerializer(new Options))->serialize($filtered));

            return new Result(ResultStatus::success(), $filtered);
        });

        $client = app(ClientBuilder::class)->setTransport($transport)->getClient();
        $this->assertNotNull($client->captureEvent($source));
    }

    public function test_sentry_discards_events_outside_production_and_without_argument_protection(): void
    {
        $this->assertNull(config('sentry.dsn'));
        $source = Event::createEvent()->setExceptions([new ExceptionDataBag(new RuntimeException('Fixture'))]);
        $this->assertNull(OperationalTelemetry::filterSentryEvent($source));

        $this->app->instance('env', 'production');
        $this->assertNull(OperationalTelemetry::filterSentryEvent(Event::createEvent()->setMessage('Fixture')));
        $previous = ini_set('zend.exception_ignore_args', '0');
        try {
            $this->assertNull(OperationalTelemetry::filterSentryEvent($source));
        } finally {
            ini_set('zend.exception_ignore_args', (string) $previous);
        }
    }

    public function test_sentry_does_not_enable_other_telemetry(): void
    {
        $options = config('sentry');
        $this->assertFalse($options['send_default_pii']);
        $this->assertFalse($options['enable_logs']);
        $this->assertFalse($options['enable_metrics']);
        $sdkOptions = app(ClientBuilder::class)->getOptions();
        $this->assertFalse($sdkOptions->isTracingEnabled());
        $this->assertSame(0.0, $sdkOptions->getProfilesSampleRate());
    }

    public function test_readiness_exposes_only_service_state(): void
    {
        $this->getJson('/ready')->assertOk()->assertExactJson(['status' => 'ready']);
    }

    private function configureBetterStack(): string
    {
        $url = 'https://s123.test.betterstackdata.com/';
        config([
            'services.better_stack.logs_url' => $url,
            'services.better_stack.source_token' => 'fixture-source-token',
            'cache.stores.file' => ['driver' => 'array'],
            'logging.channels.api_telemetry_local' => config('logging.channels.null'),
        ]);
        Http::preventStrayRequests();

        return $url;
    }
}

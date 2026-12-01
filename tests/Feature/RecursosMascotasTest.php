<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Psr\Log\NullLogger;
use Tests\TestCase;

class RecursosMascotasTest extends TestCase
{
    use DatabaseTransactions;

    private const ENDPOINT = '/api/v1/recursos-mascotas';

    private const DOG_CEO = 'https://dog.ceo/api/breeds/list/all';

    private const CATAAS = 'https://cataas.com/cat?json=true';

    private const RAZAS = ['message' => ['bulldog' => ['french'], 'labrador' => []], 'status' => 'success'];

    private const GATO = ['id' => 'gato-ejemplo', 'tags' => ['sleep'], 'url' => 'https://ignorado.example.test/imagen'];

    private const NO_DISPONIBLE = 'Proveedor temporalmente no disponible.';

    protected function setUp(): void
    {
        parent::setUp();

        Http::preventStrayRequests();
    }

    public function test_both_roles_receive_normalized_data_without_forwarding_credentials(): void
    {
        Http::fake([
            self::DOG_CEO => Http::response(self::RAZAS),
            self::CATAAS => Http::response(self::GATO),
        ]);

        foreach ([false, true] as $administrador) {
            $this->autenticar($administrador);

            $response = $this->getJson(self::ENDPOINT)
                ->assertOk()
                ->assertJsonPath('data.dog_ceo.0', ['raza' => 'bulldog', 'subrazas' => ['french']])
                ->assertJsonPath('data.dog_ceo.1', ['raza' => 'labrador', 'subrazas' => []])
                ->assertJsonPath('data.cataas', [
                    'id' => 'gato-ejemplo', 'url' => 'https://cataas.com/cat/gato-ejemplo', 'etiquetas' => ['sleep'],
                ]);
            $this->assertIsObject(json_decode($response->getContent())->errores);
        }

        Http::assertSentCount(2);
        foreach ([self::DOG_CEO, self::CATAAS] as $url) {
            Http::assertSent(fn (Request $request): bool => $request->method() === 'GET'
                && $request->url() === $url
                && $request->hasHeader('Accept', 'application/json')
                && ! $request->hasHeader('Authorization'));
        }
    }

    public function test_unauthenticated_requests_do_not_call_external_providers(): void
    {
        Http::fake();

        $this->getJson(self::ENDPOINT)->assertUnauthorized();

        Http::assertNothingSent();
    }

    public function test_nontransient_errors_return_503_without_retries_or_upstream_messages(): void
    {
        Log::spy();
        Log::shouldReceive('channel')->with('better_stack')->andReturn(new NullLogger);
        Http::fake([
            self::DOG_CEO => Http::response(['status' => 'error', 'message' => 'Detalle interno'], 404),
            self::CATAAS => Http::response('"Cat not found"', 404, ['Content-Type' => 'application/json']),
        ]);
        $this->autenticar();

        $this->getJson(self::ENDPOINT)->assertServiceUnavailable()->assertExactJson([
            'data' => ['dog_ceo' => null, 'cataas' => null],
            'errores' => ['dog_ceo' => self::NO_DISPONIBLE, 'cataas' => self::NO_DISPONIBLE],
        ]);

        Http::assertSentCount(2);
        foreach (['dog_ceo', 'cataas'] as $proveedor) {
            Log::shouldHaveReceived('warning')->with('Proveedor de recursos de mascotas no disponible.', [
                'proveedor' => $proveedor, 'tipo_fallo' => 'http', 'estado_http' => 404,
            ])->once();
        }
    }

    public function test_connection_timeouts_are_bounded_and_return_a_partial_response(): void
    {
        $intentos = 0;
        Http::fake(function (Request $request, array $opciones) use (&$intentos) {
            $this->assertSame(2, (int) $opciones['connect_timeout']);
            $this->assertSame(4, (int) $opciones['timeout']);
            $this->assertFalse($opciones['allow_redirects']);

            if ($request->url() === self::DOG_CEO) {
                return Http::response(self::RAZAS);
            }

            $this->assertSame(self::CATAAS, $request->url());
            $intentos++;

            return (Http::failedConnection('cURL error 28: Operation timed out'))($request);
        });
        $this->autenticar();

        $this->getJson(self::ENDPOINT)->assertOk()
            ->assertJsonCount(2, 'data.dog_ceo')
            ->assertJsonPath('data.cataas', null)
            ->assertJsonPath('errores.cataas', self::NO_DISPONIBLE)
            ->assertJsonMissingPath('errores.dog_ceo');
        $this->assertSame(2, $intentos);
    }

    public function test_retries_a_transient_http_failure_and_keeps_the_successful_response(): void
    {
        Http::fake([
            self::DOG_CEO => Http::sequence()->pushStatus(503)->push(self::RAZAS),
            self::CATAAS => Http::response(self::GATO),
        ]);
        $this->autenticar();

        $this->getJson(self::ENDPOINT)->assertOk()
            ->assertJsonCount(2, 'data.dog_ceo')->assertJsonPath('data.cataas.id', 'gato-ejemplo');
        $this->getJson(self::ENDPOINT)->assertOk()->assertJsonCount(2, 'data.dog_ceo');

        Http::assertSentCount(3);
    }

    public function test_each_provider_has_its_own_cache_expiration(): void
    {
        Http::fake([
            self::DOG_CEO => Http::response(self::RAZAS),
            self::CATAAS => Http::sequence()->push(self::GATO)->push(['id' => 'otro-gato', 'tags' => []]),
        ]);
        $this->autenticar();

        $this->getJson(self::ENDPOINT)->assertOk()->assertJsonPath('data.cataas.id', 'gato-ejemplo');
        $this->getJson(self::ENDPOINT)->assertOk()->assertJsonPath('data.cataas.id', 'gato-ejemplo');
        Http::assertSentCount(2);

        $this->travel(6)->minutes();
        $this->getJson(self::ENDPOINT)->assertOk()
            ->assertJsonPath('data.cataas.id', 'otro-gato')->assertJsonCount(2, 'data.dog_ceo');
        Http::assertSentCount(3);
    }

    public function test_malformed_json_and_invalid_shapes_are_not_cached(): void
    {
        Http::fake([
            self::DOG_CEO => Http::sequence()->push('<html>Proveedor temporalmente fuera de servicio</html>')->push(self::RAZAS),
            self::CATAAS => Http::sequence()->push(['id' => '../imagen', 'tags' => ['sleep']])->push(self::GATO),
        ]);
        $this->autenticar();

        $this->getJson(self::ENDPOINT)->assertServiceUnavailable()
            ->assertJsonPath('data.dog_ceo', null)->assertJsonPath('data.cataas', null);
        $this->getJson(self::ENDPOINT)->assertOk()
            ->assertJsonCount(2, 'data.dog_ceo')->assertJsonPath('data.cataas.id', 'gato-ejemplo');
        Http::assertSentCount(4);
    }

    public function test_cat_resources_are_available_when_dog_ceo_fails(): void
    {
        Http::fake([
            self::DOG_CEO => Http::response(['status' => 'success', 'message' => ['bulldog' => 'french']]),
            self::CATAAS => Http::response(self::GATO),
        ]);
        $this->autenticar();

        $this->getJson(self::ENDPOINT)->assertOk()
            ->assertJsonPath('data.dog_ceo', null)
            ->assertJsonPath('data.cataas.id', 'gato-ejemplo')
            ->assertJsonPath('errores.dog_ceo', self::NO_DISPONIBLE)
            ->assertJsonMissingPath('errores.cataas');
        Http::assertSentCount(2);
    }

    public function test_resource_throttling_does_not_consume_the_profile_limit(): void
    {
        Http::fake([
            self::DOG_CEO => Http::response(self::RAZAS),
            self::CATAAS => Http::response(self::GATO),
        ]);
        $this->autenticar();

        for ($intento = 1; $intento <= 30; $intento++) {
            $this->getJson(self::ENDPOINT)->assertOk();
        }

        $this->getJson(self::ENDPOINT)->assertTooManyRequests();
        $this->getJson('/api/v1/me')->assertOk();
        Http::assertSentCount(2);
    }

    private function autenticar(bool $administrador = false): void
    {
        $this->app->make('auth')->forgetGuards();
        $factory = User::factory();
        $usuario = ($administrador ? $factory->administrator() : $factory)->create();
        $this->withToken($usuario->createToken('recursos-mascotas-pruebas')->plainTextToken);
    }
}

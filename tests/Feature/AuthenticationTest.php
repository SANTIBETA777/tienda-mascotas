<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Facades\Hash;
use Illuminate\Testing\TestResponse;
use Laravel\Sanctum\PersonalAccessToken;
use Laravel\Sanctum\Sanctum;
use Tests\TestCase;

class AuthenticationTest extends TestCase
{
    use DatabaseTransactions;

    private const EMAIL = 'account@example.test';

    private const PASSWORD = 'fixture-password-123';

    public function test_registers_a_user(): void
    {
        $this->register()
            ->assertCreated()
            ->assertJsonPath('user.name', 'Example Account')
            ->assertJsonPath('user.email', self::EMAIL)
            ->assertJsonPath('user.role', User::EMPLOYEE)
            ->assertJsonPath('token_type', 'Bearer')
            ->assertJsonMissingPath('user.password');

        $this->assertDatabaseHas('users', ['email' => self::EMAIL]);
    }

    public function test_rejects_registration_with_a_duplicate_email(): void
    {
        $initialUsers = User::count();
        User::factory()->create(['email' => self::EMAIL]);

        $this->register()->assertUnprocessable()->assertJsonValidationErrors('email');

        $this->assertDatabaseCount('users', $initialUsers + 2);
        $this->assertDatabaseCount('personal_access_tokens', 0);
    }

    public function test_rejects_invalid_registration_data(): void
    {
        $initialUsers = User::count();
        $this->authenticateAdministrator();

        $this->postJson('/api/v1/register', [
            'email' => 'invalid-email',
            'password' => 'short',
            'password_confirmation' => 'different',
        ])->assertUnprocessable()->assertJsonValidationErrors(['name', 'email', 'password']);

        $this->assertDatabaseCount('users', $initialUsers + 1);
    }

    public function test_stores_the_password_as_a_hash(): void
    {
        $this->register()->assertCreated();

        $user = User::where('email', self::EMAIL)->firstOrFail();

        $this->assertTrue($user->password !== self::PASSWORD);
        $this->assertTrue(Hash::check(self::PASSWORD, $user->password));
    }

    public function test_logs_in_with_valid_credentials(): void
    {
        $this->freezeSecond();
        $user = $this->createLoginUser();

        $response = $this->login(self::PASSWORD)
            ->assertOk()
            ->assertJsonPath('user.id', $user->id)
            ->assertJsonPath('token_type', 'Bearer');

        $token = PersonalAccessToken::findToken($response->json('access_token'));
        $this->assertTrue($token?->tokenable->is($user) ?? false);
        $this->assertSame('Teléfono de prueba', $token->name);
        $this->assertSame($token->created_at->copy()->addDay()->timestamp, $token->expires_at->timestamp);
    }

    public function test_rejects_login_with_an_incorrect_password(): void
    {
        $this->createLoginUser();

        $this->login('incorrect-fixture-password')->assertUnprocessable()->assertJsonValidationErrors('email');

        $this->assertDatabaseCount('personal_access_tokens', 0);
    }

    public function test_issues_a_token_and_persists_only_its_hash(): void
    {
        $response = $this->register()->assertCreated();
        $token = $response->json('access_token');

        $this->assertTrue(is_string($token) && str_contains($token, '|'));

        [$id, $secret] = explode('|', $token, 2);
        $stored = PersonalAccessToken::findOrFail($id);

        $this->assertTrue(hash_equals(hash('sha256', $secret), $stored->token));
        $this->assertSame($response->json('user.id'), $stored->tokenable_id);
    }

    public function test_returns_the_authenticated_user(): void
    {
        $user = User::factory()->create();
        $token = $user->createToken('first')->plainTextToken;

        $profile = $this->sendTokenRequest('GET', '/api/v1/me', $token)
            ->assertOk()
            ->assertJsonPath('id', $user->id)
            ->assertJsonPath('email', $user->email)
            ->assertJsonPath('role', User::EMPLOYEE)
            ->assertJsonMissingPath('password');

        $this->sendTokenRequest('GET', '/api/v1/user', $token)->assertExactJson($profile->json());
    }

    public function test_rejects_access_without_a_token(): void
    {
        $this->get('/api/v1/user')->assertUnauthorized()->assertJsonStructure(['message']);
        $this->getJson('/api/v1/me')->assertUnauthorized();
        $this->post('/api/v1/logout')->assertUnauthorized()->assertJsonStructure(['message']);
    }

    public function test_rejects_access_with_an_invalid_token(): void
    {
        $user = User::factory()->create();
        $issued = $user->createToken('first');
        $invalidToken = $issued->accessToken->getKey().'|invalid-secret';

        $this->sendTokenRequest('GET', '/api/v1/user', $invalidToken)->assertUnauthorized();
        $this->sendTokenRequest('POST', '/api/v1/logout', $invalidToken)->assertUnauthorized();
        $this->assertModelExists($issued->accessToken);
    }

    public function test_logs_out_and_deletes_the_current_token(): void
    {
        $token = User::factory()->create()->createToken('first');

        $this->sendTokenRequest('POST', '/api/v1/logout', $token->plainTextToken)->assertNoContent();

        $this->assertModelMissing($token->accessToken);
    }

    public function test_rejects_a_revoked_token(): void
    {
        $token = User::factory()->create()->createToken('first')->plainTextToken;

        $this->sendTokenRequest('GET', '/api/v1/user', $token)->assertOk();
        $this->sendTokenRequest('POST', '/api/v1/logout', $token)->assertNoContent();
        $this->sendTokenRequest('GET', '/api/v1/user', $token)->assertUnauthorized();
    }

    public function test_logout_preserves_other_tokens(): void
    {
        $user = User::factory()->create();
        $first = $user->createToken('first');
        $second = $user->createToken('second');

        $this->sendTokenRequest('POST', '/api/v1/logout', $first->plainTextToken)->assertNoContent();

        $this->assertModelMissing($first->accessToken);
        $this->assertModelExists($second->accessToken);
        $this->sendTokenRequest('GET', '/api/v1/user', $second->plainTextToken)
            ->assertOk()
            ->assertJsonPath('id', $user->id);
    }

    public function test_rate_limits_register_and_login_independently(): void
    {
        foreach (['/api/v1/login', '/api/v1/register'] as $endpoint) {
            if ($endpoint === '/api/v1/register') {
                $this->authenticateAdministrator();
            }
            for ($attempt = 1; $attempt <= 5; $attempt++) {
                $this->postJson($endpoint)->assertUnprocessable();
            }

            $this->postJson($endpoint)->assertTooManyRequests()->assertHeader('Retry-After');
        }
    }

    public function test_rate_limits_the_protected_routes_per_user(): void
    {
        $token = User::factory()->create()->createToken('first');

        for ($attempt = 1; $attempt <= 60; $attempt++) {
            $this->sendTokenRequest('GET', '/api/v1/user', $token->plainTextToken)->assertOk();
        }

        $this->sendTokenRequest('POST', '/api/v1/logout', $token->plainTextToken)
            ->assertTooManyRequests()
            ->assertHeader('Retry-After');

        $this->assertModelExists($token->accessToken);
    }

    public function test_rate_limits_catalog_inventory_and_summary_with_a_shared_user_quota(): void
    {
        $this->freezeSecond();
        $user = User::factory()->create();
        $token = $user->createToken('first')->plainTextToken;
        $secondToken = $user->createToken('second')->plainTextToken;
        $otherUserToken = User::factory()->create()->createToken('first')->plainTextToken;
        $paths = [
            '/api/v1/categorias',
            '/api/v1/productos',
            '/api/v1/movimientos-inventario',
            '/api/v1/resumen',
        ];

        for ($round = 0; $round < 15; $round++) {
            foreach ($paths as $path) {
                $this->sendTokenRequest('GET', $path, $token)
                    ->assertOk()
                    ->assertHeader('X-RateLimit-Limit', '60');
            }
        }

        foreach ($paths as $path) {
            $this->sendTokenRequest('GET', $path, $secondToken)
                ->assertTooManyRequests()
                ->assertHeader('Retry-After', '60')
                ->assertHeader('X-RateLimit-Remaining', '0')
                ->assertJsonStructure(['message']);
        }

        $this->sendTokenRequest('GET', '/api/v1/me', $token)->assertOk();
        $this->sendTokenRequest('GET', '/api/v1/resumen', $otherUserToken)->assertOk();

        $this->travel(61)->seconds();
        $this->sendTokenRequest('GET', '/api/v1/resumen', $token)->assertOk();
    }

    private function register(): TestResponse
    {
        $this->authenticateAdministrator();

        return $this->postJson('/api/v1/register', [
            'name' => 'Example Account',
            'email' => self::EMAIL,
            'password' => self::PASSWORD,
            'password_confirmation' => self::PASSWORD,
            'role' => User::ADMINISTRATOR,
        ]);
    }

    private function authenticateAdministrator(): void
    {
        Sanctum::actingAs(User::factory()->administrator()->create());
    }

    private function createLoginUser(): User
    {
        return User::factory()->create([
            'email' => self::EMAIL,
            'password' => Hash::make(self::PASSWORD),
        ]);
    }

    private function login(string $password): TestResponse
    {
        return $this->postJson('/api/v1/login', [
            'email' => self::EMAIL, 'password' => $password, 'device_name' => 'Teléfono de prueba',
        ]);
    }

    public function test_login_requires_a_device_name(): void
    {
        $this->createLoginUser();

        $this->postJson('/api/v1/login', ['email' => self::EMAIL, 'password' => self::PASSWORD])
            ->assertUnprocessable()->assertJsonValidationErrors('device_name');
        $this->assertDatabaseCount('personal_access_tokens', 0);
    }

    public function test_mobile_token_stops_working_after_24_hours(): void
    {
        $this->createLoginUser();
        $token = $this->login(self::PASSWORD)->assertOk()->json('access_token');

        $this->travel(23)->hours();
        $this->sendTokenRequest('GET', '/api/v1/me', $token)->assertOk();
        $this->travel(2)->hours();
        $this->sendTokenRequest('GET', '/api/v1/me', $token)->assertUnauthorized();
    }

    public function test_api_registration_rejects_guests_and_employees(): void
    {
        $initialUsers = User::count();
        $this->postJson('/api/v1/register')->assertUnauthorized();

        Sanctum::actingAs(User::factory()->create());
        $this->postJson('/api/v1/register')->assertForbidden();
        $this->assertDatabaseCount('users', $initialUsers + 1);
    }

    private function sendTokenRequest(string $method, string $path, string $token): TestResponse
    {
        // The test client reuses the application between requests.
        $this->app->make('auth')->forgetGuards();

        return $this->json($method, $path, [], ['Authorization' => 'Bearer '.$token]);
    }
}

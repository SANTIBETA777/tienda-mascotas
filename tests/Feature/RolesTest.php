<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use Database\Seeders\DemoUsersSeeder;
use Illuminate\Foundation\Testing\DatabaseTransactions;
use Illuminate\Support\Str;
use PHPUnit\Framework\Attributes\TestWith;
use Tests\TestCase;

class RolesTest extends TestCase
{
    use DatabaseTransactions;

    public function test_the_home_page_sends_guests_to_the_sign_in_form(): void
    {
        $this->get('/')->assertRedirectToRoute('login');
    }

    #[TestWith([User::ADMINISTRATOR])]
    #[TestWith([User::EMPLOYEE])]
    public function test_signed_in_users_reach_the_dashboard_from_home(string $role): void
    {
        $user = User::factory()->create(['role' => $role]);

        $this->post('/login', [
            'email' => $user->email,
            'password' => 'password',
        ])->assertRedirect('/dashboard');

        $this->assertAuthenticatedAs($user, 'web');
        $this->get('/')->assertRedirectToRoute('dashboard');
    }

    public function test_breeze_serves_registration_and_login_and_shares_the_mobile_user(): void
    {
        config(['auth.demo_registration' => true]);
        $this->get('/register')->assertOk()->assertSee('password_confirmation');
        $this->get('/login')->assertOk()->assertSee('email');

        $password = Str::random(24);
        $this->post('/register', [
            'name' => 'Nueva cuenta',
            'email' => 'registro@example.test',
            'password' => $password,
            'password_confirmation' => $password,
            'role' => User::ADMINISTRATOR,
        ])->assertRedirect('/dashboard');
        $user = User::where('email', 'registro@example.test')->firstOrFail();
        $this->assertAuthenticatedAs($user, 'web');
        $this->assertSame(User::EMPLOYEE, $user->role);

        $this->post('/logout')->assertRedirectToRoute('login');
        $this->assertGuest('web');
        $this->postJson('/api/v1/login', [
            'email' => $user->email,
            'password' => $password,
            'device_name' => 'Equipo de prueba',
            'role' => User::ADMINISTRATOR,
        ])->assertOk()->assertJsonPath('user.id', $user->id)->assertJsonPath('user.role', User::EMPLOYEE);
        $this->assertSame(User::EMPLOYEE, $user->refresh()->role);
    }

    public function test_employee_can_read_the_catalog_and_set_stock(): void
    {
        $producto = $this->product();
        $this->withToken(User::factory()->create()->createToken('empleado')->plainTextToken);

        $this->getJson('/api/v1/categorias')->assertOk();
        $this->getJson('/api/v1/categorias/'.$producto->categoria_id)->assertOk();
        $this->getJson('/api/v1/productos')->assertOk();
        $this->getJson('/api/v1/productos/'.$producto->id)->assertOk();
        $this->patchJson('/api/v1/productos/'.$producto->id.'/stock', ['stock' => 0])
            ->assertOk()->assertJsonPath('data.stock', 0);
        $this->getJson('/api/v1/productos/'.PHP_INT_MAX)->assertNotFound();
        $this->assertSame(0, $producto->refresh()->stock);
    }

    public function test_employee_cannot_create_edit_or_delete_catalog_records(): void
    {
        $producto = $this->product();
        $this->withToken(User::factory()->create()->createToken('empleado')->plainTextToken);

        foreach (['categorias' => $producto->categoria_id, 'productos' => $producto->id] as $resource => $id) {
            $path = '/api/v1/'.$resource;
            $this->postJson($path, ['nombre' => 'Intento'])->assertForbidden();
            $this->putJson($path.'/'.$id, ['nombre' => 'Intento'])->assertForbidden();
            $this->patchJson($path.'/'.$id, ['stock' => 99])->assertForbidden();
            $this->deleteJson($path.'/'.$id)->assertForbidden();
        }

        $this->assertModelExists($producto->categoria);
        $this->assertSame(5, $producto->refresh()->stock);
    }

    public function test_administrator_profile_includes_the_role_and_can_set_stock(): void
    {
        $producto = $this->product();
        $admin = User::factory()->administrator()->create();
        $this->withToken($admin->createToken('administrador')->plainTextToken);

        $this->getJson('/api/v1/me')->assertOk()->assertJsonPath('id', $admin->id)
            ->assertJsonPath('role', User::ADMINISTRATOR)->assertJsonMissingPath('password');
        $this->patchJson('/api/v1/productos/'.$producto->id.'/stock', ['stock' => 9])
            ->assertOk()->assertJsonPath('data.stock', 9);
    }

    public function test_demo_seeder_creates_both_roles_with_interactively_supplied_passwords(): void
    {
        foreach (User::whereIn('email', ['administrador@example.test', 'empleado@example.test'])->get() as $existingDemoUser) {
            $existingDemoUser->update(['email' => Str::uuid().'@example.test']);
        }

        $this->artisan('db:seed', ['--class' => DemoUsersSeeder::class])
            ->expectsQuestion('Contraseña para el rol administrador', Str::random(24))
            ->expectsQuestion('Contraseña para el rol empleado', Str::random(24))
            ->assertSuccessful();

        $this->assertDatabaseHas('users', ['email' => 'administrador@example.test', 'role' => User::ADMINISTRATOR]);
        $this->assertDatabaseHas('users', ['email' => 'empleado@example.test', 'role' => User::EMPLOYEE]);
    }

    private function product(): Producto
    {
        $categoria = Categoria::create(['nombre' => 'Alimento', 'tipo_mascota' => 'Perro']);

        return $categoria->productos()->create([
            'nombre' => 'Alimento seco', 'marca' => 'Marca de prueba', 'precio' => '12.40', 'stock' => 5,
        ]);
    }
}

<?php

namespace Database\Seeders;

use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use RuntimeException;

class DemoUsersSeeder extends Seeder
{
    public function run(): void
    {
        $connection = DB::connection();
        $expected = app()->environment('testing') ? 'tienda_mascotas_api_test' : 'tienda_mascotas_api';

        if (! app()->environment(['local', 'testing']) || $connection->getDriverName() !== 'mysql'
            || $connection->scalar('SELECT DATABASE()', [], false) !== $expected) {
            throw new RuntimeException('Las cuentas de demostración requieren la base MySQL local o de pruebas.');
        }

        $accounts = [
            ['name' => 'Administrador de demostración', 'email' => 'administrador@example.test', 'role' => User::ADMINISTRATOR],
            ['name' => 'Empleado de demostración', 'email' => 'empleado@example.test', 'role' => User::EMPLOYEE],
        ];

        if (User::whereIn('email', array_column($accounts, 'email'))->exists()) {
            throw new RuntimeException('Ya existe una cuenta de demostración. No se realizó ningún cambio.');
        }

        foreach ($accounts as &$account) {
            $password = $this->command?->secret('Contraseña para el rol '.$account['role'], false);

            if (! is_string($password) || mb_strlen($password) < 12 || strlen($password) > 72 || str_contains($password, "\0")) {
                throw new RuntimeException('Usa al menos 12 caracteres, hasta 72 bytes y sin bytes nulos.');
            }

            $account['password'] = Hash::make($password);
        }
        unset($account, $password);

        DB::transaction(function () use ($accounts): void {
            foreach ($accounts as $account) {
                (new User)->forceFill($account)->save();
            }
        });
    }
}

<?php

namespace App\Console\Commands;

use App\Models\User;
use Illuminate\Console\Command;
use Illuminate\Database\UniqueConstraintViolationException;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Validator;

class ProvisionAdministrator extends Command
{
    protected $signature = 'usuarios:aprovisionar-administrador';

    protected $description = 'Crea el primer administrador mediante entrada interactiva';

    public function handle(): int
    {
        if (! $this->input->isInteractive() || User::where('role', User::ADMINISTRATOR)->exists()) {
            $this->error('Requiere una terminal interactiva y una base sin administradores.');

            return self::FAILURE;
        }

        $name = $this->ask('Nombre');
        $email = strtolower(trim((string) $this->ask('Correo')));
        $password = $this->secret('Contraseña', false);
        $confirmation = $this->secret('Confirma la contraseña', false);
        $validator = Validator::make(compact('name', 'email', 'password') + [
            'password_confirmation' => $confirmation,
        ], [
            'name' => ['required', 'string', 'max:255'],
            'email' => ['required', 'string', 'email', 'max:191', 'unique:users,email'],
            'password' => ['bail', 'required', 'string', 'min:12', 'regex:/\A[^\x00]{1,72}\z/', 'confirmed'],
        ]);

        if ($validator->fails()) {
            $this->error('Comprueba nombre, correo disponible y contraseña confirmada de 12 caracteres como mínimo y 72 bytes como máximo.');

            return self::FAILURE;
        }

        $hash = Hash::make($password);

        try {
            $created = Cache::lock('provision-administrator', 30)->get(function () use ($name, $email, $hash): bool {
                if (User::where('role', User::ADMINISTRATOR)->exists()) {
                    return false;
                }

                return (new User)->forceFill([
                    'name' => $name,
                    'email' => $email,
                    'password' => $hash,
                    'role' => User::ADMINISTRATOR,
                ])->save();
            });
        } catch (UniqueConstraintViolationException) {
            $created = false;
        }

        if (! $created) {
            $this->error('Ya existe un administrador, una cuenta con ese correo o un aprovisionamiento en curso.');

            return self::FAILURE;
        }

        $this->info('Administrador aprovisionado.');

        return self::SUCCESS;
    }
}

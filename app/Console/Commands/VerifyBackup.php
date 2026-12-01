<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;

class VerifyBackup extends Command
{
    protected $signature = 'respaldos:verificar-integridad {archivo} {--sha256= : SHA-256 registrado durante la subida}';

    protected $description = 'Comprueba la huella SHA-256 de un respaldo cifrado local';

    public function handle(): int
    {
        $path = (string) $this->argument('archivo');
        $expected = strtolower((string) $this->option('sha256'));

        if (! preg_match('/\A[a-f0-9]{64}\z/', $expected) || ! is_file($path) || ! is_readable($path)) {
            $this->error('Indica un archivo local legible y su SHA-256 esperado.');

            return self::FAILURE;
        }

        $actual = @hash_file('sha256', $path);
        if ($actual === false || ! hash_equals($expected, $actual)) {
            $this->error('El archivo no coincide con el SHA-256 registrado.');

            return self::FAILURE;
        }

        $this->info('SHA-256 verificado.');

        return self::SUCCESS;
    }
}

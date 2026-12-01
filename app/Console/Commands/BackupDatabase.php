<?php

namespace App\Console\Commands;

use App\Services\BackblazeStorage;
use App\Services\DatabaseBackup;
use Illuminate\Console\Command;
use Throwable;

class BackupDatabase extends Command
{
    protected $signature = 'respaldos:base-datos {--database= : Nombre exacto de la base de origen}';

    protected $description = 'Cifra y guarda un respaldo de MariaDB en Backblaze B2';

    public function handle(DatabaseBackup $backup, BackblazeStorage $storage): int
    {
        try {
            $result = $backup->run((string) $this->option('database'), $storage);
        } catch (Throwable) {
            $this->error('Respaldo fallido. Comprueba la configuración, permisos, conectividad y disponibilidad del bloqueo.');

            return self::FAILURE;
        }

        $this->info("Respaldo confirmado: {$result['key']} ({$result['bytes']} bytes)");
        $this->line("Versión: {$result['version']}");
        $this->line("SHA-256: {$result['sha256']}");

        return self::SUCCESS;
    }
}

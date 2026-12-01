<?php

namespace App\Services;

use Illuminate\Support\Facades\Process;
use Illuminate\Support\Str;
use RuntimeException;

class DatabaseBackup
{
    private const MAX_BYTES = 50 * 1024 * 1024;

    private const EXCLUDED_ROWS = [
        'sessions', 'cache', 'cache_locks', 'personal_access_tokens', 'password_reset_tokens',
        'jobs', 'job_batches', 'failed_jobs',
    ];

    private const PIPELINE = <<<'BASH'
        exec 2>/dev/null
        output=$1
        limit=$2
        recipient=$3
        dump=$4
        age=$5
        options=$6
        shift 6
        "$dump" "--defaults-file=$options" "$@" | gzip -c | "$age" --encrypt --recipient "$recipient" | head -c "$limit" > "$output"
        BASH;

    /** @return array{key: string, version: string, sha256: string, bytes: int} */
    public function run(string $database, BackblazeStorage $storage): array
    {
        $settings = config('backup.database');
        $recipient = config('backup.recipient');

        if (config('backup.enabled') !== true || ! preg_match('/\A[a-zA-Z0-9_][a-zA-Z0-9_-]{0,63}\z/', $database)
            || $database !== ($settings['name'] ?? null) || ! is_string($recipient)
            || ! preg_match('/\Aage1[023456789acdefghjklmnpqrstuvwxyz]{58}\z/', $recipient)) {
            throw new RuntimeException('Configuración de respaldo inválida.');
        }

        $defaults = $this->connectionOptions($settings);
        $storage->assertConfigured();
        $workRoot = storage_path('framework');
        $directory = $workRoot.'/b2-'.Str::uuid();
        $options = $directory.'/mariadb.cnf';
        $archive = $directory.'/database.sql.gz.age';
        $permissions = umask(0077);
        $lock = null;
        $created = false;

        try {
            $lock = @fopen($workRoot.'/b2-backup.lock', 'c');
            if ($lock === false || ! flock($lock, LOCK_EX | LOCK_NB)) {
                throw new RuntimeException('El respaldo ya está en ejecución o su bloqueo no está disponible.');
            }
            $created = @mkdir($directory, 0700);
            if (! $created || @file_put_contents($options, $defaults, LOCK_EX) !== strlen($defaults)) {
                throw new RuntimeException('No se pudo preparar el directorio privado.');
            }

            $this->export($database, $recipient, $options, $archive);
            if (! @unlink($options)) {
                throw new RuntimeException('No se pudo retirar la configuración temporal de MariaDB.');
            }

            $bytes = filesize($archive);
            $sha256 = hash_file('sha256', $archive);
            $header = "age-encryption.org/v1\n";
            if ($bytes === false || $bytes > self::MAX_BYTES || $sha256 === false
                || file_get_contents($archive, length: strlen($header)) !== $header) {
                throw new RuntimeException('El respaldo está vacío o excede el límite.');
            }

            $key = 'respaldos/'.now('UTC')->format('Ymd\THis\Z').'-'.Str::uuid().'.sql.gz.age';
            $version = $storage->upload($key, $archive, $sha256, $bytes);

            return ['key' => $key, 'version' => $version, 'sha256' => $sha256, 'bytes' => $bytes];
        } finally {
            try {
                if ($created) {
                    foreach ([$options, $archive] as $temporaryFile) {
                        if (is_file($temporaryFile)) {
                            @unlink($temporaryFile);
                        }
                    }
                    if (! @rmdir($directory)) {
                        throw new RuntimeException('No se pudo limpiar el directorio privado del respaldo.');
                    }
                }
            } finally {
                if (is_resource($lock)) {
                    fclose($lock);
                }
                umask($permissions);
            }
        }
    }

    /** @param array{host: mixed, port: mixed, name: mixed, user: mixed, password: mixed, ca: mixed} $settings */
    private function connectionOptions(array $settings): string
    {
        $port = filter_var($settings['port'], FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 65535]]);
        $options = [
            'host' => $settings['host'],
            'user' => $settings['user'],
            'password' => $settings['password'],
            'ssl-ca' => $settings['ca'],
        ];
        $file = "[client]\nprotocol=tcp\nport=$port\nssl\nssl-verify-server-cert\n";
        foreach ($options as $name => $value) {
            if (! is_string($value) || $value === '' || preg_match('/[\x00-\x1f\x7f]/', $value)) {
                throw new RuntimeException('Configuración de MariaDB inválida.');
            }

            $file .= $name.'="'.strtr($value, ['\\' => '\\\\', '"' => '\\"'])."\"\n";
        }
        if ($port === false || ! is_file($settings['ca']) || ! is_readable($settings['ca'])) {
            throw new RuntimeException('Puerto o CA de MariaDB inválidos.');
        }

        return $file;
    }

    private function export(string $database, string $recipient, string $options, string $archive): void
    {
        $arguments = [
            '--single-transaction', '--quick', '--skip-lock-tables', '--skip-add-locks', '--skip-triggers',
            '--skip-comments', '--hex-blob',
        ];
        foreach (self::EXCLUDED_ROWS as $table) {
            $arguments[] = "--ignore-table-data=$database.$table";
        }

        $bash = config('backup.bash');
        $result = Process::timeout(165)->quietly()->env(['BASH_ENV' => false, 'ENV' => false, 'MYSQL_PWD' => false])->run([
            $bash, '-c', 'exec timeout --kill-after=5s 150s "$@"', 'backup',
            $bash, '-o', 'pipefail', '-c', self::PIPELINE, 'backup',
            $archive, (string) (self::MAX_BYTES + 1), $recipient, config('backup.dump'), config('backup.age'), $options,
            ...$arguments, $database,
        ]);

        if ($result->failed() || ! is_file($archive)) {
            throw new RuntimeException('Falló la exportación, compresión o cifrado.');
        }
    }
}

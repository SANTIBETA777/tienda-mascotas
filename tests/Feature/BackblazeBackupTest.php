<?php

namespace Tests\Feature;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use App\Services\BackblazeStorage;
use App\Services\DatabaseBackup;
use Aws\CommandInterface;
use Aws\MockHandler;
use Aws\Result;
use Aws\S3\Exception\S3Exception;
use Aws\S3\S3Client;
use GuzzleHttp\Psr7\Response;
use Illuminate\Filesystem\AwsS3V3Adapter;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\File;
use Illuminate\Support\Facades\Process;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
use PHPUnit\Framework\Attributes\Group;
use Tests\Support\TestDatabaseGuard;
use Tests\TestCase;

class BackblazeBackupTest extends TestCase
{
    private string $workspace;

    protected function setUp(): void
    {
        parent::setUp();

        $this->workspace = sys_get_temp_dir().'/tienda-b2-test-'.Str::uuid();
        File::makeDirectory($this->workspace.'/framework', 0700, true);
        $this->app->useStoragePath($this->workspace);

        config([
            'filesystems.disks.backblaze.region' => 'us-west-004',
            'filesystems.disks.backblaze.endpoint' => 'https://s3.us-west-004.backblazeb2.com',
            'filesystems.disks.backblaze.bucket' => 'tienda-b2-test',
            'filesystems.disks.backblaze.key' => 'fixture-key',
            'filesystems.disks.backblaze.secret' => 'fixture-secret',
        ]);
    }

    protected function tearDown(): void
    {
        if (isset($this->workspace)) {
            File::deleteDirectory($this->workspace);
        }

        parent::tearDown();
    }

    public function test_the_verify_probe_deletes_the_exact_version_and_checks_its_absence(): void
    {
        $this->mockS3(
            function (CommandInterface $command): Result {
                $this->assertSame('PutObject', $command->getName());
                $this->assertMatchesRegularExpression('/^verificacion\/[a-f0-9-]+[.]txt$/', $command['Key']);
                $this->assertSame(hash('sha256', $command['Body']), $command['Metadata']['sha256']);

                return new Result(['VersionId' => 'fixture-version', '@metadata' => ['statusCode' => 200]]);
            },
            function (CommandInterface $command): Result {
                $this->assertSame('GetObject', $command->getName());
                $this->assertSame('fixture-version', $command['VersionId']);
                $body = 'Verificación académica de almacenamiento';

                return new Result(['Body' => $body, 'Metadata' => ['sha256' => hash('sha256', $body)]]);
            },
            function (CommandInterface $command): Result {
                $this->assertSame('DeleteObject', $command->getName());
                $this->assertSame('fixture-version', $command['VersionId']);

                return new Result(['@metadata' => ['statusCode' => 204]]);
            },
            function (CommandInterface $command): S3Exception {
                $this->assertSame('HeadObject', $command->getName());
                $this->assertSame('fixture-version', $command['VersionId']);

                return new S3Exception('Fixture', $command, ['response' => new Response(404)]);
            },
        );
        $this->assertTrue(app(BackblazeStorage::class)->verify());
    }

    public function test_the_dedicated_disk_builds_an_s3_client_with_verified_tls(): void
    {
        $client = Storage::disk('backblaze')->getClient();

        $this->assertSame('https://s3.us-west-004.backblazeb2.com', (string) $client->getEndpoint());
        $this->assertSame('us-west-004', $client->getRegion());
        $this->assertTrue(config('filesystems.disks.backblaze.http.verify'));
        $this->assertFalse(config('filesystems.disks.backblaze.http.allow_redirects'));
    }

    public function test_the_command_is_disabled_and_rejects_an_unexpected_database_before_exporting(): void
    {
        Process::fake();
        Storage::shouldReceive('disk')->never();
        config(['backup.enabled' => false]);

        $this->artisan('respaldos:base-datos', ['--database' => TestDatabaseGuard::DATABASE])->assertFailed();

        $this->configureExport();
        $this->artisan('respaldos:base-datos', ['--database' => 'otro_esquema'])->assertFailed();
        Process::assertNothingRan();
    }

    public function test_an_invalid_endpoint_and_an_active_lock_prevent_export(): void
    {
        $this->configureExport();
        Process::fake();
        Storage::shouldReceive('disk')->never();

        config(['filesystems.disks.backblaze.endpoint' => 'https://unrelated.example.test']);
        $this->artisan('respaldos:base-datos', ['--database' => TestDatabaseGuard::DATABASE])->assertFailed();

        config(['filesystems.disks.backblaze.endpoint' => 'https://s3.us-west-004.backblazeb2.com']);
        $lock = fopen($this->workspace.'/framework/b2-backup.lock', 'c');
        $this->assertTrue(flock($lock, LOCK_EX | LOCK_NB));
        try {
            $this->artisan('respaldos:base-datos', ['--database' => TestDatabaseGuard::DATABASE])->assertFailed();
            Process::assertNothingRan();
        } finally {
            fclose($lock);
        }
    }

    public function test_failed_export_or_upload_cleans_the_workspace_and_keeps_details_private(): void
    {
        $this->configureExport();
        Process::fake([Process::result(errorOutput: 'synthetic-private-error', exitCode: 1)]);
        $this->artisan('respaldos:base-datos', ['--database' => TestDatabaseGuard::DATABASE])
            ->doesntExpectOutputToContain('synthetic-private-error')->assertFailed();
        $this->assertSame([], File::directories($this->workspace.'/framework'));

        Process::fake(function ($process) {
            file_put_contents($process->command[10], "age-encryption.org/v1\nsynthetic encrypted output");

            return Process::result();
        });
        $this->mockS3(function (CommandInterface $command): S3Exception {
            $this->assertSame('PutObject', $command->getName());

            return new S3Exception('synthetic-private-error', $command, ['response' => new Response(503)]);
        });
        $this->artisan('respaldos:base-datos', ['--database' => TestDatabaseGuard::DATABASE])
            ->doesntExpectOutputToContain('synthetic-private-error')->assertFailed();
        $this->assertSame([], File::directories($this->workspace.'/framework'));
    }

    #[Group('b2-restore')]
    public function test_a_tls_dump_can_be_decrypted_and_restored_in_an_empty_isolated_schema(): void
    {
        $fixtures = getenv('TIENDA_B2_FIXTURE_DIR');
        if ($fixtures === false) {
            $this->markTestSkipped('Requiere las herramientas y la instancia MariaDB TLS desechable de B2.');
        }

        $this->assertSame('127.0.0.1', config('database.connections.mysql.host'));
        $this->assertSame((int) getenv('TIENDA_B2_FIXTURE_PORT'), (int) config('database.connections.mysql.port'));
        $this->assertNotSame(3306, (int) config('database.connections.mysql.port'));
        $this->assertStringContainsString('MariaDB', DB::selectOne('select version() as version')->version);

        $user = User::factory()->create();
        $user->createToken('synthetic');
        $category = Categoria::create(['nombre' => 'Respaldo de prueba', 'tipo_mascota' => 'Perro']);
        $product = Producto::create([
            'nombre' => 'Producto de respaldo', 'marca' => 'Fixture', 'precio' => '12.00',
            'stock' => 3, 'categoria_id' => $category->id,
        ]);
        DB::table('movimientos_inventario')->insert([
            'producto_id' => $product->id, 'producto_nombre' => $product->nombre,
            'tipo' => 'entrada', 'cantidad' => 3, 'motivo' => 'Fixture', 'usuario_id' => $user->id,
        ]);
        DB::table('sessions')->insert(['id' => 'synthetic-session', 'payload' => 'session-fixture', 'last_activity' => 1]);
        DB::table('cache')->insert(['key' => 'synthetic-cache', 'value' => 'cache-fixture', 'expiration' => 1]);

        $identity = $this->workspace.'/identity';
        $age = getenv('TIENDA_B2_AGE');
        Process::quietly()->run([getenv('TIENDA_B2_KEYGEN'), '-o', $identity])->throw();
        $recipient = trim(Process::run([getenv('TIENDA_B2_KEYGEN'), '-y', $identity])->throw()->output());

        config([
            'backup.enabled' => true,
            'backup.recipient' => $recipient,
            'backup.bash' => getenv('TIENDA_B2_BASH'),
            'backup.dump' => getenv('TIENDA_B2_DUMP'),
            'backup.age' => $age,
            'backup.database' => [
                'host' => '127.0.0.1',
                'port' => (int) getenv('TIENDA_B2_FIXTURE_PORT'),
                'name' => TestDatabaseGuard::DATABASE,
                'user' => 'backup_test',
                'password' => 'synthetic-backup-only',
                'ca' => $fixtures.'/ca.pem',
            ],
        ]);
        $encrypted = $this->workspace.'/fixture.sql.gz.age';
        $this->mockS3(function (CommandInterface $command) use ($encrypted): Result {
            $this->assertSame('PutObject', $command->getName());
            $this->assertStringStartsWith('respaldos/', $command['Key']);
            $this->assertStringEndsWith('.sql.gz.age', $command['Key']);
            $this->assertTrue(rewind($command['Body']));
            $this->assertSame($command['ContentLength'], file_put_contents($encrypted, $command['Body']));
            $this->assertSame(filesize($encrypted), $command['ContentLength']);
            $this->assertSame(hash_file('sha256', $encrypted), $command['Metadata']['sha256']);

            return new Result(['VersionId' => 'fixture-version', '@metadata' => ['statusCode' => 200]]);
        });

        $result = app(DatabaseBackup::class)->run(TestDatabaseGuard::DATABASE, app(BackblazeStorage::class));
        $this->assertSame('fixture-version', $result['version']);
        $this->assertSame(hash_file('sha256', $encrypted), $result['sha256']);
        $this->artisan('respaldos:verificar-integridad', ['archivo' => $encrypted, '--sha256' => $result['sha256']])
            ->assertSuccessful();
        $this->artisan('respaldos:verificar-integridad', ['archivo' => $encrypted, '--sha256' => str_repeat('0', 64)])
            ->assertFailed();
        $this->assertStringStartsWith('age-encryption.org/v1', file_get_contents($encrypted));
        $this->assertSame([], File::directories($this->workspace.'/framework'));

        $gzip = $this->workspace.'/restored.sql.gz';
        Process::quietly()->run([$age, '--decrypt', '-i', $identity, '-o', $gzip, $encrypted])->throw();
        $dump = gzdecode(file_get_contents($gzip));
        $this->assertIsString($dump);
        $this->assertStringNotContainsString('session-fixture', $dump);
        $this->assertStringNotContainsString('cache-fixture', $dump);
        $this->assertStringNotContainsString('synthetic-backup-only', $dump);

        $restore = [
            getenv('TIENDA_B2_MARIA'),
            '--no-defaults', '--protocol=tcp', '--host=127.0.0.1',
            '--port='.getenv('TIENDA_B2_FIXTURE_PORT'), '--ssl-verify-server-cert', '--ssl-ca='.$fixtures.'/ca.pem',
            '--user=restore_test', '--batch', '--skip-column-names', 'tienda_b2_restore_test',
        ];
        $password = ['MYSQL_PWD' => 'synthetic-restore-only'];
        $this->assertSame('', trim(Process::env($password)->input('SHOW TABLES;')->run($restore)->throw()->output()));
        Process::env($password)->input($dump)->quietly()->run($restore)->throw();

        $query = <<<'SQL'
            SELECT CONCAT(p.nombre, ':', c.nombre, ':', p.stock)
                FROM productos p JOIN categorias c ON c.id = p.categoria_id;
            SELECT CONCAT(m.tipo, ':', m.cantidad) FROM movimientos_inventario m
                JOIN productos p ON p.id = m.producto_id JOIN users u ON u.id = m.usuario_id;
            SELECT CONCAT((SELECT COUNT(*) FROM sessions), ':', (SELECT COUNT(*) FROM cache), ':',
                (SELECT COUNT(*) FROM personal_access_tokens), ':', (SELECT COUNT(*) FROM cache_locks), ':',
                (SELECT COUNT(*) FROM password_reset_tokens), ':', (SELECT COUNT(*) FROM jobs), ':',
                (SELECT COUNT(*) FROM job_batches), ':', (SELECT COUNT(*) FROM failed_jobs));
            SQL;
        $this->assertSame(
            ['Producto de respaldo:Respaldo de prueba:3', 'entrada:3', '0:0:0:0:0:0:0:0'],
            preg_split('/\R/', trim(Process::env($password)->input($query)->run($restore)->throw()->output())),
        );
    }

    private function configureExport(): void
    {
        $ca = $this->workspace.'/fixture-ca.pem';
        file_put_contents($ca, 'Synthetic CA fixture');
        config([
            'backup.enabled' => true,
            'backup.recipient' => 'age1'.str_repeat('q', 58),
            'backup.database' => [
                'host' => '127.0.0.1', 'port' => 3306, 'name' => TestDatabaseGuard::DATABASE,
                'user' => 'fixture', 'password' => 'synthetic-password', 'ca' => $ca,
            ],
        ]);
    }

    private function mockS3(callable ...$responses): void
    {
        $handler = new MockHandler;
        $handler->append(...$responses);
        $client = new S3Client([
            'region' => 'us-west-004',
            'endpoint' => config('filesystems.disks.backblaze.endpoint'),
            'version' => 'latest',
            'credentials' => ['key' => 'fixture-key', 'secret' => 'fixture-secret'],
            'handler' => $handler,
        ]);
        $adapter = $this->mock(AwsS3V3Adapter::class);
        $adapter->shouldReceive('getClient')->andReturn($client);
        Storage::shouldReceive('disk')->with('backblaze')->andReturn($adapter);
    }
}

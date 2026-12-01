<?php

use Aws\S3\Exception\S3Exception;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

ini_set('display_errors', '0');
ini_set('log_errors', '0');
ini_set('zend.exception_ignore_args', '1');
umask(0077);

$report = ['ok' => false, 'checks' => []];
$stage = 'preparacion';

function expect(bool $condition): void
{
    if (! $condition) {
        throw new RuntimeException;
    }
}

function anonymousHead(string $url): array
{
    $curl = curl_init($url);
    curl_setopt_array($curl, [
        CURLOPT_NOBODY => true,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_SSL_VERIFYPEER => true,
        CURLOPT_SSL_VERIFYHOST => 2,
        CURLOPT_CONNECTTIMEOUT => 5,
        CURLOPT_TIMEOUT => 15,
    ]);

    $success = curl_exec($curl) !== false;

    return [
        'http' => curl_getinfo($curl, CURLINFO_RESPONSE_CODE),
        'tls_verify_result' => curl_getinfo($curl, CURLINFO_SSL_VERIFYRESULT),
        'transport_ok' => $success,
    ];
}

try {
    expect(PHP_SAPI === 'cli' && count($argv) === 4 && extension_loaded('curl'));
    [$script, $workspace, $bucket, $region] = $argv;
    expect((bool) preg_match('/\A[a-z0-9][a-z0-9-]{4,61}[a-z0-9]\z/', $bucket));
    expect((bool) preg_match('/\A[a-z]{2}-[a-z]+-[0-9]{3}\z/', $region));
    $source = $workspace.'/synthetic.sql.gz.age';
    $destination = $workspace.'/downloaded.sql.gz.age';
    expect(is_file($source) && ! file_exists($destination) && filesize($source) <= 1024 * 1024);
    $archive = file_get_contents($source);
    expect(is_string($archive) && str_starts_with($archive, "age-encryption.org/v1\n"));

    $stage = 'credenciales';
    $credentials = json_decode(fgets(STDIN, 4096) ?: '', true, flags: JSON_THROW_ON_ERROR);
    expect(is_array($credentials) && is_string($credentials['id'] ?? null) && is_string($credentials['key'] ?? null));
    expect((bool) preg_match('~\A[A-Za-z0-9_+.=/\-]{8,256}\z~', $credentials['id']));
    expect((bool) preg_match('~\A[A-Za-z0-9_+.=/\-]{8,256}\z~', $credentials['key']));

    $stage = 'disco';
    require dirname(__DIR__).'/vendor/autoload.php';
    $app = require dirname(__DIR__).'/bootstrap/app.php';
    expect(! $app->configurationIsCached());
    $app->useEnvironmentPath($workspace)->loadEnvironmentFrom('isolated-b2.env');
    $app->useStoragePath($workspace.'/storage');
    $app->make(Kernel::class)->bootstrap();
    $endpoint = "https://s3.$region.backblazeb2.com";
    config([
        'backup.enabled' => false,
        'filesystems.disks.backblaze.region' => $region,
        'filesystems.disks.backblaze.bucket' => $bucket,
        'filesystems.disks.backblaze.endpoint' => $endpoint,
        'filesystems.disks.backblaze.key' => $credentials['id'],
        'filesystems.disks.backblaze.secret' => $credentials['key'],
        'filesystems.disks.backblaze.http.timeout' => 20,
    ]);
    unset($credentials);

    $client = Storage::disk('backblaze')->getClient();

    foreach (['probe.txt' => 'Verificación académica de almacenamiento', 'backup.sql.gz.age' => $archive] as $name => $payload) {
        $object = ['Bucket' => $bucket, 'Key' => 'verificacion/'.Str::uuid().'/'.$name];
        $version = null;
        $hash = hash('sha256', $payload);
        $report['checks'][$name] = ['object' => $object['Key'], 'sha256' => $hash];
        $evidence = &$report['checks'][$name];

        try {
            $stage = "$name:subida";
            $put = $client->putObject($object + [
                'Body' => $payload,
                'ContentLength' => strlen($payload),
                'ContentType' => $name === 'probe.txt' ? 'text/plain' : 'application/octet-stream',
                'Metadata' => ['sha256' => $hash],
            ]);
            $evidence['upload_http'] = $put['@metadata']['statusCode'];
            $version = $put['VersionId'];
            expect(is_string($version) && $version !== '');
            $evidence['version'] = $version;
            expect($evidence['upload_http'] === 200);

            $stage = "$name:descarga";
            $get = $client->getObject($object + ['VersionId' => $version]);
            $download = (string) $get['Body'];
            $evidence['download_http'] = $get['@metadata']['statusCode'];
            $evidence['sse'] = $get['ServerSideEncryption'] ?? $put['ServerSideEncryption'] ?? null;
            $evidence['bytes'] = strlen($download);
            $evidence['sha256_match'] = hash_equals($hash, hash('sha256', $download))
                && hash_equals($hash, $get['Metadata']['sha256'] ?? '');
            expect($evidence['download_http'] === 200 && $evidence['sha256_match'] && $evidence['sse'] === 'AES256');

            $stage = "$name:acceso_anonimo";
            $evidence['anonymous'] = anonymousHead("$endpoint/$bucket/".$object['Key']);
            expect($evidence['anonymous']['transport_ok'] && $evidence['anonymous']['tls_verify_result'] === 0
                && in_array($evidence['anonymous']['http'], [401, 403], true));

            if ($name === 'backup.sql.gz.age') {
                $stage = "$name:guardar_recuperado";
                expect(file_put_contents($destination, $download, LOCK_EX) === strlen($download));
            }
        } finally {
            try {
                if (is_string($version) && $version !== '') {
                    $delete = $client->deleteObject($object + ['VersionId' => $version]);
                    $evidence['delete_http'] = $delete['@metadata']['statusCode'];
                }
                $list = $client->listObjectVersions(['Bucket' => $bucket, 'Prefix' => $object['Key']]);
                $evidence['list_http'] = $list['@metadata']['statusCode'];
                $remaining = array_filter(array_merge($list['Versions'] ?? [], $list['DeleteMarkers'] ?? []),
                    fn (array $entry): bool => ($entry['Key'] ?? null) === $object['Key']);
                $evidence['remaining_versions'] = count($remaining);
                if ($version !== null) {
                    expect(($evidence['delete_http'] ?? null) === 204);
                }
                expect($evidence['list_http'] === 200 && $evidence['remaining_versions'] === 0
                    && ! ($list['IsTruncated'] ?? false));
                $evidence['cleanup'] = true;
            } catch (Throwable $cleanupError) {
                $evidence['cleanup'] = false;
                if ($cleanupError instanceof S3Exception) {
                    $evidence['cleanup_http'] = $cleanupError->getStatusCode();
                    $code = $cleanupError->getAwsErrorCode();
                    if (is_string($code) && preg_match('/\A[a-zA-Z0-9_-]{1,64}\z/', $code)) {
                        $evidence['cleanup_code'] = $code;
                    }
                }
            }
        }
        $stage = "$name:limpieza";
        expect($evidence['cleanup'] === true);
        unset($evidence);
    }

    $report['ok'] = true;
} catch (Throwable $failure) {
    $report['stage'] = $stage;
    if ($failure instanceof S3Exception) {
        $report['http'] = $failure->getStatusCode();
        $error = $failure->getAwsErrorCode();
        if (is_string($error) && preg_match('/\A[a-zA-Z0-9_-]{1,64}\z/', $error)) {
            $report['provider_code'] = $error;
        }
    }
}

echo json_encode($report, JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR), PHP_EOL;
exit($report['ok'] ? 0 : 1);

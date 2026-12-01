<?php

namespace App\Services;

use Aws\S3\Exception\S3Exception;
use Aws\S3\S3Client;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
use RuntimeException;

class BackblazeStorage
{
    public function assertConfigured(): void
    {
        $config = config('filesystems.disks.backblaze');
        $region = $config['region'];

        if (! is_string($region) || ! preg_match('/\A[a-z0-9-]+\z/', $region)
            || $config['endpoint'] !== "https://s3.$region.backblazeb2.com"
            || ! is_string($config['bucket']) || ! preg_match('/\A[a-z0-9][a-z0-9-]{4,62}\z/', $config['bucket'])
            || ! is_string($config['key']) || $config['key'] === ''
            || ! is_string($config['secret']) || $config['secret'] === '') {
            throw new RuntimeException('Configuración de Backblaze inválida.');
        }
    }

    public function upload(string $key, string $archive, string $sha256, int $bytes): string
    {
        $this->assertConfigured();
        $stream = fopen($archive, 'rb');
        if ($stream === false) {
            throw new RuntimeException('No se pudo abrir el respaldo cifrado.');
        }

        try {
            $result = $this->client()->putObject([
                'Bucket' => config('filesystems.disks.backblaze.bucket'),
                'Key' => $key,
                'Body' => $stream,
                'ContentLength' => $bytes,
                'ContentType' => 'application/octet-stream',
                'Metadata' => ['sha256' => $sha256],
            ]);
            if ($result['@metadata']['statusCode'] !== 200 || ! is_string($result['VersionId']) || $result['VersionId'] === '') {
                throw new RuntimeException('Backblaze no confirmó la versión del respaldo.');
            }

            return $result['VersionId'];
        } finally {
            if (is_resource($stream)) {
                fclose($stream);
            }
        }
    }

    public function verify(): bool
    {
        $this->assertConfigured();
        $client = $this->client();
        $object = ['Bucket' => config('filesystems.disks.backblaze.bucket'), 'Key' => 'verificacion/'.Str::uuid().'.txt'];
        $payload = 'Verificación académica de almacenamiento';
        $sha256 = hash('sha256', $payload);
        $result = $client->putObject($object + [
            'Body' => $payload,
            'ContentType' => 'text/plain',
            'Metadata' => ['sha256' => $sha256],
        ]);
        if (! is_string($result['VersionId']) || $result['VersionId'] === '') {
            return false;
        }
        $version = $object + ['VersionId' => $result['VersionId']];

        try {
            $download = $client->getObject($version);
            $matches = $result['@metadata']['statusCode'] === 200
                && hash_equals($sha256, (string) ($download['Metadata']['sha256'] ?? ''))
                && hash_equals($sha256, hash('sha256', (string) $download['Body']));
        } finally {
            $deleted = $client->deleteObject($version);
        }

        if ($deleted['@metadata']['statusCode'] !== 204) {
            return false;
        }
        try {
            $client->headObject($version);
        } catch (S3Exception $exception) {
            return $matches && $exception->getStatusCode() === 404;
        }

        return false;
    }

    private function client(): S3Client
    {
        return Storage::disk('backblaze')->getClient();
    }
}

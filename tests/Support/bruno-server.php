<?php

use Illuminate\Contracts\Http\Kernel;
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Bootstrap\LoadConfiguration;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\File;
use Tests\Support\TestDatabaseGuard;

require dirname(__DIR__, 2).'/vendor/autoload.php';

$request = Request::capture();

if (PHP_SAPI !== 'cli-server' || $request->server('REMOTE_ADDR') !== '127.0.0.1') {
    (new JsonResponse(['message' => 'Local test server only.'], 403))->send();

    return;
}

$isReadinessCheck = $request->isMethod('GET') && $request->is('__bruno/ready');
$isApiRequest = $request->is('api/v1/*')
    || ($request->isMethod('GET') && $request->is('api/v2/productos'));
$runId = $request->header('X-Bruno-Run', '');

if (! $isReadinessCheck && (! $isApiRequest || preg_match('/\A[a-z0-9]{16,40}\z/', $runId) !== 1)) {
    (new JsonResponse(['message' => 'A Bruno test run is required.'], 400))->send();

    return;
}

$app = require dirname(__DIR__, 2).'/bootstrap/app.php';
$app->loadEnvironmentFrom('.env.testing');
$app->instance('request', $request);

$rateLimitPath = $app->storagePath('framework/cache/bruno/'.$runId);

if (! $isReadinessCheck) {
    $app->afterBootstrapping(LoadConfiguration::class, static function (Application $app) use ($rateLimitPath): void {
        $app['config']->set([
            'cache.limiter' => 'bruno-rate-limits',
            'cache.stores.bruno-rate-limits' => [
                'driver' => 'file',
                'path' => $rateLimitPath,
            ],
        ]);
    });
}

$kernel = $app->make(Kernel::class);
$kernel->bootstrap();

try {
    $connection = TestDatabaseGuard::verify($app);
} catch (RuntimeException $exception) {
    (new JsonResponse(['message' => $exception->getMessage()], 503))->send();

    return;
}

if ($isReadinessCheck) {
    (new JsonResponse(['database' => $connection->getDatabaseName()]))->send();

    return;
}

// Registration is the only fixture without a delete endpoint.
$rollBackRegistration = $request->isMethod('POST') && $request->is('api/v1/register');

if ($rollBackRegistration) {
    $connection->beginTransaction();
}

try {
    $response = $kernel->handle($request);
} finally {
    if ($rollBackRegistration) {
        $connection->rollBack();
    }
}

if ($request->isMethod('POST') && $request->is('api/v1/logout')
    && $request->header('X-Bruno-Finish') === '1' && $response->getStatusCode() === 204) {
    File::deleteDirectory($rateLimitPath);
}

$response->send();
$kernel->terminate($request, $response);

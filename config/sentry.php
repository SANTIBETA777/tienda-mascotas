<?php

use App\Services\OperationalTelemetry;

return [
    'dsn' => env('APP_ENV') === 'production' ? env('SENTRY_LARAVEL_DSN') : null,
    'environment' => env('APP_ENV'),
    'release' => env('SENTRY_RELEASE'),
    'send_default_pii' => false,
    'send_client_reports' => false,
    'default_integrations' => false,
    'max_breadcrumbs' => 0,
    'context_lines' => 0,
    'enable_tracing' => false,
    'traces_sample_rate' => 0.0,
    'profiles_sample_rate' => 0.0,
    'enable_logs' => false,
    'enable_metrics' => false,
    'spotlight' => false,
    'http_connect_timeout' => 1.0,
    'http_timeout' => 2.0,
    'http_ssl_verify_peer' => true,
    'tracing' => ['default_integrations' => false],
    'before_send' => [OperationalTelemetry::class, 'filterSentryEvent'],
];

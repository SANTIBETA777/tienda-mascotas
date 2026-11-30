<?php

use App\Services\OperationalTelemetry;

return [
    'dsn' => env('SENTRY_LARAVEL_DSN'),
    'send_default_pii' => false,
    'traces_sample_rate' => 0.0,
    'before_send' => [OperationalTelemetry::class, 'filterSentryEvent'],
];

<?php

namespace App\Logging;

use DateTimeImmutable;
use DateTimeZone;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Route;
use Monolog\Handler\AbstractHandler;
use Monolog\Level;
use Monolog\LogRecord;
use Throwable;

class BetterStackHandler extends AbstractHandler
{
    public const MAX_EVENTS_PER_HOUR = 600;

    public function handle(LogRecord $record): bool
    {
        if ($this->isHandling($record)) {
            $this->record($record);
        }

        return false;
    }

    public function sendProbe(): bool
    {
        return $this->record(new LogRecord(new DateTimeImmutable, 'better_stack', Level::Info, 'integracion.academica')) === true;
    }

    private function record(LogRecord $record): ?bool
    {
        try {
            $payload = $this->payload($record);
            if ($payload === null || ! $this->reserveBudget()) {
                return null;
            }

            Log::channel('api_telemetry_local')->getLogger()
                ->info($payload['message'], array_diff_key($payload, ['message' => true]));

            $url = config('services.better_stack.logs_url');
            $token = config('services.better_stack.source_token');
            if (! is_string($url) || ! preg_match('~\Ahttps://s[0-9]+\.[a-z0-9-]+(?:\.[a-z0-9-]+)*\.betterstackdata\.com/?\z~i', $url)
                || ! is_string($token) || ! preg_match('~\A[A-Za-z0-9._\x7e+/-]{1,256}={0,4}\z~', $token)) {
                return null;
            }

            return Http::withToken($token)->withOptions(['verify' => true])
                ->connectTimeout(1)->timeout(2)->withoutRedirecting()
                ->post($url, $payload)->status() === 202;
        } catch (Throwable) {
            return false;
        }
    }

    /** @return array{dt: string, message: string, method?: string, route?: string, status?: int}|null */
    private function payload(LogRecord $record): ?array
    {
        $payload = [
            'dt' => $record->datetime->setTimezone(new DateTimeZone('UTC'))->format(DATE_ATOM),
            'message' => $record->message,
        ];

        if ($record->message === 'integracion.academica') {
            return $payload;
        }

        $method = $record->context['method'] ?? null;
        $uri = $record->context['route'] ?? null;
        $status = $record->context['status'] ?? null;
        if ($record->message !== 'api.request' || ! is_string($method) || ! is_int($status)
            || $status < 100 || $status > 599 || ! is_string($uri) || strlen($uri) > 120
            || ! str_starts_with($uri, 'api/v1/')) {
            return null;
        }

        foreach (Route::getRoutes() as $route) {
            if ($route->uri() === $uri && in_array($method, $route->methods(), true)) {
                return $payload + ['method' => $method, 'route' => $uri, 'status' => $status];
            }
        }

        return null;
    }

    private function reserveBudget(): bool
    {
        $cache = Cache::store('file');
        $key = 'operational-logs:budget';

        return $cache->lock($key.':lock', 5)->get(function () use ($cache, $key): bool {
            $hour = now()->utc()->format('Y-m-d-H');
            $budget = $cache->get($key, []);
            $count = ($budget['hour'] ?? null) === $hour ? (int) $budget['count'] : 0;

            return $count < self::MAX_EVENTS_PER_HOUR
                && $cache->put($key, ['hour' => $hour, 'count' => $count + 1], 7200);
        }) === true;
    }
}

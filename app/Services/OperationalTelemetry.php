<?php

namespace App\Services;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Sentry\Event;

class OperationalTelemetry
{
    public function logApiRequest(string $method, ?string $route, int $status): void
    {
        Log::channel('better_stack')->info('api.request', compact('method', 'route', 'status'));
    }

    public function heartbeat(): void
    {
        $url = config('services.better_stack.heartbeat_url');

        if (! $this->isHttpsUrl($url)) {
            return;
        }

        try {
            if (Http::connectTimeout(1)->timeout(2)->withoutRedirecting()->get($url)->successful()) {
                return;
            }
        } catch (ConnectionException) {
        }

        Log::warning('Better Stack no confirmó el heartbeat del scheduler.');
    }

    public static function filterSentryEvent(Event $event): ?Event
    {
        $exception = $event->getExceptions()[0] ?? null;
        if (! app()->environment('production') || ! $exception
            || ! filter_var(ini_get('zend.exception_ignore_args'), FILTER_VALIDATE_BOOLEAN)) {
            return null;
        }

        $type = $exception->getType();
        if (! preg_match('/\A(?:[A-Za-z_][A-Za-z0-9_]*\\\\)*[A-Za-z_][A-Za-z0-9_]*\z/', $type)) {
            $type = 'Throwable';
        }
        $release = config('sentry.release');

        return Event::createEvent($event->getId())
            ->setTimestamp($event->getTimestamp())
            ->setLevel($event->getLevel())
            ->setMessage('Excepcion de Laravel')
            ->setEnvironment('production')
            ->setRelease(is_string($release) && preg_match('/\A[0-9a-f]{40}\z/', $release) ? $release : null)
            ->setFingerprint(['tienda-mascotas-laravel', $type])
            ->setTags(['exception_type' => $type]);
    }

    private function isHttpsUrl(mixed $url): bool
    {
        return is_string($url) && filter_var($url, FILTER_VALIDATE_URL) !== false
            && parse_url($url, PHP_URL_SCHEME) === 'https';
    }
}

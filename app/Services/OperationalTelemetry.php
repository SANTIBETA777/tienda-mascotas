<?php

namespace App\Services;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Sentry\Event;

class OperationalTelemetry
{
    /** @param array{message: string, method?: string, route?: ?string, status?: int} $event */
    public function log(array $event): ?bool
    {
        $url = config('services.better_stack.logs_url');
        $token = config('services.better_stack.source_token');

        if (! $token || ! $this->isHttpsUrl($url)) {
            return null;
        }

        try {
            $sent = Http::withToken($token)->connectTimeout(1)->timeout(2)->withoutRedirecting()
                ->post($url, ['dt' => now()->toISOString(), ...$event])->status() === 202;
        } catch (ConnectionException) {
            $sent = false;
        }

        if (! $sent) {
            Log::warning('Better Stack no confirmó la recepción del evento API.');
        }

        return $sent;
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

    public static function filterSentryEvent(Event $event): Event
    {
        $type = ($event->getExceptions()[0] ?? null)?->getType() ?? 'Laravel';

        return Event::createEvent($event->getId())
            ->setLevel($event->getLevel())
            ->setMessage('Excepcion de Laravel')
            ->setTags(['exception_type' => $type]);
    }

    private function isHttpsUrl(mixed $url): bool
    {
        return is_string($url) && filter_var($url, FILTER_VALIDATE_URL) !== false
            && parse_url($url, PHP_URL_SCHEME) === 'https';
    }
}

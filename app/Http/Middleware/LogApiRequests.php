<?php

namespace App\Http\Middleware;

use App\Services\OperationalTelemetry;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class LogApiRequests
{
    public function handle(Request $request, Closure $next): Response
    {
        return $next($request);
    }

    public function terminate(Request $request, Response $response): void
    {
        app(OperationalTelemetry::class)->logApiRequest(
            $request->method(),
            $request->route()?->uri(),
            $response->getStatusCode(),
        );
    }
}

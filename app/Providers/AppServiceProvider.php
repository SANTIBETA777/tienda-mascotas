<?php

namespace App\Providers;

use App\Documentation\InlineValidationExtractor;
use App\Documentation\TiendaApiDocumentation;
use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;
use App\Policies\CatalogoPolicy;
use Dedoc\Scramble\Configuration\ParametersExtractors;
use Dedoc\Scramble\Scramble;
use Dedoc\Scramble\Support\OperationExtensions\ParameterExtractor\ValidateCallParametersExtractor;
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Middleware\TrustProxies;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        if ($this->app->isProduction()) {
            $this->app['config']->set([
                'app.debug' => false,
                'session.secure' => true,
            ]);
        }
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        if ($proxies = config('app.trusted_proxies')) {
            TrustProxies::at($proxies);
        }

        Gate::policy(Categoria::class, CatalogoPolicy::class);
        Gate::policy(Producto::class, CatalogoPolicy::class);
        Gate::define('registerApiUsers', fn (User $user): bool => $user->isAdministrator());
        Gate::define('registerWebUsers', fn (?User $user): bool => app()->environment(['local', 'testing'])
            && config('auth.demo_registration') === true);
        Gate::define('viewApiDocs', fn (User $user): bool => $user->isAdministrator());

        Scramble::registerApi('v2', [
            'api_path' => 'api/v2',
            'info' => [
                'version' => '2.0.0',
                'description' => 'Catálogo de productos con paginación v2. Inicia sesión en POST /api/v1/login con email, password y device_name, y envía Authorization: Bearer <token>. La API v1 conserva sus rutas y formato.',
            ],
            'ui' => ['title' => 'API REST v2 - Tienda de Mascotas'],
        ])->expose(ui: 'docs/api/v2', document: 'docs/api/v2.json');

        Scramble::configure()
            ->withParametersExtractors(fn (ParametersExtractors $extractors) => $extractors->use(array_map(
                fn (string $extractor): string => $extractor === ValidateCallParametersExtractor::class
                    ? InlineValidationExtractor::class
                    : $extractor,
                $extractors->all(),
            )))
            ->withDocumentTransformers(TiendaApiDocumentation::class);

        RateLimiter::for('auth-public', function (Request $request): Limit {
            return Limit::perMinute(5)->by($request->path().'|'.$request->ip());
        });
    }
}

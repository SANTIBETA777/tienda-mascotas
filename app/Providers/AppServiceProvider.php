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
        //
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Gate::policy(Categoria::class, CatalogoPolicy::class);
        Gate::policy(Producto::class, CatalogoPolicy::class);
        Gate::define('registerApiUsers', fn (User $user): bool => $user->isAdministrator());
        Gate::define('viewApiDocs', fn (User $user): bool => $user->isAdministrator());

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

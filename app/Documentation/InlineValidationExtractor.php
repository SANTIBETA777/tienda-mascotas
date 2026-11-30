<?php

namespace App\Documentation;

use App\Http\Controllers\Api\V1\AuthController;
use Dedoc\Scramble\Support\OperationExtensions\ParameterExtractor\ValidateCallParametersExtractor;
use Dedoc\Scramble\Support\RouteInfo;

class InlineValidationExtractor extends ValidateCallParametersExtractor
{
    public function handle(RouteInfo $routeInfo, array $parameterExtractionResults): array
    {
        // The transformer supplies the registration body without evaluating private constants.
        if ($routeInfo->route->getActionName() === AuthController::class.'@register') {
            return $parameterExtractionResults;
        }

        return parent::handle($routeInfo, $parameterExtractionResults);
    }
}

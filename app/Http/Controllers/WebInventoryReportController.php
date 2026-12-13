<?php

namespace App\Http\Controllers;

use App\Http\Controllers\Api\V1\MovimientoInventarioController;
use App\Http\Controllers\Api\V1\ResumenController;
use App\Http\Requests\IndexMovimientoRequest;
use App\Models\Producto;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\Process;
use Illuminate\Support\Facades\Validator;

class WebInventoryReportController extends Controller
{
    /**
     * Handle the incoming request.
     */
    public function __invoke(
        IndexMovimientoRequest $request,
        string $format,
        MovimientoInventarioController $movements,
        ResumenController $summary,
    ): Response {
        $python = base_path(PHP_OS_FAMILY === 'Windows' ? 'mobile/.venv/Scripts/python.exe' : 'mobile/.venv/bin/python');
        abort_unless(is_file($python) && function_exists('proc_open'), 503, 'El exportador local no está disponible.');

        $filters = $request->safe()->only(['producto_id', 'tipo', 'desde', 'hasta']);
        if (isset($filters['producto_id'])) {
            $filters['producto_id'] = (int) $filters['producto_id'];
        }

        $pageRequest = IndexMovimientoRequest::createFrom($request);
        $rows = [];
        $page = 1;
        do {
            $pageRequest->query->replace([...$filters, 'page' => $page, 'per_page' => 100]);
            $pageRequest->setValidator(Validator::make($pageRequest->validationData(), $pageRequest->rules()));
            $result = $movements->index($pageRequest);
            foreach ($result->resolve($pageRequest) as $row) {
                $rows[] = $row;
            }
            $page++;
        } while ($page <= $result->resource->lastPage());

        $payload = json_encode([
            'filters' => $filters,
            'rows' => $rows,
            'summary' => $summary()->getData(true)['data'],
            'product' => isset($filters['producto_id']) ? Producto::find($filters['producto_id'])?->nombre : null,
        ], JSON_THROW_ON_ERROR);

        $result = Process::timeout(60)->input($payload)->run([$python, '-B', resource_path('reports/inventory.py'), $format]);
        $contents = $result->output();
        $isExcel = $format === 'xlsx';
        abort_unless($result->successful() && str_starts_with($contents, $isExcel ? 'PK' : '%PDF-'), 503, 'No se pudo generar el reporte.');

        return response($contents, 200, [
            'Content-Type' => $isExcel ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' : 'application/pdf',
            'Content-Disposition' => 'attachment; filename="inventario-'.now()->utc()->format('Ymd-His').'.'.$format.'"',
            'Cache-Control' => 'private, no-store',
        ]);
    }
}

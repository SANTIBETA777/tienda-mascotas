<?php

namespace App\Services;

use Closure;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\RequestException;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Throwable;
use UnexpectedValueException;

class RecursosMascotas
{
    private const DOG_CEO = 'https://dog.ceo/api/breeds/list/all';

    private const CATAAS = 'https://cataas.com/cat';

    /** @return list<array{raza: string, subrazas: list<string>}>|null */
    public function razas(): ?array
    {
        return $this->consultar('dog_ceo', self::DOG_CEO, [], 3600, function (mixed $json): array {
            $razas = is_array($json) ? ($json['message'] ?? null) : null;

            if (! is_array($json) || ($json['status'] ?? null) !== 'success' || ! is_array($razas) || array_is_list($razas)) {
                throw new UnexpectedValueException('Invalid Dog CEO response.');
            }

            $resultado = [];

            foreach ($razas as $raza => $subrazas) {
                if (! is_string($raza) || $raza === '' || ! $this->esListaDeTextos($subrazas)) {
                    throw new UnexpectedValueException('Invalid Dog CEO breed.');
                }

                $resultado[] = ['raza' => $raza, 'subrazas' => $subrazas];
            }

            return $resultado;
        });
    }

    /** @return array{id: string, url: string, etiquetas: list<string>}|null */
    public function gato(): ?array
    {
        return $this->consultar('cataas', self::CATAAS, ['json' => 'true'], 300, function (mixed $json): array {
            $id = is_array($json) ? ($json['id'] ?? null) : null;
            $etiquetas = is_array($json) ? ($json['tags'] ?? null) : null;

            if (! is_string($id) || ! preg_match('/\A[A-Za-z0-9_-]{1,128}\z/', $id) || ! $this->esListaDeTextos($etiquetas)) {
                throw new UnexpectedValueException('Invalid CATAAS response.');
            }

            return ['id' => $id, 'url' => self::CATAAS.'/'.rawurlencode($id), 'etiquetas' => $etiquetas];
        });
    }

    private function consultar(string $proveedor, string $url, array $query, int $ttl, Closure $normalizar): ?array
    {
        try {
            return Cache::remember('recursos-mascotas:'.$proveedor, $ttl, function () use ($url, $query, $normalizar): array {
                $response = Http::acceptJson()
                    ->connectTimeout(2)
                    ->timeout(4)
                    ->withoutRedirecting()
                    ->retry(2, 150, fn (Throwable $error): bool => $error instanceof ConnectionException
                        || ($error instanceof RequestException && in_array($error->response->status(), [408, 500, 502, 503, 504], true)))
                    ->get($url, $query)
                    ->throw();

                if ($response->status() !== 200) {
                    throw new UnexpectedValueException('Unexpected provider HTTP status.', $response->status());
                }

                return $normalizar($response->json());
            });
        } catch (ConnectionException|RequestException|UnexpectedValueException $error) {
            Log::warning('Proveedor de recursos de mascotas no disponible.', [
                'proveedor' => $proveedor,
                'tipo_fallo' => match (true) {
                    $error instanceof ConnectionException => 'conexion',
                    $error instanceof RequestException => 'http',
                    default => 'respuesta_invalida',
                },
                'estado_http' => $error instanceof RequestException ? $error->response->status() : ($error->getCode() ?: null),
            ]);

            return null;
        }
    }

    private function esListaDeTextos(mixed $valor): bool
    {
        if (! is_array($valor) || ! array_is_list($valor)) {
            return false;
        }

        foreach ($valor as $texto) {
            if (! is_string($texto) || $texto === '') {
                return false;
            }
        }

        return true;
    }
}

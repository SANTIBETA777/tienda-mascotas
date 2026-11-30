<?php

namespace App\Console\Commands;

use App\Services\OperationalTelemetry;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Mail;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
use RuntimeException;
use Throwable;

class VerifyIntegration extends Command
{
    protected $signature = 'integraciones:verificar {servicio : sentry, better-stack, b2 o resend} {--destinatario=}';

    protected $description = 'Emite una señal controlada al servicio indicado';

    public function handle(OperationalTelemetry $telemetry): int
    {
        if (app()->environment('testing')) {
            $this->error('Las pruebas automatizadas usan transportes simulados.');

            return self::FAILURE;
        }

        try {
            $verified = match ($this->argument('servicio')) {
                'better-stack' => $telemetry->log(['message' => 'integracion.academica']) === true,
                'sentry' => $this->sentry(),
                'b2' => $this->storage(),
                'resend' => $this->mail(),
                default => false,
            };
        } catch (Throwable) {
            $verified = false;
        }

        if (! $verified) {
            $this->error('La verificación no se completó. Comprueba la configuración y el panel del servicio.');

            return self::FAILURE;
        }

        $this->info('Operación aceptada. Confirma la señal en el panel del servicio cuando corresponda.');

        return self::SUCCESS;
    }

    private function sentry(): bool
    {
        if (! config('sentry.dsn') || ! function_exists('\Sentry\captureException')) {
            return false;
        }

        return \Sentry\captureException(new RuntimeException('Verificación académica controlada')) !== null;
    }

    private function storage(): bool
    {
        $disk = Storage::disk('s3');
        $key = 'verificacion/'.Str::uuid().'.txt';
        $content = 'Verificación académica de almacenamiento';
        $written = false;
        $matched = false;

        try {
            $written = $disk->put($key, $content, ['visibility' => 'private']);
            $matched = $written && $disk->get($key) === $content;
        } finally {
            $deleted = $disk->delete($key);
        }

        return $written && $matched && $deleted && $disk->missing($key);
    }

    private function mail(): bool
    {
        $recipient = $this->option('destinatario');

        if (! config('services.resend.key') || ! filter_var($recipient, FILTER_VALIDATE_EMAIL)) {
            return false;
        }

        return Mail::mailer('resend')->raw('Mensaje controlado de verificación académica.', function ($message) use ($recipient): void {
            $message->to($recipient)->subject('Tienda de Mascotas · Verificación');
        }) !== null;
    }
}

<?php

namespace App\Console\Commands;

use App\Logging\BetterStackHandler;
use App\Services\BackblazeStorage;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Mail;
use RuntimeException;
use Throwable;

class VerifyIntegration extends Command
{
    protected $signature = 'integraciones:verificar {servicio : sentry, better-stack, b2 o resend} {--destinatario=}';

    protected $description = 'Emite una señal controlada al servicio indicado';

    public function handle(BetterStackHandler $betterStack, BackblazeStorage $backblaze): int
    {
        if (app()->environment('testing')) {
            $this->error('Las pruebas automatizadas usan transportes simulados.');

            return self::FAILURE;
        }

        try {
            $verified = match ($this->argument('servicio')) {
                'better-stack' => $betterStack->sendProbe(),
                'sentry' => $this->sentry(),
                'b2' => $backblaze->verify(),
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

        $eventId = \Sentry\captureException(new RuntimeException('Verificación académica controlada'));
        if ($eventId === null) {
            return false;
        }

        $this->line('ID del evento de Sentry: '.$eventId);

        return true;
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

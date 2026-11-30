<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\Api\V1\LoginRequest;
use App\Models\User;
use Illuminate\Database\UniqueConstraintViolationException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use Illuminate\Validation\ValidationException;
use Laravel\Sanctum\PersonalAccessToken;

class AuthController extends Controller
{
    // Bcrypt works with at most 72 bytes and rejects null bytes.
    private const PASSWORD_RULES = ['bail', 'required', 'string', 'regex:/\A[^\x00]{1,72}\z/'];

    private const PASSWORD_MESSAGES = [
        'password.regex' => 'La contraseña debe ocupar como máximo 72 bytes y no puede contener bytes nulos.',
    ];

    public function register(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'name' => ['required', 'string', 'max:255'],
            'email' => ['bail', 'required', 'string', 'email', 'max:191', 'unique:users,email'],
            'password' => [...self::PASSWORD_RULES, 'min:8', 'confirmed'],
        ], self::PASSWORD_MESSAGES);

        $validated['password'] = Hash::make($validated['password']);

        return DB::transaction(function () use ($validated): JsonResponse {
            try {
                $user = User::create($validated);
            } catch (UniqueConstraintViolationException) {
                throw ValidationException::withMessages([
                    'email' => __('validation.unique', ['attribute' => 'email']),
                ]);
            }

            return $this->tokenResponse($user, 'api', 201);
        });
    }

    public function login(LoginRequest $request): JsonResponse
    {
        $guard = Auth::guard('web');

        if (! $guard->once($request->safe()->only(['email', 'password']))) {
            throw ValidationException::withMessages([
                'email' => 'El correo o la contraseña son incorrectos.',
            ]);
        }

        return $this->tokenResponse($guard->user(), $request->validated('device_name'));
    }

    public function me(Request $request): JsonResponse
    {
        return response()->json($request->user());
    }

    public function user(Request $request): JsonResponse
    {
        return $this->me($request);
    }

    public function logout(Request $request): Response
    {
        $token = $request->user()->currentAccessToken();

        abort_unless($token instanceof PersonalAccessToken, 401, 'Se requiere un token de acceso.');

        $token->delete();

        return response()->noContent();
    }

    private function tokenResponse(User $user, string $deviceName, int $status = 200): JsonResponse
    {
        return response()->json([
            'user' => $user,
            'access_token' => (string) $user->createToken(
                $deviceName,
                expiresAt: now()->addMinutes(config('sanctum.expiration')),
            )->plainTextToken,
            'token_type' => 'Bearer',
        ], $status)->header('Cache-Control', 'no-store');
    }
}

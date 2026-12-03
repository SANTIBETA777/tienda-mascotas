<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use App\Http\Requests\Api\V1\LoginRequest;
use App\Http\Requests\Api\V1\RegisterRequest;
use App\Http\Resources\UserResource;
use App\Models\User;
use Dedoc\Scramble\Attributes\Response as OpenApiResponse;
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
    #[OpenApiResponse(status: 201, type: "array{user: User, access_token: string, token_type: 'Bearer'}")]
    public function register(RegisterRequest $request): JsonResponse
    {
        $validated = $request->validated();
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

    #[OpenApiResponse(type: "array{user: User, access_token: string, token_type: 'Bearer'}")]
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

    #[OpenApiResponse(type: User::class)]
    public function me(Request $request): JsonResponse
    {
        return response()->json(UserResource::make($request->user())->resolve($request));
    }

    #[OpenApiResponse(type: User::class)]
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
            'user' => UserResource::make($user)->resolve(),
            'access_token' => (string) $user->createToken(
                $deviceName,
                expiresAt: now()->addMinutes(config('sanctum.expiration')),
            )->plainTextToken,
            'token_type' => 'Bearer',
        ], $status)->header('Cache-Control', 'no-store');
    }
}

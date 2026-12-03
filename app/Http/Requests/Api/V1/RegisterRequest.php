<?php

namespace App\Http\Requests\Api\V1;

use Illuminate\Foundation\Http\FormRequest;

class RegisterRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'name' => ['required', 'string', 'max:255'],
            'email' => ['bail', 'required', 'string', 'email', 'max:191', 'unique:users,email'],
            'password' => ['bail', 'required', 'string', 'regex:/\A[^\x00]{1,72}\z/', 'min:8', 'confirmed'],
        ];
    }

    public function messages(): array
    {
        return [
            'password.regex' => 'La contraseña debe ocupar como máximo 72 bytes y no puede contener bytes nulos.',
        ];
    }
}

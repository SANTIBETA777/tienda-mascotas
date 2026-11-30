<?php

namespace App\Rules;

use Closure;
use Illuminate\Contracts\Validation\ValidationRule;

class MaxBytes implements ValidationRule
{
    public function __construct(private readonly int $maximum) {}

    public function validate(string $attribute, mixed $value, Closure $fail): void
    {
        if (is_string($value) && strlen($value) > $this->maximum) {
            $fail('El campo '.$attribute.' no puede superar '.$this->maximum.' bytes.');
        }
    }
}

<?php

namespace App\Policies;

use App\Models\MovimientoInventario;
use App\Models\User;

class MovimientoInventarioPolicy
{
    public function viewAny(User $user): bool
    {
        return $user->isAdministrator() || $user->role === User::EMPLOYEE;
    }

    public function view(User $user, MovimientoInventario $movimiento): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $this->viewAny($user);
    }

    public function update(User $user, MovimientoInventario $movimiento): bool
    {
        return $user->isAdministrator();
    }

    public function delete(User $user, MovimientoInventario $movimiento): bool
    {
        return $user->isAdministrator();
    }
}

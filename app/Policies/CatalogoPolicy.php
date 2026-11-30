<?php

namespace App\Policies;

use App\Models\Categoria;
use App\Models\Producto;
use App\Models\User;

class CatalogoPolicy
{
    public function viewAny(User $user): bool
    {
        return $user->isAdministrator() || $user->role === User::EMPLOYEE;
    }

    public function view(User $user, Categoria|Producto $model): bool
    {
        return $this->viewAny($user);
    }

    public function create(User $user): bool
    {
        return $user->isAdministrator();
    }

    public function update(User $user, Categoria|Producto $model): bool
    {
        return $user->isAdministrator();
    }

    public function delete(User $user, Categoria|Producto $model): bool
    {
        return $user->isAdministrator();
    }

    public function updateStock(User $user, Producto $producto): bool
    {
        return $this->viewAny($user);
    }
}

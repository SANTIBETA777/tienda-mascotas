<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Attributes\Fillable;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

#[Fillable(['producto_id', 'tipo', 'cantidad', 'motivo'])]
class MovimientoInventario extends Model
{
    public const ENTRADA = 'entrada';

    public const SALIDA = 'salida';

    protected $table = 'movimientos_inventario';

    protected function casts(): array
    {
        return ['producto_id' => 'integer', 'cantidad' => 'integer', 'usuario_id' => 'integer'];
    }

    public function producto(): BelongsTo
    {
        return $this->belongsTo(Producto::class, 'producto_id');
    }

    public function usuario(): BelongsTo
    {
        return $this->belongsTo(User::class, 'usuario_id');
    }
}

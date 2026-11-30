<?php

namespace App\Services;

use App\Models\MovimientoInventario;
use App\Models\Producto;
use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

class Inventario
{
    public const STOCK_MAXIMO = 4294967295;

    public function guardarProducto(?int $id, array $datos, User $usuario, string $motivo): Producto
    {
        return DB::transaction(function () use ($id, $datos, $usuario, $motivo): Producto {
            $producto = $id === null ? new Producto : Producto::query()->lockForUpdate()->findOrFail($id);
            $stockAnterior = (int) $producto->stock;
            $producto->fill($datos)->save();
            $diferencia = (int) $producto->stock - $stockAnterior;

            if ($diferencia !== 0) {
                $this->guardarMovimiento($producto, $usuario, [
                    'tipo' => $diferencia > 0 ? MovimientoInventario::ENTRADA : MovimientoInventario::SALIDA,
                    'cantidad' => abs($diferencia),
                    'motivo' => $motivo,
                ]);
            }

            return $producto;
        }, 3);
    }

    public function registrar(array $datos, User $usuario): MovimientoInventario
    {
        return DB::transaction(function () use ($datos, $usuario): MovimientoInventario {
            $producto = Producto::query()->lockForUpdate()->find($datos['producto_id']);

            if ($producto === null) {
                throw ValidationException::withMessages(['producto_id' => 'El producto seleccionado ya no existe.']);
            }

            $this->guardarStock($producto, $producto->stock + $this->efecto($datos['tipo'], $datos['cantidad']));

            return $this->guardarMovimiento($producto, $usuario, $datos);
        }, 3);
    }

    public function editar(int $id, array $datos): MovimientoInventario
    {
        return DB::transaction(function () use ($id, $datos): MovimientoInventario {
            $movimiento = MovimientoInventario::query()->lockForUpdate()->findOrFail($id);
            abort_if($movimiento->producto_id === null, 409, 'El producto se eliminó y el movimiento es histórico.');

            $destinoId = $datos['producto_id'] ?? $movimiento->producto_id;
            $productos = Producto::query()->whereKey([$movimiento->producto_id, $destinoId])
                ->orderBy('id')->lockForUpdate()->get()->keyBy('id');
            $origen = $productos->get($movimiento->producto_id);
            $destino = $productos->get($destinoId);

            if ($destino === null) {
                throw ValidationException::withMessages(['producto_id' => 'El producto seleccionado ya no existe.']);
            }

            $efectoAnterior = $this->efecto($movimiento->tipo, $movimiento->cantidad);
            $efectoNuevo = $this->efecto($datos['tipo'] ?? $movimiento->tipo, $datos['cantidad'] ?? $movimiento->cantidad);

            if ($origen->is($destino)) {
                $this->guardarStock($origen, $origen->stock - $efectoAnterior + $efectoNuevo);
            } else {
                $this->guardarStock($origen, $origen->stock - $efectoAnterior);
                $this->guardarStock($destino, $destino->stock + $efectoNuevo);
                $movimiento->producto_nombre = $destino->nombre;
            }

            $movimiento->fill($datos)->save();

            return $movimiento;
        }, 3);
    }

    public function eliminar(int $id): void
    {
        DB::transaction(function () use ($id): void {
            $movimiento = MovimientoInventario::query()->lockForUpdate()->findOrFail($id);

            if ($movimiento->producto_id !== null) {
                $producto = Producto::query()->lockForUpdate()->findOrFail($movimiento->producto_id);
                $this->guardarStock($producto, $producto->stock - $this->efecto($movimiento->tipo, $movimiento->cantidad));
            }

            $movimiento->delete();
        }, 3);
    }

    private function guardarStock(Producto $producto, int $cantidad): void
    {
        if ($cantidad < 0 || $cantidad > self::STOCK_MAXIMO) {
            throw ValidationException::withMessages([
                'cantidad' => $cantidad < 0
                    ? 'La operación dejaría existencias negativas.'
                    : 'La operación excedería el máximo de existencias.',
            ]);
        }

        $producto->update(['stock' => $cantidad]);
    }

    private function efecto(string $tipo, int $cantidad): int
    {
        return $tipo === MovimientoInventario::ENTRADA ? $cantidad : -$cantidad;
    }

    private function guardarMovimiento(Producto $producto, User $usuario, array $datos): MovimientoInventario
    {
        $movimiento = new MovimientoInventario($datos);
        $movimiento->producto()->associate($producto);
        $movimiento->usuario()->associate($usuario);
        $movimiento->producto_nombre = $producto->nombre;
        $movimiento->save();

        return $movimiento;
    }
}

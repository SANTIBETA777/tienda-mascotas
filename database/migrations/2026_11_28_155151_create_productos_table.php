<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('productos', function (Blueprint $table) {
            $table->id();
            $table->string('nombre', 150);
            $table->string('marca', 100)->index();
            $table->decimal('precio', 12, 2);
            $table->unsignedInteger('stock')->default(0)->index();
            $table->foreignId('categoria_id')->constrained('categorias')->restrictOnDelete();
            $table->timestamps();
        });

        DB::statement('ALTER TABLE productos ADD CONSTRAINT productos_precio_no_negativo CHECK (precio >= 0)');
    }

    public function down(): void
    {
        Schema::dropIfExists('productos');
    }
};

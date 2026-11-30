<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Tienda de Mascotas</title>
    <style>
        body { margin: 0; padding: 2rem 1rem; background: #f5f6f4; color: #18241c; font: 1rem system-ui, sans-serif; }
        main { max-width: 28rem; margin: auto; padding: 1.5rem; background: white; border: 1px solid #d6ded7; border-radius: .75rem; }
        h1 { margin-top: 0; }
        a { color: #245839; }
        form > div { margin-bottom: 1rem; }
        input:not([type=checkbox]) { box-sizing: border-box; width: 100%; padding: .55rem; border: 1px solid #63796b; border-radius: .25rem; }
        button { padding: .55rem .85rem; color: white; background: #245839; border: 0; border-radius: .25rem; cursor: pointer; }
        ul { color: #a21d28; }
    </style>
</head>
<body>
    <main>
        <h1><a href="{{ url('/') }}">Tienda de Mascotas</a></h1>
        {{ $slot }}
    </main>
</body>
</html>

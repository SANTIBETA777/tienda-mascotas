<?php

return [
    'enabled' => env('B2_BACKUP_ENABLED', false),
    'recipient' => env('B2_BACKUP_RECIPIENT'),
    'bash' => env('B2_BACKUP_BASH', 'bash'),
    'dump' => env('B2_BACKUP_DUMP', 'mariadb-dump'),
    'age' => env('B2_BACKUP_AGE', 'age'),
    'database' => [
        'host' => env('B2_DB_HOST'),
        'port' => env('B2_DB_PORT', 3306),
        'name' => env('B2_DB_DATABASE'),
        'user' => env('B2_DB_USERNAME'),
        'password' => env('B2_DB_PASSWORD'),
        'ca' => env('B2_DB_SSL_CA'),
    ],
];

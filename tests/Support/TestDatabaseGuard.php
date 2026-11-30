<?php

namespace Tests\Support;

use Illuminate\Database\Connection;
use Illuminate\Foundation\Application;
use RuntimeException;
use Throwable;

final class TestDatabaseGuard
{
    public const DATABASE = 'tienda_mascotas_api_test';

    public static function verify(Application $app): Connection
    {
        if (! $app->environment('testing') || $app->configurationIsCached()
            || $app->environmentFile() !== '.env.testing') {
            throw new RuntimeException('Database tests require .env.testing and uncached configuration.');
        }

        $connection = $app->make('db')->connection();

        if ($connection->getDriverName() !== 'mysql' || $connection->getDatabaseName() !== self::DATABASE) {
            throw new RuntimeException('Database tests are restricted to the MySQL database '.self::DATABASE.'.');
        }

        try {
            $active = $connection->selectOne('SELECT DATABASE() AS database_name', [], false);
        } catch (Throwable) {
            throw new RuntimeException('Could not verify the MySQL test database connection.');
        }

        if ($active?->database_name !== self::DATABASE) {
            throw new RuntimeException('The active connection is outside the permitted test database.');
        }

        return $connection;
    }
}

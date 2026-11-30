<?php

namespace Tests;

use Illuminate\Foundation\Testing\TestCase as BaseTestCase;
use Tests\Support\TestDatabaseGuard;

abstract class TestCase extends BaseTestCase
{
    public function createApplication()
    {
        $app = parent::createApplication();

        $connection = TestDatabaseGuard::verify($app);
        $name = $connection->getName();

        // Tests must not switch to another configured connection.
        $app['config']->set('database.connections', [
            $name => $app['config']->get('database.connections.'.$name),
        ]);

        return $app;
    }
}

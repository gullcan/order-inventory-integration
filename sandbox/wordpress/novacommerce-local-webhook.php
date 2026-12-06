<?php
/**
 * Plugin Name: NovaCommerce Local Webhook
 * Description: Allows the local development webhook URL.
 */

if (!defined('ABSPATH')) {
    exit;
}

add_filter(
    'http_request_host_is_external',
    function ($allowed, $host, $url) {

        $target = 'http://host.docker.internal:8000/webhooks/woocommerce';

        if ($url === $target) {
            return true;
        }

        return $allowed;
    },
    10,
    3
);

add_filter(
    'http_allowed_safe_ports',
    function ($ports, $host, $url) {

        $target = 'http://host.docker.internal:8000/webhooks/woocommerce';

        if ($url === $target) {
            $ports[] = 8000;
        }

        return $ports;
    },
    10,
    3
);
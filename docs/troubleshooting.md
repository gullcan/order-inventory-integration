# Troubleshooting Guide

## INC-001: WooCommerce API Authentication Failure

### Symptoms

The WooCommerce connectivity test and synchronization service returned HTTP 401 Unauthorized.

Error message:

`woocommerce_rest_authentication_error: Consumer key is invalid.`

### Root Cause Analysis

The investigation identified two configuration issues:

- Invalid WooCommerce API credential formats in the `.env` file.
- Existing environment variables that could take precedence over values loaded from the `.env` file.

### Resolution

- Removed conflicting environment variables from the active PowerShell session.
- Generated new read-only WooCommerce API credentials.
- Updated the local `.env` configuration.
- Validated credential lengths and prefixes without exposing sensitive information.
- Repeated the connectivity and synchronization tests.

### Verification

- WooCommerce API returned HTTP 200.
- Three external products were synchronized successfully.
- One external order was synchronized successfully.
- Two external order items were stored successfully.
- PostgreSQL queries confirmed successful data persistence.

### Preventive Actions

- Keep actual credentials outside version control.
- Validate required configuration values during application initialization.
- Document environment variable precedence.
- Never expose API credentials in logs or error messages.
- Implement configuration validation and structured error reporting in future releases.
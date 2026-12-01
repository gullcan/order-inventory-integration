ADR-001: Backend Framework Selection

## Status
Accepted

## Context
The system requires a REST API for receiving
and processing external order data.

## Alternatives
- FastAPI
- Flask
- Django REST Framework

## Decision
FastAPI was selected for the initial implementation.

## Rationale 
- Automatic API documentation
- Request data validation
- Support for asynchronous operations
- Suitable for API-focused services

## Consequences
- The team needs to understand type hints.
- Database and security components must
be designed separately.
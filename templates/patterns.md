---
schema_version: 1
required: true
reason: architecture.review_status=reviewed
assignments:
  - id: PM-001
    task_ids: [T1]
    target: src/example/service.py
    role: service
    data_flow: request-response
    analog: src/existing/service.py
    symbols: [ExistingService, build_request]
    status: reuse
---

# Pattern Map

## File Classification

| file | role | data_flow |
|---|---|---|

## Pattern Assignments

| file | analog_file | symbols_or_interfaces | line_refs | notes |
|---|---|---|---|---|

## Shared Patterns

- Validation:
- Authentication and authorization:
- Error handling:
- Logging and observability:
- Transactions and state:
- Testing:

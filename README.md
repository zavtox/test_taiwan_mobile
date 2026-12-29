
# Simulated Strategy-Based Task Scheduling and Resource Limitation System

An AI-assisted Python backend refactoring project that demonstrates modular architecture, strategy-based task execution, daily resource quota management, scheduling, concurrency control, and structured logging.

## 1. Overview

This project refactors a procedural task scheduling implementation into a modular, object-oriented backend service.

The system allows users to register scheduled tasks, execute multiple tasks concurrently, and enforce daily execution quotas.

The implementation focuses on separation of concerns, extensibility, maintainability, and basic concurrency safety.

## 2. Key Features

- **User Management:** Register users with configurable daily quotas.
- **Task Management:** Support multiple scheduled tasks per user.
- **Configurable Parameters:** Pass action-specific parameters through dictionaries.
- **Strategy Pattern:** Support extensible task execution strategies.
- **Quota Management:** Enforce daily execution limits.
- **Concurrency Control:** Use thread-safe quota reservations.
- **Task Scheduling:** Execute tasks when their scheduled time is reached.
- **Logging:** Record task registration, execution, failures, and quota violations.
- **Unit Testing:** Validate quota enforcement, execution failures, daily reset, and concurrent reservations.

## 3. Architecture

The application consists of the following components:

| Component | Responsibility |
|---|---|
| UserManager | User registration and user configuration |
| QuotaManager | Daily quota tracking and reservation |
| Task | Task data model and execution configuration |
| TaskStrategy | Abstract interface for execution strategies |
| StrategyRegistry | Register and retrieve execution strategies |
| TaskExecutor | Manage task execution lifecycle |
| Scheduler | Identify and dispatch scheduled tasks |

### Architecture Flow

```text
          Task Submission
                 |
                 v
             Scheduler
                 |
                 v
           Task Executor
                 |
          +------+------+
          |             |
          v             v
     Quota Manager  Strategy Registry
          |             |
          |       +-----+------+
          |       |     |      |
          |      Sync Backup Delete
          |       |     |      |
          +-------+-----+------+
                  |
                  v
           Execution Logging
```

## 4. Project Structure

The current implementation uses a single-file structure for simplicity and ease of execution.

```text
task-scheduler/
├── task_scheduler.py
├── test_scheduler.py
└── README.md
```

For future development, the application can be organized into separate modules:

```text
task-scheduler/
├── app/
│   ├── models/
│   │   └── task.py
│   ├── services/
│   │   ├── user_manager.py
│   │   ├── quota_manager.py
│   │   └── task_executor.py
│   ├── strategies/
│   │   ├── base.py
│   │   ├── sync.py
│   │   ├── backup.py
│   │   └── delete.py
│   ├── scheduler/
│   │   └── scheduler.py
│   └── main.py
├── tests/
│   └── test_scheduler.py
└── README.md
```

## 5. Requirements

- Python 3.10 or later
- No external dependencies required

The implementation uses Python standard libraries:

- `dataclasses`
- `datetime`
- `logging`
- `threading`
- `concurrent.futures`
- `abc`
- `unittest`

## 6. Installation

Clone the repository:

```bash
git clone <repository-url>
cd task-scheduler
```

No additional package installation is required.

## 7. Usage

Run the application:

```bash
python task_scheduler.py
```

The application initializes sample users and registers scheduled tasks.

Example user configuration:

```python
users = UserManager()

users.register("alice", quota=3)
users.register("bob", quota=5)
```

Register execution strategies:

```python
registry = StrategyRegistry()

registry.register("sync", SyncStrategy())
registry.register("backup", BackupStrategy())
registry.register("delete", DeleteStrategy())
```

Create a task:

```python
task = Task(
    task_id="T001",
    username="alice",
    execution_time=time(12, 0),
    action="sync",
    parameters={
        "target": "/data/x"
    }
)
```

Register and execute the task:

```python
scheduler.add_task(task)

scheduler.run_pending()
```

Multiple tasks can belong to the same user.

## 8. Adding a New Execution Strategy

The system uses the Strategy Pattern to make new actions extensible without modifying the core executor.

Example: Adding a new notification strategy.

```python
class NotificationStrategy(TaskStrategy):

    def execute(self, parameters):
        recipient = parameters["recipient"]

        logger.info(
            "Sending notification to: %s",
            recipient
        )
```

Register the new strategy:

```python
registry.register(
    "notification",
    NotificationStrategy()
)
```

Create a task:

```python
task = Task(
    task_id="T004",
    username="alice",
    execution_time=time(13, 0),
    action="notification",
    parameters={
        "recipient": "admin@example.com"
    }
)
```

No changes to `TaskExecutor` or `Scheduler` are necessary.

## 9. Quota Management

Each user has a configurable daily execution quota.

The quota manager maintains three values:

| Attribute | Description |
|---|---|
| quota | Maximum allowed daily executions |
| executed | Successfully completed tasks |
| reserved | Tasks currently authorized for execution |

Before execution, the system reserves quota atomically.

After successful execution, the reservation is committed.

If execution fails, the reservation is released.

Quota validation follows:

```python
executed + reserved < daily_quota
```

This prevents concurrent tasks from exceeding the configured quota within a single application process.

## 10. Testing

Run unit tests:

```bash
python -m unittest -v
```

The test suite covers:

| Test Case | Expected Result |
|---|---|
| Normal task execution | Success |
| Quota limit reached | Execution rejected |
| Missing task parameters | Execution failure and quota release |
| Daily quota reset | New daily quota available |
| Concurrent quota reservations | No quota over-allocation |

## 11. Logging

The application uses Python's built-in logging module.

Example output:

```text
2026-12-29 12:00:00 | INFO | TaskScheduler | Task registered: T001

2026-12-29 12:00:00 | INFO | TaskScheduler | Executing task=T001 user=alice action=sync params={'target': '/data/x'}

2026-12-29 12:00:00 | INFO | TaskScheduler | Syncing target: /data/x

2026-12-29 12:00:00 | INFO | TaskScheduler | Task completed successfully: T001
```

## 12. Design Decisions

### Separation of Concerns

Each component has a clearly defined responsibility, making the system easier to maintain, test, and extend.

### Strategy Pattern

Execution logic is separated from the scheduler and executor. New action types can be registered without modifying the core execution flow.

### Thread Safety

A threading lock protects quota reservation and usage updates against concurrent access within one process.

### Quota Reservation

Quota is reserved before execution and committed only after successful completion.

### Standard Library First

The implementation intentionally avoids external frameworks and infrastructure dependencies to keep the initial solution simple.

## 13. Current Limitations

This implementation is a functional simulation and is not production-ready.

Known limitations:

1. **In-memory storage:** User configurations, tasks, and quota usage are lost when the application restarts.
2. **Single-process concurrency:** Thread locks do not provide distributed synchronization across multiple application instances.
3. **Task recovery:** Failed tasks are not automatically retried.
4. **Task persistence:** Task execution status is not persisted.
5. **Idempotency:** Duplicate task execution across multiple scheduler instances is not fully prevented.
6. **Timezone handling:** Production deployment should use explicit timezone-aware scheduling.
7. **Reservation lifecycle:** Production implementation should bind reservations to unique IDs and their original quota period.

## 14. Future Improvements

Potential enhancements include:

- Database-backed user and task persistence.
- REST API using FastAPI.
- Distributed scheduling.
- Message broker integration using RabbitMQ or Kafka.
- Distributed quota management using atomic database operations or Redis.
- Retry mechanisms with exponential backoff.
- Dead-letter queue for permanently failed tasks.
- Idempotency keys and duplicate execution protection.
- Async execution using Python asyncio.
- Centralized monitoring and observability.


## 14. Storage Architecture

### Current Implementation: In-Memory Storage

The current implementation uses Python in-memory data structures for data management.

No external database or persistent storage is required.

| Component | Storage Mechanism |
|---|---|
| User Management | Python Dictionary |
| Quota Usage | Python Dictionary |
| Task Management | Python List |
| Task Execution Status | Python Object Attributes |
| Application Logs | Console (stdout) |

**Limitations:**

- All application data is lost when the process terminates.
- Task configurations cannot survive application restarts.
- Execution history is not persisted.
- Multiple application instances cannot share in-memory state.
- Thread locks only provide synchronization within a single process.

This approach is intentional for the initial implementation, allowing the core business logic to be demonstrated without introducing unnecessary infrastructure dependencies.

### Proposed Production Storage Architecture

For production deployment, persistent storage should be introduced.

PostgreSQL is proposed as the primary database.

Suggested database entities:

| Table | Responsibility |
|---|---|
| users | User information and daily quota configuration |
| tasks | Task definitions and scheduling configuration |
| task_executions | Task execution history and status |
| quota_usage | Daily quota consumption |
| task_reservations | Temporary quota reservations |

### Proposed Data Flow

```text
       Application Services
                |
                v
         Repository Layer
                |
                v
           PostgreSQL
                |
       +--------+--------+
       |        |        |
       v        v        v
     Users    Tasks    Quotas
```

A Repository Pattern is recommended to separate business logic from persistence implementation.

This allows the current in-memory implementation to be replaced with PostgreSQL without requiring significant changes to the core business logic.

### RAM vs Persistent Storage

The proposed architecture does not eliminate RAM usage.

Different storage mechanisms serve different purposes:

| Storage | Responsibility |
|---|---|
| RAM | Runtime objects, temporary execution context, caching |
| PostgreSQL | Persistent configurations, task states, quota records, execution history |
| Message Broker (Future) | Task distribution between distributed workers |

PostgreSQL will act as the source of truth, while RAM will support runtime processing.

### Distributed Architecture Considerations

When scaling to multiple application instances, in-memory synchronization is no longer sufficient.

The production implementation should consider:

- Database transactions for atomic quota reservation.
- Unique reservation IDs and reservation lifecycle management.
- Distributed task claiming to prevent duplicate execution.
- Idempotency mechanisms for retry-safe execution.
- Message brokers such as RabbitMQ or Kafka for asynchronous task distribution.
- Horizontal worker scaling.

## 15. Future Improvements

Potential enhancements include:

- PostgreSQL integration through a Repository Pattern.
- Persistent task scheduling and execution history.
- REST API using FastAPI.
- Distributed scheduling.
- Message broker integration using RabbitMQ or Kafka.
- Distributed quota management using atomic database operations.
- Retry mechanisms with exponential backoff.
- Dead-letter queue for permanently failed tasks.
- Idempotency keys and duplicate execution protection.
- Async execution using Python asyncio.
- Centralized monitoring and observability.

## 16. Scalability Considerations

For larger workloads, the architecture can evolve into a distributed worker system:

```text
             API Gateway
                  |
                  v
          Task Management API
                  |
                  v
          Repository Layer
                  |
                  v
              PostgreSQL
                  |
                  v
             Message Broker
                  |
          +-------+-------+
          |       |       |
          v       v       v
        Worker  Worker  Worker
          |       |       |
          +-------+-------+
                  |
                  v
          Monitoring & Logs
```

The scheduler becomes responsible for dispatching tasks rather than executing them directly.

Workers can scale horizontally according to task volume.

Quota enforcement should use shared atomic storage mechanisms to maintain consistency across distributed instances.


## 15. Scalability Considerations

For larger workloads, the architecture can evolve into a distributed worker system:

```text
             API Gateway
                  |
                  v
          Task Management API
                  |
                  v
          Database / Quota
                  |
                  v
             Message Broker
                  |
          +-------+-------+
          |       |       |
          v       v       v
        Worker  Worker  Worker
          |       |       |
          +-------+-------+
                  |
                  v
          Monitoring & Logs
```

The scheduler becomes responsible for dispatching tasks rather than executing them directly.

Workers can scale horizontally according to task volume.

Quota enforcement should move to a shared atomic storage mechanism to maintain consistency across distributed instances.

## 16. AI-Assisted Refactoring Approach

AI tools were used as development assistants throughout the refactoring process.

The approach involved:

1. Analyzing the original implementation and identifying architectural weaknesses.
2. Defining clear component responsibilities.
3. Designing an extensible strategy-based execution architecture.
4. Generating and reviewing implementation suggestions.
5. Evaluating concurrency and quota management.
6. Developing unit tests for important execution scenarios.
7. Reviewing limitations and identifying production-level improvements.

AI-generated code was treated as a proposal rather than an unquestioned implementation. Design decisions and correctness were evaluated against the requirements.

---

## Conclusion

This project demonstrates a modular approach to task scheduling and resource quota management using Python.

The primary objective is to provide an extensible foundation that separates scheduling, execution, user management, and quota enforcement while maintaining a simple implementation.

The architecture is designed to support future enhancements without requiring fundamental changes to its core components.

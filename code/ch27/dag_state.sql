CREATE TABLE tasks (
    task_id TEXT PRIMARY KEY,
    parent_goal_id TEXT NOT NULL,
    title TEXT NOT NULL,
    worker_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK(status IN ('PENDING', 'READY', 'RUNNING', 'COMPLETED', 'FAILED')),
    token_quota INTEGER NOT NULL,
    tokens_consumed INTEGER DEFAULT 0,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE task_dependencies (
    task_id TEXT NOT NULL,
    depends_on_task_id TEXT NOT NULL,
    PRIMARY KEY (task_id, depends_on_task_id),
    FOREIGN KEY(task_id) REFERENCES tasks(task_id),
    FOREIGN KEY(depends_on_task_id) REFERENCES tasks(task_id)
);

from _thread import lock
from enum import StrEnum
from pathlib import Path
import string
import json
import time
import threading
import random
from typing import TypedDict
from concurrent.futures import ThreadPoolExecutor


class TaskStatus(StrEnum):
    submitted = "submitted"
    done = "done"
    failed = "failed"
    missing = "missing"


class DatabaseRow(TypedDict):
    key: str
    status: TaskStatus
    output: str | None


class Database:
    """
    File-backed database with lock-protected writes.
    """

    def __init__(self, state_file: str):
        self.state_file = Path(state_file)
        self.lock: lock = threading.Lock()
        with self.lock:
            if not self.state_file.exists():
                self.state_file.write_text(json.dumps([]))

    @property
    def rows(self) -> list[DatabaseRow]:
        """
        Read database state from disk.

        Example of output:
        ```
        [
            {"key": "a", "status": "done", "output": "output(a)"},
            {"key": "b", "status": "failed", "output": None},
        ]
        ```
        """
        return list(json.loads(self.state_file.read_text()))

    def _get_row_by_key(self, key: str) -> DatabaseRow | None:
        return next(
            (item for item in self.rows if item["key"] == key),
            None,
        )

    def write_row(self, row: DatabaseRow) -> None:
        """
        Insert or update a database row, based on its key.

        Note: we first re-read the global state, to avoid race conditions with concurrent writes.
        """
        with self.lock:
            rows: list[DatabaseRow] = self.rows
            matching_row: DatabaseRow | None = self._get_row_by_key(row["key"])
            if matching_row is None:
                rows.append(row.copy())
            else:
                row_index = rows.index(matching_row)
                rows[row_index] = row.copy()
            self.state_file.write_text(
                data=json.dumps(
                    obj=rows,
                    indent=2,
                    sort_keys=True,
                )
            )

    def get_task_status(self, key: str) -> TaskStatus:
        row: DatabaseRow | None = self._get_row_by_key(key)
        if row is None:
            return TaskStatus.missing
        else:
            return row["status"]

    def get_task_output(self, key: str) -> str | None:
        row: DatabaseRow | None = self._get_row_by_key(key)
        if row is None:
            return None
        else:
            return row["output"]


database = Database("database.json")


def process_input_and_store_output(input: str):
    # (1) Create database key based on input. In this simple example, it is enough
    # to use the input itself as a key. In a more realistic use case, this will be
    # a combination of multiple details (e.g. the IDs of project, dataset, workflow,
    # task, collection, ...).
    key = input

    # (2) Process existing state and decide how to proceed
    status = database.get_task_status(key)
    if status == TaskStatus.done:
        output = database.get_task_output(key)
        print(f"[{input}] Task has {status=} and {output=}. Exit.")
        return
    elif status == TaskStatus.failed:
        print(f"[{input}] Task has {status=}, and cannot recover. Exit.")
        return
    elif status == TaskStatus.submitted:
        print(
            f"[{input}] Task has {status=}. "
            "In a SLURM use case we would now resume polling the SLURM-job status, "
            "but in the current in-process-execution example we cannot do it and we "
            "should mark the task as failed. Exit."
        )
        database.write_row(dict(key=key, status=TaskStatus.failed, output=None))
        return
    elif status == TaskStatus.missing:
        print(
            f"[{input}] Task was never run. Mark it as '{TaskStatus.submitted}' and run it."
        )
        database.write_row({"key": key, "status": TaskStatus.submitted, "output": None})
    else:
        raise RuntimeError("Unreachable branch")

    # (3) Run task and update state
    runtime = random.uniform(1.0, 5.0)
    print(f"[{input}] Start task execution (sleep for {runtime:.2f} seconds)")
    output = f"output({input})"
    time.sleep(runtime)
    database.write_row({"key": key, "status": TaskStatus.done, "output": output})
    print(f"[{input}] Marked task as '{TaskStatus.done}'.")
    return


if __name__ == "__main__":
    # Submit a task for each alphabet letter, and process at most 2 tasks at a time.
    # This concurrency limit is introduced so that we can simulate a service crash or
    # restart (through Ctrl-C) and observe different statuses for different tasks.
    with ThreadPoolExecutor(max_workers=2) as executor:
        for letter in string.ascii_lowercase:
            executor.submit(process_input_and_store_output, letter)

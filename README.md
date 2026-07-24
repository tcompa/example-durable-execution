Example of durable workflow execution.

Here is an example where we start the program a few times and we stop it via keyboard interruptions (`^C`):

```console

$ rm database.json

$ uv run python3 main.py 
[a] Task was never run. Mark it as 'submitted' and run it.
[b] Task was never run. Mark it as 'submitted' and run it.
[a] Start task execution (sleep for 2.28 seconds)
[b] Start task execution (sleep for 1.27 seconds)
[b] Marked task as 'done'.
[c] Task was never run. Mark it as 'submitted' and run it.
[c] Start task execution (sleep for 3.61 seconds)
^C

$ cat database.json 
[
  {
    "key": "a",
    "output": null,
    "status": "submitted"
  },
  {
    "key": "b",
    "output": "output(b)",
    "status": "done"
  },
  {
    "key": "c",
    "output": null,
    "status": "submitted"
  }
]

$ uv run python3 main.py 
[a] Task has status='submitted'. In a SLURM use case we would now resume polling the SLURM-job status, but in the current in-process-execution example we cannot do it and we should mark the task as failed. Exit.
[b] Task has status='done' and output='output(b)'. Exit.
[c] Task has status='submitted'. In a SLURM use case we would now resume polling the SLURM-job status, but in the current in-process-execution example we cannot do it and we should mark the task as failed. Exit.
[d] Task was never run. Mark it as 'submitted' and run it.
[e] Task was never run. Mark it as 'submitted' and run it.
[d] Start task execution (sleep for 3.52 seconds)
[e] Start task execution (sleep for 3.05 seconds)
[e] Marked task as 'done'.
[f] Task was never run. Mark it as 'submitted' and run it.
[f] Start task execution (sleep for 4.00 seconds)
[d] Marked task as 'done'.
[g] Task was never run. Mark it as 'submitted' and run it.
[g] Start task execution (sleep for 4.42 seconds)
^C

$ cat database.json 
[
  {
    "key": "a",
    "output": null,
    "status": "failed"
  },
  {
    "key": "b",
    "output": "output(b)",
    "status": "done"
  },
  {
    "key": "c",
    "output": null,
    "status": "failed"
  },
  {
    "key": "d",
    "output": "output(d)",
    "status": "done"
  },
  {
    "key": "e",
    "output": "output(e)",
    "status": "done"
  },
  {
    "key": "f",
    "output": null,
    "status": "submitted"
  },
  {
    "key": "g",
    "output": null,
    "status": "submitted"
  }
] 
```
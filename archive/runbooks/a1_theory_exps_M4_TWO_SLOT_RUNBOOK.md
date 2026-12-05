# M4 extreme runner: two total compute workers

This is only for the remaining experiment IDs 1, 3, 7. Experiment 2's
480-cell checkpoint is complete; IDs 4 and 6 are also excluded. Existing
JSONL cells stay in place. Do not run the old `run_all_cpu.py --parallel`
against this output while the scheduler is active.

## Process and checkpoints

- One scheduler, two slots. Each experiment child receives `--workers 1`
  and BLAS/OpenMP variables are set to one in the LaunchAgent. Experiment
  7's controller has exactly one pool compute worker; experiments 1 and
  3 are serial. Queue order: exp7 and exp1 first, exp3 next.
- On M4, a local LaunchAgent was registered as
  `gui/$(id -u)/com.misaya.icml.exp-extreme-two-slots`; it is detached from
  the calling assistant/terminal and restarts if the scheduler itself fails.
  Run `~/a1_runs/extreme/resume_cpu.command` after logout/reboot to reattach it
  to the current GUI login. The plist and logs are in the output directory.
- The scheduler holds an exclusive local flock. It refuses a duplicate
  scheduler or an old recorded compute group. Saved keys are de-duplicated
  and only missed/in-flight cells are redone. Three failed/no-progress
  exits per experiment are recorded and cap automatic retries.
- Inspect `~/a1_runs/extreme/extreme-two-slots-state.json` and
  `extreme-two-slots-progress.jsonl`. Rates are linear estimates based on
  ≥3 checkpoints in the most recent 15 minutes; early snapshots include
  pre-migration cells. No ETA for a paused job, queued job, or a window
  without enough checkpoint observations. Cell workload is heterogeneous.

## Give eligible replays priority

A replay process can hold an exclusive flock on
`~/a1_runs/extreme/replay_priority.lock` for its whole session.
Do not remove or rotate the lock file while a process holds it.
The scheduler checks every 3s, pauses its own two worker groups in memory,
retains all progress, and launches nothing while the lock is held.
After releasing the lock the scheduler `SIGCONT`s its groups. Existing
checkpoint data need not be written or replaced by the replay.

Python wrapper around an already-planned replay command:

    import fcntl, json, subprocess, time
    from pathlib import Path
    d = Path.home() / "a1_runs/extreme"
    with (d/"replay_priority.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        state = d/"extreme-two-slots-state.json"
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if state.exists() and json.loads(state.read_text())["priority_paused"]:
                break
            time.sleep(.25)
        subprocess.run(replay_cmd, check=True)

The current live test confirmed both groups enter state T on lock acquire
and continue after release. The lock is cooperative; the scheduler also
runs at a lower nice priority than foreground jobs if a caller cannot
participate.

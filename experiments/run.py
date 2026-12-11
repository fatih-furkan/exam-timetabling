"""Run an experiment suite in parallel and append one JSON line per solver run.

    python -m experiments.run --suite main --workers 12

Greedy runs once per (scenario, weights, instance). Hill Climbing and both
Simulated Annealing variants then start from that same Greedy schedule with
every algorithm seed. Finished runs are skipped, so an interrupted suite can be
restarted with the same command.
"""

import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict, fields
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

from algorithms import solve
from core import ExamAssignment, SolverConfig, generate_university

from .scenarios import SUITES, Suite, local_solver_options

RESULTS_DIR = Path(__file__).resolve().parent / "results-credit-load"


@lru_cache(maxsize=8)
def _university(scenario_config, instance_seed):
    return generate_university(scenario_config, seed=instance_seed)


def _penalty(breakdown):
    if breakdown is None:
        return None
    return {"raw": asdict(breakdown.raw), "weighted": asdict(breakdown.weighted), "total": breakdown.total}


def encode_schedule(schedule):
    if schedule is None:
        return None
    return {str(c): [a.timeslot_id, list(a.room_ids)] for c, a in sorted(schedule.items())}


def decode_schedule(encoded):
    return {int(c): ExamAssignment(slot, tuple(rooms)) for c, (slot, rooms) in encoded.items()}


def run_key(row):
    return row["scenario"], row["weights"], row["instance_seed"], row["algorithm"], row["seed"]


def _task(job):
    """Run one solver configuration in a worker process and return a result row."""
    suite, scenario, weights_name, instance_seed, algorithm, seed, start = job
    university = _university(suite.scenarios[scenario], instance_seed)
    weights = suite.weights[weights_name]
    if algorithm == "greedy":
        config = SolverConfig(algorithm="greedy", seed=seed, weights=weights)
    else:
        config = SolverConfig(
            seed=seed, iterations=suite.iterations, weights=weights,
            initial_schedule=decode_schedule(start), **local_solver_options(algorithm, suite.iterations),
        )
    result = solve(university, config)
    history = []
    if algorithm != "greedy":
        last = len(result.history) - 1
        history = [
            [step.iteration, step.current_penalty, step.best_penalty]
            for index, step in enumerate(result.history)
            if step.iteration % suite.history_every == 0 or index == last
        ]
    return {
        "suite": suite.name, "scenario": scenario, "weights": weights_name,
        "instance_seed": instance_seed, "algorithm": algorithm, "seed": seed,
        "solver_options": {
            f.name: getattr(config, f.name) for f in fields(config)
            if f.name not in ("initial_schedule", "weights")
        },
        "weight_values": asdict(weights),
        "courses": len(university.courses), "students": len(university.students),
        "success": result.success, "message": result.message,
        "elapsed_seconds": result.elapsed_seconds, "evaluated_solutions": result.evaluated_solutions,
        "initial_penalty": _penalty(result.initial_penalty), "final_penalty": _penalty(result.final_penalty),
        "schedule": encode_schedule(result.schedule), "history": history,
    }


def load_rows(path):
    if not path.exists():
        return []
    rows = []
    with path.open() as handle:
        for line in handle:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass  # a line cut off by an interrupted run; it is simply rerun
    return rows


def _git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _run_phase(jobs, pool, path, done, workers, log):
    jobs = [job for job in jobs if (job[1], job[2], job[3], job[4], job[5]) not in done]
    if not jobs:
        return
    commit = _git_commit()
    started = time.perf_counter()
    if path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n"):
        with path.open("a") as handle:
            handle.write("\n")  # never glue a new row onto a line cut off by an interrupted run
    with path.open("a") as handle:
        results = pool.imap_unordered(_task, jobs) if pool else map(_task, jobs)
        for count, row in enumerate(results, 1):
            row["workers"] = workers
            row["commit"] = commit
            handle.write(json.dumps(row) + "\n")
            handle.flush()
            done[run_key(row)] = row
            total = row["final_penalty"]["total"] if row["success"] else None
            log(f"[{row['suite']}] {count}/{len(jobs)} {row['scenario']}/{row['weights']}/"
                f"{row['instance_seed']} {row['algorithm']} s{row['seed']} "
                f"ok={row['success']} total={total} {row['elapsed_seconds']:.1f}s "
                f"(elapsed {time.perf_counter() - started:.0f}s)")


def run_suite(suite: Suite, output_dir=RESULTS_DIR, workers=12, log=print):
    """Run every missing job of ``suite`` and return the result file path."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{suite.name}.jsonl"
    rows = load_rows(path)
    weights_by_name = {
        name: json.loads(json.dumps(asdict(suite.weights[name])))
        for _, name in suite.cases
    }
    for row in rows:
        name = row["weights"]
        if name in weights_by_name and row.get("weight_values") != weights_by_name[name]:
            raise ValueError(f"{path} contains results with different penalty settings. Choose another --output directory.")
    done = {run_key(row): row for row in rows}
    instances = [(s, w, i) for s, w in suite.cases for i in suite.instance_seeds]

    pool = Pool(workers) if workers > 1 else None
    try:
        greedy_jobs = [(suite, s, w, i, "greedy", suite.greedy_seed, None) for s, w, i in instances]
        _run_phase(greedy_jobs, pool, path, done, workers, log)
        local_jobs = []
        for s, w, i in instances:
            start = done[(s, w, i, "greedy", suite.greedy_seed)]
            if not start["success"]:
                continue  # counted as a failed search; no local search without a start
            local_jobs.extend(
                (suite, s, w, i, variant, seed, start["schedule"])
                for variant in suite.local_variants for seed in suite.algorithm_seeds
            )
        # Longest jobs first keeps all workers busy until the end.
        local_jobs.sort(key=lambda job: -suite.scenarios[job[1]].faculty_count)
        _run_phase(local_jobs, pool, path, done, workers, log)
    finally:
        if pool:
            pool.close()
            pool.join()
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--suite", required=True, nargs="+", choices=sorted(SUITES))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--output", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)
    for name in args.suite:
        path = run_suite(SUITES[name], args.output, args.workers,
                         log=lambda message: print(message, flush=True))
        print(f"[{name}] done: {path}", flush=True)


if __name__ == "__main__":
    sys.exit(main())

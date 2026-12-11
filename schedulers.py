"""Single-core, zero-context-switch-cost scheduling simulations."""
from collections import deque
from models import Job, JobResult, Segment, Simulation


def _finish(name: str, jobs: list[Job], segments: list[Segment], first: dict[str, int], done: dict[str, int]) -> Simulation:
    by_id = {j.job_id: j for j in jobs}
    rows = []
    for j in jobs:
        completion = done[j.job_id]
        turnaround = completion - j.arrival
        rows.append(JobResult(j.job_id, j.arrival, j.burst, completion,
                              turnaround, turnaround - j.burst,
                              first[j.job_id] - j.arrival))
    return Simulation(name, segments, rows)


def _append(segments: list[Segment], start: int, end: int, job_id: str | None) -> None:
    if start == end:
        return
    if segments and segments[-1].job_id == job_id and segments[-1].end == start:
        old = segments[-1]
        segments[-1] = Segment(old.start, end, job_id)
    else:
        segments.append(Segment(start, end, job_id))


def fcfs(jobs: list[Job]) -> Simulation:
    ordered = sorted(jobs, key=lambda j: (j.arrival, j.job_id))
    t, segments, first, done = 0, [], {}, {}
    for j in ordered:
        if t < j.arrival:
            _append(segments, t, j.arrival, None)
            t = j.arrival
        first[j.job_id] = t
        _append(segments, t, t + j.burst, j.job_id)
        t += j.burst
        done[j.job_id] = t
    return _finish("FCFS", jobs, segments, first, done)


def srtf(jobs: list[Job]) -> Simulation:
    remaining = {j.job_id: j.burst for j in jobs}
    first, done, segments = {}, {}, []
    t = 0
    while len(done) < len(jobs):
        ready = [j for j in jobs if j.arrival <= t and remaining[j.job_id] > 0]
        if not ready:
            next_t = min(j.arrival for j in jobs if remaining[j.job_id] > 0)
            _append(segments, t, next_t, None)
            t = next_t
            continue
        j = min(ready, key=lambda x: (remaining[x.job_id], x.arrival, x.job_id))
        first.setdefault(j.job_id, t)
        _append(segments, t, t + 1, j.job_id)
        remaining[j.job_id] -= 1
        t += 1
        if remaining[j.job_id] == 0:
            done[j.job_id] = t
    return _finish("SRTF", jobs, segments, first, done)


RR_QUANTUM = 2


def round_robin(jobs: list[Job], quantum: int = RR_QUANTUM) -> Simulation:
    """RR: arrivals at a slice boundary enter the queue before the preempted job."""
    pending = sorted(jobs, key=lambda j: (j.arrival, j.job_id))
    remaining = {j.job_id: j.burst for j in jobs}
    first, done, segments = {}, {}, []
    q, t, i = deque(), 0, 0
    while len(done) < len(jobs):
        while i < len(pending) and pending[i].arrival <= t:
            q.append(pending[i]); i += 1
        if not q:
            next_t = pending[i].arrival
            _append(segments, t, next_t, None)
            t = next_t
            continue
        j = q.popleft()
        first.setdefault(j.job_id, t)
        run = min(quantum, remaining[j.job_id])
        _append(segments, t, t + run, j.job_id)
        t += run
        remaining[j.job_id] -= run
        while i < len(pending) and pending[i].arrival <= t:
            q.append(pending[i]); i += 1
        if remaining[j.job_id] == 0:
            done[j.job_id] = t
        else:
            q.append(j)
    return _finish(f"RR (q={quantum})", jobs, segments, first, done)


ALGORITHMS = {"FCFS": fcfs, "SRTF": srtf, "RR (q=2)": round_robin}

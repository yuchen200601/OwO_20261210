"""Shared data structures for the CPU scheduling demo."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    job_id: str
    arrival: int
    burst: int
    task_type: str = ""
    priority: int | None = None
    deadline: int | None = None


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    job_id: str | None  # None means the CPU is idle.


@dataclass(frozen=True)
class JobResult:
    job_id: str
    arrival: int
    burst: int
    completion: int
    turnaround: int
    waiting: int
    response: int
    task_type: str = ""
    priority: int | None = None
    deadline: int | None = None


@dataclass
class Simulation:
    algorithm: str
    segments: list[Segment]
    results: list[JobResult]

    @property
    def averages(self) -> dict[str, float]:
        n = len(self.results)
        return {key: sum(getattr(r, key) for r in self.results) / n
                for key in ("waiting", "turnaround", "response")}

    @property
    def deadline_summary(self) -> dict[str, float | int | None]:
        """Deadline metrics use only jobs with a declared deadline."""
        due = [r for r in self.results if r.deadline is not None]
        if not due:
            return {"count": 0, "average_response": None, "missed": 0, "miss_rate": None}
        missed = sum(r.completion > r.deadline for r in due)
        return {
            "count": len(due),
            "average_response": sum(r.response for r in due) / len(due),
            "missed": missed,
            "miss_rate": missed / len(due),
        }

"""Deterministic, seeded examples matching the four assignment scenarios."""
import random
from models import Job

SCENARIOS = [("長短工作混合", 4), ("同時到達", 4), ("分批到達", 3), ("突發負載", 4)]
BASE_SEED = 20261203


def generate_batches() -> list[dict]:
    batches = []
    index = 0
    for scenario, count in SCENARIOS:
        for _ in range(count):
            index += 1
            seed = BASE_SEED + index
            rng = random.Random(seed)
            n = rng.randint(20, 24) if scenario == "突發負載" else rng.randint(10, 14)
            if scenario == "長短工作混合":
                jobs = [Job("P01", 0, rng.randint(16, 22))]
                jobs += [Job(f"P{i:02d}", rng.randint(1, 10), rng.randint(1, 4)) for i in range(2, n + 1)]
            elif scenario == "同時到達":
                jobs = [Job(f"P{i:02d}", 0, rng.randint(2, 10)) for i in range(1, n + 1)]
                shared = rng.randint(2, 8)
                jobs[0] = Job(jobs[0].job_id, 0, shared)
                jobs[1] = Job(jobs[1].job_id, 0, shared)
            elif scenario == "分批到達":
                gap = rng.randint(3, 7)
                jobs = [Job(f"P{i:02d}", 0, rng.randint(1, 3)) for i in range(1, 5)]
                jobs += [Job(f"P{i:02d}", gap, rng.randint(1, 3)) for i in range(5, 9)]
                jobs += [Job(f"P{i:02d}", gap * 3, rng.randint(1, 3)) for i in range(9, n + 1)]
            else:
                jobs = [Job(f"P{i:02d}", rng.randint(0, 3), rng.randint(2, 9)) for i in range(1, n + 1)]
            batches.append({"name": f"第 {index:02d} 批｜{scenario}", "scenario": scenario,
                            "seed": seed, "jobs": jobs})
    return batches


def hand_check_batch() -> dict:
    """Small, non-statistical example with easy-to-check expected outcomes."""
    return {"name": "手算核對（不列入 15 批）", "scenario": "共同核對", "seed": "固定",
            "jobs": [Job("P1", 0, 5), Job("P2", 1, 2), Job("P3", 8, 3)]}


def satellite_batches() -> list[dict]:
    """The two shared workloads for week two: normal and burst conditions."""
    normal = [
        Job("I01", 0, 6, "影像前處理", 2),
        Job("M01", 1, 2, "地圖與任務輸出", 3),
        Job("A01", 3, 2, "異常候選評分", 1, 10),
        Job("I02", 7, 5, "影像前處理", 2),
        Job("M02", 8, 2, "地圖與任務輸出", 3),
        Job("A02", 11, 2, "異常候選評分", 1, 20),
        Job("M03", 16, 2, "地圖與任務輸出", 3),
    ]
    burst = [
        Job("I01", 0, 8, "影像前處理", 2),
        Job("M01", 0, 3, "地圖與任務輸出", 3),
        Job("A01", 1, 2, "異常候選評分", 1, 8),
        Job("I02", 1, 7, "影像前處理", 2),
        Job("M02", 2, 3, "地圖與任務輸出", 3),
        Job("A02", 2, 2, "異常候選評分", 1, 10),
        Job("I03", 3, 8, "影像前處理", 2),
        Job("M03", 3, 3, "地圖與任務輸出", 3),
        Job("A03", 4, 2, "異常候選評分", 1, 12),
    ]
    return [
        {"name": "第二週｜正常情境", "scenario": "正常", "seed": "固定", "jobs": normal},
        {"name": "第二週｜突發情境", "scenario": "突發", "seed": "固定", "jobs": burst},
    ]


def save_batches(path: str = "datasets.json") -> None:
    """Write first-week batches and both week-two shared workloads to JSON."""
    import json
    payload = []
    for batch in generate_batches() + satellite_batches():
        payload.append({"name": batch["name"], "scenario": batch["scenario"], "seed": batch["seed"],
                        "jobs": [{"job_id": j.job_id, "arrival": j.arrival, "burst": j.burst,
                                  "task_type": j.task_type, "priority": j.priority, "deadline": j.deadline}
                                 for j in batch["jobs"]]})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

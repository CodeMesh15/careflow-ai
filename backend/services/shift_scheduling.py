"""Deterministic qualification-aware shift scheduling."""

from __future__ import annotations

from collections import defaultdict


def generate_schedule(staff: list[dict], shifts: list[dict]) -> dict:
    assignments_count = defaultdict(int)
    assignments = []
    uncovered_total = 0

    def candidates(shift_id: str, qualification: str | None, selected: set[str]) -> list[dict]:
        available = [
            member for member in staff
            if member["id"] not in selected
            and shift_id in member.get("available_shifts", [])
            and assignments_count[member["id"]] < member.get("max_assignments", 99)
            and (not qualification or qualification in member.get("qualifications", []))
        ]
        return sorted(available, key=lambda member: (
            assignments_count[member["id"]],
            shift_id not in member.get("preferred_shifts", []),
            member["name"].casefold(),
        ))

    for shift in shifts:
        selected: list[dict] = []
        selected_ids: set[str] = set()
        missing_qualifications = []
        for qualification in shift.get("required_qualifications", []):
            pool = candidates(shift["id"], qualification, selected_ids)
            if not pool:
                missing_qualifications.append(qualification)
                continue
            member = pool[0]
            selected.append(member)
            selected_ids.add(member["id"])
            assignments_count[member["id"]] += 1

        while len(selected) < shift.get("required_staff", 1):
            pool = candidates(shift["id"], None, selected_ids)
            if not pool:
                break
            member = pool[0]
            selected.append(member)
            selected_ids.add(member["id"])
            assignments_count[member["id"]] += 1

        uncovered = max(0, shift.get("required_staff", 1) - len(selected))
        uncovered_total += uncovered
        assignments.append({
            "shift_id": shift["id"], "label": shift["label"],
            "assigned_staff": [
                {"id": member["id"], "name": member["name"], "qualifications": member.get("qualifications", [])}
                for member in selected
            ],
            "required_staff": shift.get("required_staff", 1),
            "uncovered_positions": uncovered,
            "missing_qualifications": missing_qualifications,
            "status": "covered" if uncovered == 0 and not missing_qualifications else "review",
        })

    counts = list(assignments_count.values()) or [0]
    fairness_gap = max(counts) - min(counts)
    score = max(0, 100 - uncovered_total * 25 - sum(len(item["missing_qualifications"]) for item in assignments) * 15 - fairness_gap * 3)
    return {
        "assignments": assignments,
        "uncovered_positions": uncovered_total,
        "fairness_gap": fairness_gap,
        "score": score,
        "status": "ready" if uncovered_total == 0 and all(not item["missing_qualifications"] for item in assignments) else "review",
        "method": "qualification-fairness-greedy-v1",
        "human_review_required": True,
    }

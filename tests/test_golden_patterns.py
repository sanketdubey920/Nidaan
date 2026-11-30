"""Golden test verifying all eight planted patterns are detected."""

from __future__ import annotations

from app.engine import build_engine_state


def test_golden_all_eight_planted_patterns_detected() -> None:
    state = build_engine_state()

    # 1. Tanker-loop pipeline damage in SYN-W01
    w01_cases = [c for c in state.cases if c.ward == "SYN-W01"]
    assert len(w01_cases) >= 1
    assert any(c.symptom_loop for c in w01_cases)

    # 2. Transformer overload -> water-pump failure (lag 1-2 days) in SYN-W02
    assert any(
        h.ward == "SYN-W02"
        and h.source_department == "Energy"
        and h.target_department == "Public Health Engineering"
        for h in state.cross_dept_hints
    )

    # 3. Information-gap cluster in SYN-W03
    w03_cases = [c for c in state.cases if c.ward == "SYN-W03"]
    assert any(c.cause.cause_type.value == "INFORMATION_GAP" for c in w03_cases)

    # 4. Force-closure-heavy unit with template remarks in SYN-W04
    w04_int = [
        u for u in state.integrity if u.unit_name == "SYN-W04" and not u.suppressed
    ]
    assert len(w04_int) >= 1
    assert any(
        (u.force_closure_rate or 0) >= 0.4 and (u.template_remark_rate or 0) >= 0.4
        for u in w04_int
    )

    # 5. Policy-gap issue across 6 wards (Escalation Radar)
    assert len(state.escalations) >= 1
    assert any(e.ward_count >= 5 for e in state.escalations)

    # 6. Emerging burst in last two weeks in SYN-W11
    assert any(a.ward == "SYN-W11" for a in state.burst_alerts)

    # 7. Silent ward SYN-W19
    assert any(s.ward == "SYN-W19" for s in state.silent_areas)

    # 8. Repeat filer in SYN-W12 does NOT inflate distinct complainants into a fake case
    w12_cases = [c for c in state.cases if c.ward == "SYN-W12"]
    assert all(c.distinct_complainants >= 3 for c in w12_cases)

"""Deterministic synthetic data generator for NIDAAN.

Generates de-identified synthetic complaints (~600 rows over 26 weeks),
synthetic wards, and planted intervention records. Deliberately excludes
any officer-identity column.
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from app.config import (
    DATA_DIR,
    HMAC_SECRET,
    RANDOM_SEED,
    SYNTHETIC_COMPLAINTS_PATH,
    WARDS_PATH,
)

START_DATE = datetime(2026, 5, 1, 9, 0, 0)
DISTRICTS = [
    "Synthetic District North",
    "Synthetic District South",
    "Synthetic District East",
    "Synthetic District West",
]

COLUMNS = [
    "complaint_id",
    "created_at",
    "closed_at",
    "district",
    "ward",
    "department",
    "service_category",
    "text",
    "language",
    "complainant_hash",
    "status",
    "closure_type",
    "closure_remark",
    "reopened",
    "action_type",
    "escalation_level",
]


def _hash_complainant(raw_id: str) -> str:
    """Compute salted HMAC-SHA256 hash for distinct-complainant dedup only."""
    return hmac.new(
        HMAC_SECRET.encode("utf-8"), raw_id.encode("utf-8"), hashlib.sha256
    ).hexdigest()[:16]


def build_wards(rng: random.Random) -> list[dict[str, str | int]]:
    """Create 20 synthetic wards across 4 synthetic districts."""
    wards: list[dict[str, str | int]] = []
    for idx in range(1, 21):
        ward_code = f"SYN-W{idx:02d}"
        district = DISTRICTS[(idx - 1) // 5]
        pop = 42000 if idx == 19 else rng.randint(14000, 32000)
        wards.append(
            {
                "ward": ward_code,
                "ward_name": f"Synthetic Ward {idx:02d}",
                "district": district,
                "population": pop,
                "is_synthetic": "true",
            }
        )
    return wards


def _make_row(
    cid: int,
    created_at: datetime,
    ward_info: dict[str, str | int],
    dept: str,
    cat: str,
    text: str,
    lang: str,
    complainant: str,
    closure_type: str,
    remark: str,
    action_type: str,
    esc_level: str,
    reopened: bool = False,
    close_days: int = 3,
) -> dict[str, str]:
    """Construct a single complaint dictionary."""
    closed_at = (
        ""
        if closure_type == "PENDING"
        else (created_at + timedelta(days=close_days)).isoformat()
    )
    status = "OPEN" if closure_type == "PENDING" else "CLOSED"
    return {
        "complaint_id": f"CMP-{cid:05d}",
        "created_at": created_at.isoformat(),
        "closed_at": closed_at,
        "district": str(ward_info["district"]),
        "ward": str(ward_info["ward"]),
        "department": dept,
        "service_category": cat,
        "text": text,
        "language": lang,
        "complainant_hash": _hash_complainant(complainant),
        "status": status,
        "closure_type": closure_type,
        "closure_remark": remark,
        "reopened": str(reopened).lower(),
        "action_type": action_type,
        "escalation_level": esc_level,
    }


def _pattern_1_tanker_loop(
    wards: list[dict[str, str | int]], start_id: int
) -> list[dict[str, str]]:
    """Pattern 1: Tanker-loop pipeline damage in SYN-W01 (before Aug 15 intervention)."""
    samples = [
        (
            "Main water pipeline phati hai, 5 din se pani nahi aa raha, tanker bhejo",
            "hinglish",
        ),
        ("मुख्य पाइपलाइन फटी है, पीने का पानी नहीं आ रहा, टैंकर भिजवाएं", "hi"),
        ("Broken drinking water pipeline in lane 4, no tap supply, send tanker", "en"),
        ("Paip line tuti hui hai, nal me pani bilkul band hai", "hinglish"),
        ("पेयजल पाइपलाइन लीकेज के कारण जल आपूर्ति बंद है", "hi"),
        ("Water pipe burst near school, supply stopped for 4 days", "en"),
        ("Pani ki pipeline phati hai, asthai tanker ki vyavastha karein", "hinglish"),
        ("पाइप लाइन टूटने से पानी नहीं मिल रहा है", "hi"),
        ("Drinking water main pipe damaged, zero tap water supply", "en"),
        ("Nal me pani nahi hai, paip likaj ho raha hai", "hinglish"),
    ]
    rows: list[dict[str, str]] = []
    w1 = wards[0]
    for i, (txt, lang) in enumerate(samples):
        dt = START_DATE + timedelta(days=45 + i * 3)
        rows.append(
            _make_row(
                start_id + i,
                dt,
                w1,
                "Public Health Engineering",
                "water",
                txt,
                lang,
                f"p1_citizen_{i % 7}",
                "RESOLVED",
                "Temporary water tanker dispatched to locality.",
                "TEMPORARY_RELIEF",
                "L1",
                reopened=(i % 3 == 0),
                close_days=2,
            )
        )
    return rows


def _pattern_2_cross_dept(
    wards: list[dict[str, str | int]], start_id: int
) -> list[dict[str, str]]:
    """Pattern 2: Transformer overload followed by water-pump failure (1-2 day lag) in SYN-W02."""
    rows: list[dict[str, str]] = []
    w2 = wards[1]
    cid = start_id
    for day in range(10, 150, 7):
        dt_power = START_DATE + timedelta(days=day)
        rows.append(
            _make_row(
                cid,
                dt_power,
                w2,
                "Energy",
                "power",
                (
                    "Transformer overload se bijli cut aur low voltage ho raha hai"
                    if day % 2 == 0
                    else "ट्रांसफार्मर ओवरलोड होने से बिजली कटौती हो रही है"
                ),
                "hinglish" if day % 2 == 0 else "hi",
                f"p2_elec_{day}",
                "RESOLVED",
                "Temporary fuse replaced on transformer.",
                "TEMPORARY_RELIEF",
                "L1",
                close_days=1,
            )
        )
        cid += 1
        dt_water = dt_power + timedelta(days=1)
        rows.append(
            _make_row(
                cid,
                dt_water,
                w2,
                "Public Health Engineering",
                "water",
                (
                    "Water pump motor tripped after voltage issue, no water supply"
                    if day % 2 == 0
                    else "पंप मोटर बंद होने से पानी की सप्लाई नहीं आ रही है"
                ),
                "en" if day % 2 == 0 else "hi",
                f"p2_water_{day}",
                "RESOLVED",
                "Pump restarted after voltage stabilised.",
                "TEMPORARY_RELIEF",
                "L1",
                close_days=1,
            )
        )
        cid += 1
    return rows


def _pattern_3_info_gap(
    wards: list[dict[str, str | int]], start_id: int
) -> list[dict[str, str]]:
    """Pattern 3: Information-gap cluster of ineligible scheme complaints in SYN-W03."""
    texts = [
        (
            "Pension yojana form reject ho gaya, patrata niyam clear nahi hai",
            "hinglish",
        ),
        ("वृद्धावस्था पेंशन योजना पात्रता की जानकारी नहीं मिली, आवेदन अस्वीकृत", "hi"),
        (
            "Scheme eligibility rule unclear, ration card form rejected without reason",
            "en",
        ),
        ("Yojana patrata dastavez kya chahiye, form reject kar diya", "hinglish"),
        ("योजना के दस्तावेज और पात्रता नियम की स्पष्ट जानकारी नहीं है", "hi"),
        ("Ineligible rejection on pension scheme, no document checklist given", "en"),
    ]
    rows: list[dict[str, str]] = []
    w3 = wards[2]
    for i in range(14):
        txt, lang = texts[i % len(texts)]
        dt = START_DATE + timedelta(days=50 + i * 2)
        rows.append(
            _make_row(
                start_id + i,
                dt,
                w3,
                "Urban Administration",
                "welfare",
                txt,
                lang,
                f"p3_citizen_{i % 9}",
                "REJECTED_INELIGIBLE",
                "Rejected ineligible.",
                "INFORMATION" if i % 4 == 0 else "NONE",
                "L1",
                close_days=2,
            )
        )
    return rows


def _pattern_4_force_closure(
    wards: list[dict[str, str | int]], start_id: int
) -> list[dict[str, str]]:
    """Pattern 4: Force-closure-heavy unit with template remarks in SYN-W04."""
    texts = [
        ("Sadak par bada gaddha hai, kichad aur waterlogging ho rahi hai", "hinglish"),
        ("मुख्य सड़क पर गड्ढे हैं और कचरा जमा है", "hi"),
        ("Road pothole and open sewer overflow near market", "en"),
    ]
    rows: list[dict[str, str]] = []
    w4 = wards[3]
    for i in range(16):
        txt, lang = texts[i % len(texts)]
        dt = START_DATE + timedelta(days=90 + i * 2)
        ctype = "FORCE_CLOSED" if i < 10 else "RESOLVED"
        remark = (
            "नियमानुसार निराकरण किया गया"
            if i < 12
            else "Allotted funds under general budget head."
        )
        rows.append(
            _make_row(
                start_id + i,
                dt,
                w4,
                "Urban Administration",
                "roads",
                txt,
                lang,
                f"p4_citizen_{i % 10}",
                ctype,
                remark,
                "NONE",
                "L1",
                reopened=(i % 3 == 0),
                close_days=1,
            )
        )
    return rows


def _pattern_5_policy_gap(
    wards: list[dict[str, str | int]], start_id: int
) -> list[dict[str, str]]:
    """Pattern 5: Policy-gap issue across 6 wards (SYN-W05..SYN-W10) within 60 days."""
    texts = [
        (
            "Rashan card me gehu chawal quota kam mil raha hai, kotedar niyam bata raha hai",
            "hinglish",
        ),
        ("राशन कार्ड में खाद्यान्न पात्रता को लेकर पूरे क्षेत्र में समस्या है", "hi"),
        (
            "PDS ration quota mismatch across ward ration dealers, policy clarity needed",
            "en",
        ),
    ]
    rows: list[dict[str, str]] = []
    cid = start_id
    for w_idx in range(4, 10):
        ward_info = wards[w_idx]
        for j in range(4):
            txt, lang = texts[(w_idx + j) % len(texts)]
            dt = START_DATE + timedelta(days=120 + (w_idx - 4) * 5 + j * 3)
            rows.append(
                _make_row(
                    cid,
                    dt,
                    ward_info,
                    "Urban Administration",
                    "welfare",
                    txt,
                    lang,
                    f"p5_w{w_idx}_{j}",
                    "RESOLVED" if j % 2 == 0 else "FORCE_CLOSED",
                    "Closed at ward level.",
                    "NONE",
                    "L1" if j < 3 else "L2",
                    close_days=3,
                )
            )
            cid += 1
    return rows


def _pattern_6_emerging_burst(
    wards: list[dict[str, str | int]], start_id: int
) -> list[dict[str, str]]:
    """Pattern 6: Emerging burst in last two weeks in SYN-W11."""
    rows: list[dict[str, str]] = []
    w11 = wards[10]
    cid = start_id
    # Low baseline for first 23 weeks
    for wk in range(0, 23, 2):
        dt = START_DATE + timedelta(days=wk * 7 + 1)
        rows.append(
            _make_row(
                cid,
                dt,
                w11,
                "Public Health Engineering",
                "water",
                "Routine water pressure check requested",
                "en",
                f"p6_base_{wk}",
                "RESOLVED",
                "Pressure verified.",
                "ROOT_REPAIR",
                "L1",
                close_days=2,
            )
        )
        cid += 1
    # Burst in last 14 days (days 168..178)
    for d_off in [170, 171, 172]:
        for k in range(7):
            dt = START_DATE + timedelta(days=d_off, hours=k)
            rows.append(
                _make_row(
                    cid,
                    dt,
                    w11,
                    "Public Health Engineering",
                    "water",
                    (
                        "Ganda pani aur pipeline leakage se bimari fail rahi hai"
                        if k % 2 == 0
                        else "पेयजल लाइन में सीवर का गंदा पानी मिल रहा है"
                    ),
                    "hinglish" if k % 2 == 0 else "hi",
                    f"p6_burst_{d_off}_{k}",
                    "PENDING",
                    "",
                    "NONE",
                    "L1",
                )
            )
            cid += 1
    return rows


def _pattern_7_and_8_and_noise(
    wards: list[dict[str, str | int]], start_id: int, rng: random.Random
) -> list[dict[str, str]]:
    """Pattern 7 (silent ward SYN-W19), Pattern 8 (repeat filer SYN-W12), and background noise."""
    rows: list[dict[str, str]] = []
    cid = start_id
    # Pattern 7: Silent ward SYN-W19 gets only 2 complaints
    for i in range(2):
        rows.append(
            _make_row(
                cid,
                START_DATE + timedelta(days=30 + i * 60),
                wards[18],
                "Urban Administration",
                "roads",
                "Streetlight repair near main chowk",
                "en",
                f"p7_c_{i}",
                "RESOLVED",
                "Streetlight bulb replaced.",
                "ROOT_REPAIR",
                "L1",
            )
        )
        cid += 1

    # Pattern 8: Single repeat filer in SYN-W12 (same complainant_hash 8 times)
    for i in range(8):
        rows.append(
            _make_row(
                cid,
                START_DATE + timedelta(days=20 + i * 2),
                wards[11],
                "Urban Administration",
                "sanitation",
                "Ghar ke bahar kachra aur naali safai nahi hui hai",
                "hinglish",
                "p8_single_repeat_filer",
                "RESOLVED",
                "Sanitation team cleaned drain.",
                "TEMPORARY_RELIEF",
                "L1",
            )
        )
        cid += 1

    # Control wards SYN-W13 and SYN-W14 for DiD impact baseline
    for w_idx, cat, dept in [
        (12, "water", "Public Health Engineering"),
        (13, "welfare", "Urban Administration"),
    ]:
        for wk in range(26):
            for _ in range(2):
                dt = START_DATE + timedelta(days=wk * 7 + rng.randint(0, 6))
                rows.append(
                    _make_row(
                        cid,
                        dt,
                        wards[w_idx],
                        dept,
                        cat,
                        (
                            "Water supply low pressure in morning"
                            if cat == "water"
                            else "Ration card update query pending"
                        ),
                        "en",
                        f"ctrl_{w_idx}_{wk}_{cid}",
                        "RESOLVED",
                        "Checked and addressed.",
                        "TEMPORARY_RELIEF",
                        "L1",
                    )
                )
                cid += 1

    # Pure background noise across remaining wards to reach ~600 total rows
    noise_pool = [
        ("Public Health Engineering", "water", "पानी की टंकी की सफाई नहीं हुई है", "hi"),
        (
            "Public Health Engineering",
            "water",
            "Nal me pani kam pressure se aa raha hai",
            "hinglish",
        ),
        (
            "Public Health Engineering",
            "water",
            "Water supply valve damaged in sector B",
            "en",
        ),
        ("Energy", "power", "बिजली के खंभे पर तार ढीले हैं, करंट का खतरा", "hi"),
        ("Energy", "power", "Bijli meter reading galat aayi hai", "hinglish"),
        ("Energy", "power", "Frequent power outage during evening hours", "en"),
        (
            "Urban Administration",
            "roads",
            "सड़क मरम्मत और नाली निर्माण की आवश्यकता है",
            "hi",
        ),
        (
            "Urban Administration",
            "sanitation",
            "Kachra gadi 3 din se nahi aayi",
            "hinglish",
        ),
        (
            "Urban Administration",
            "health",
            "Dengue fogging required in residential lane",
            "en",
        ),
        ("Urban Administration", "welfare", "विधवा पेंशन की किस्त खाते में नहीं आई", "hi"),
    ]
    eligible_wards = [w for i, w in enumerate(wards) if i not in (0, 1, 18)]
    while cid < 605:
        dept, cat, txt, lang = rng.choice(noise_pool)
        w_info = rng.choice(eligible_wards)
        day_offset = rng.randint(0, 180)
        ctype = rng.choices(
            ["RESOLVED", "FORCE_CLOSED", "REJECTED_INELIGIBLE", "PENDING"],
            weights=[0.65, 0.12, 0.08, 0.15],
        )[0]
        rows.append(
            _make_row(
                cid,
                START_DATE + timedelta(days=day_offset, hours=rng.randint(0, 10)),
                w_info,
                dept,
                cat,
                txt,
                lang,
                f"noise_user_{rng.randint(1, 350)}",
                ctype,
                "" if ctype == "PENDING" else "Issue inspected and updated.",
                "ROOT_REPAIR" if ctype == "RESOLVED" else "NONE",
                rng.choices(["L1", "L2", "L3"], weights=[0.7, 0.2, 0.1])[0],
                reopened=(rng.random() < 0.08),
                close_days=rng.randint(1, 6),
            )
        )
        cid += 1
    return rows


def generate_all(output_dir: Path = DATA_DIR) -> tuple[Path, Path, Path]:
    """Generate wards.csv, synthetic_complaints.csv, and planted_interventions.json."""
    rng = random.Random(RANDOM_SEED)
    output_dir.mkdir(parents=True, exist_ok=True)
    wards = build_wards(rng)

    rows: list[dict[str, str]] = []
    rows.extend(_pattern_1_tanker_loop(wards, 1))
    rows.extend(_pattern_2_cross_dept(wards, len(rows) + 1))
    rows.extend(_pattern_3_info_gap(wards, len(rows) + 1))
    rows.extend(_pattern_4_force_closure(wards, len(rows) + 1))
    rows.extend(_pattern_5_policy_gap(wards, len(rows) + 1))
    rows.extend(_pattern_6_emerging_burst(wards, len(rows) + 1))
    rows.extend(_pattern_7_and_8_and_noise(wards, len(rows) + 1, rng))

    wards_path = output_dir / WARDS_PATH.name
    with wards_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["ward", "ward_name", "district", "population", "is_synthetic"],
        )
        writer.writeheader()
        writer.writerows(wards)

    complaints_path = output_dir / SYNTHETIC_COMPLAINTS_PATH.name
    with complaints_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    interventions = [
        {
            "intervention_id": "INT-001",
            "ward": "SYN-W01",
            "control_ward": "SYN-W13",
            "service_category": "water",
            "intervention_date": "2026-08-15",
            "description": "Permanent main pipeline joint replacement in SYN-W01",
        },
        {
            "intervention_id": "INT-002",
            "ward": "SYN-W03",
            "control_ward": "SYN-W14",
            "service_category": "welfare",
            "intervention_date": "2026-08-20",
            "description": "Ward facilitation desk & bilingual eligibility checklist",
        },
    ]
    interventions_path = output_dir / "planted_interventions.json"
    interventions_path.write_text(json.dumps(interventions, indent=2), encoding="utf-8")
    return wards_path, complaints_path, interventions_path


if __name__ == "__main__":
    import logging

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    w_p, c_p, i_p = generate_all()
    logging.getLogger("nidaan.generate").info("Generated %s, %s, %s", w_p, c_p, i_p)

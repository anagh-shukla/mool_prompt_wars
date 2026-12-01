"""Reproducible synthetic CM Helpline 181 dataset generator (SYNTHETIC ONLY)."""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

DISTRICTS: dict[str, list[str]] = {
    "Sehore": ["Ashta", "Ichhawar", "Budhni"],
    "Vidisha": ["Basoda", "Sironj", "Gyaraspur"],
    "Raisen": ["Obaidullaganj", "Bareli", "Begamganj"],
    "Rajgarh": ["Biaora", "Narsinghgarh", "Sarangpur"],
    "Hoshangabad": ["Itarsi", "Pipariya", "Seoni Malwa"],
}

DEPARTMENTS = [
    "Public Health Engineering",
    "Food & Civil Supplies",
    "Panchayat & Rural Development",
]

_PII_SNIPPETS = [
    " Call me on 9876543210.",
    " मोबाइल नं ९८२६०१२३४५ पर संपर्क करें।",
    " Aadhaar 2345 6789 0126.",
    " PAN ABCDE1234F.",
    " UPI ramesh.kumar@okicici.",
    " Shri Rajesh Sharma S/o Mohan Sharma, H.No. 42, 466001.",
]

_GENERIC_CLOSURES = [
    "Resolved",
    "Action taken",
    "निराकरण किया गया",
    "कार्रवाई पूर्ण",
    "समाधान हो गया",
]


def _make_background_row(
    rng: random.Random,
    idx: int,
    start_dt: datetime,
    span_days: int,
) -> dict[str, Any]:
    dept = rng.choice(DEPARTMENTS)
    district = rng.choice(list(DISTRICTS.keys()))
    block = rng.choice(DISTRICTS[district])
    village = f"{block}-Gram-{rng.randint(1, 5)}"
    created = start_dt + timedelta(days=rng.randint(0, span_days), hours=rng.randint(0, 23))
    sla_due = created + timedelta(days=15)
    is_closed = rng.random() < 0.78
    closed = created + timedelta(days=rng.randint(2, 18)) if is_closed else None
    status = "closed" if is_closed else "open"

    if dept == "Public Health Engineering":
        cat_templates = {
            "Hand Pump Repair": [
                f"Hand pump repair needed near {village} chauraha.",
                f"{village} में हैंडपंप खराब है, पानी नहीं निकल रहा।",
                f"handpamp kharab hai {block} me, marammat karwaye.",
            ],
            "Nal Jal Pipeline": [
                f"Drinking water pipeline leakage near {village} school.",
                f"{village} में नल जल सप्लाई पाइपलाइन लीक है।",
                f"nal jal pipeline supply band hai {block} me.",
            ],
            "Water Quality": [
                f"Contaminated dirty water supply in {village}.",
                f"{village} में गंदा और बदबूदार पानी आ रहा है।",
                f"ganda pani aa raha hai {block} borewell se.",
            ],
        }
        category = rng.choice(list(cat_templates.keys()))
        templates = cat_templates[category]
    elif dept == "Food & Civil Supplies":
        cat_templates = {
            "Ration Distribution": [
                f"Ration distribution quantity short at {block} shop.",
                f"{village} में राशन वितरण में कम अनाज दिया जा रहा है।",
                f"rashan vitaran me kam anaj mil raha hai {district}.",
            ],
            "e-KYC Update": [
                f"e-KYC biometric update failing at {block} center.",
                f"{village} में राशन कार्ड ई-केवाईसी अपडेट नहीं हो रहा।",
                f"ekyc biometric fail ho raha hai {block} me.",
            ],
            "Ration Card": [
                f"Ration card name addition pending at {block} center.",
                f"{village} में राशन कार्ड में नाम जोड़ने का आवेदन लंबित है।",
                f"ration card me member add nahi ho raha hai {district}.",
            ],
        }
        category = rng.choice(list(cat_templates.keys()))
        templates = cat_templates[category]
    else:
        cat_templates = {
            "Social Pension": [
                f"Widow and old age social pension pending in {village}.",
                f"{village} में सामाजिक सुरक्षा पेंशन राशि खाते में नहीं आई।",
                f"samajik penshan rashi ruki hui hai {block} me.",
            ],
            "MGNREGA Wages": [
                f"MGNREGA wage payment pending after muster roll in {block}.",
                f"{village} में मनरेगा मजदूरी भुगतान अभी तक नहीं हुआ।",
                f"MGNREGA majdoori bhugtan ruka hua hai {block} me.",
            ],
            "Rural Road": [
                f"Gram Panchayat rural road and drainage repair pending in {village}.",
                f"{village} में ग्रामीण सड़क मरम्मत कार्य अधूरा है।",
                f"gramin sadak aur nali marammat pending hai {block} me.",
            ],
        }
        category = rng.choice(list(cat_templates.keys()))
        templates = cat_templates[category]

    desc = rng.choice(templates)
    if rng.random() < 0.15:
        desc += rng.choice(_PII_SNIPPETS)

    closure_remark = (
        rng.choice(
            [
                "Field inspection completed and repaired.",
                "समस्या का मौके पर निराकरण किया गया।",
            ]
        )
        if is_closed
        else None
    )

    return {
        "complaint_id": f"SYN-181-{idx:06d}",
        "created_at": created.isoformat(),
        "closed_at": closed.isoformat() if closed else None,
        "sla_due_at": sla_due.isoformat(),
        "department": dept,
        "category": category,
        "subcategory": "General",
        "district": district,
        "block": block,
        "village": village,
        "complainant_id": f"9{rng.randint(100000000, 999999999)}",
        "description": desc,
        "closure_remark": closure_remark,
        "status": status,
        "reopen_count": 0,
        "channel": rng.choice(["181-Call", "Web-Portal", "CM-Janvani"]),
        "is_synthetic": True,
        "planted_pattern": "background",
    }


def generate_synthetic_dataset(
    out_dir: Path,
    rows: int = 30000,
    seed: int = 42,
) -> tuple[Path, Path]:
    """Generate a reproducible ~30k-row synthetic grievance dataset with 5 planted patterns."""
    rng = random.Random(seed)  # noqa: S311
    out_dir.mkdir(parents=True, exist_ok=True)
    end_dt = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    span_days = 540  # 18 months
    start_dt = end_dt - timedelta(days=span_days)

    records: list[dict[str, Any]] = []
    idx = 1

    # Planted Pattern A: Repeated hand pump failure in Sehore / Ashta (asset_infrastructure_failure)
    for k in range(180):
        created = end_dt - timedelta(days=rng.randint(1, 180))
        closed = created + timedelta(days=rng.randint(2, 6))
        desc = rng.choice(
            [
                "Hand pump HP-1042 near Ashta market is broken again, no water.",
                "अष्टा बाजार के पास हैंडपंप HP-1042 फिर से खराब हो गया है।",
                "handpamp HP-1042 bar bar kharab ho raha h Ashta me.",
            ]
        )
        if k % 5 == 0:
            desc += " Call 9893011223."
        records.append(
            {
                "complaint_id": f"SYN-181-{idx:06d}",
                "created_at": created.isoformat(),
                "closed_at": closed.isoformat(),
                "sla_due_at": (created + timedelta(days=10)).isoformat(),
                "department": "Public Health Engineering",
                "category": "Hand Pump Repair",
                "subcategory": "Asset Failure",
                "district": "Sehore",
                "block": "Ashta",
                "village": "Ashta-Gram-1",
                "complainant_id": f"9893000{k % 25:03d}",
                "description": desc,
                "closure_remark": "Hand pump cylinder tightened.",
                "status": "reopened" if k % 2 == 0 else "closed",
                "reopen_count": 2 if k % 2 == 0 else 1,
                "channel": "181-Call",
                "is_synthetic": True,
                "planted_pattern": "asset_infrastructure_failure",
            }
        )
        idx += 1

    # Planted Pattern B: Ration-shop stock gap in Vidisha (supply_stock_gap)
    for k in range(190):
        created = end_dt - timedelta(days=rng.randint(1, 120))
        closed = created + timedelta(days=rng.randint(4, 14))
        shop = "FPS-4410" if k % 2 == 0 else "FPS-4412"
        desc = rng.choice(
            [
                f"Fair price shop {shop} in Vidisha has no wheat and rice stock this month.",
                f"विदिशा में राशन दुकान {shop} पर गेहूं और चावल का स्टॉक खत्म है।",
                f"rashan dukan {shop} pe anaj stock nahi h Vidisha me.",
            ]
        )
        records.append(
            {
                "complaint_id": f"SYN-181-{idx:06d}",
                "created_at": created.isoformat(),
                "closed_at": closed.isoformat(),
                "sla_due_at": (created + timedelta(days=12)).isoformat(),
                "department": "Food & Civil Supplies",
                "category": "Ration Distribution",
                "subcategory": "Stock Shortage",
                "district": "Vidisha",
                "block": "Basoda",
                "village": "Basoda-Gram-2",
                "complainant_id": f"9826100{k % 40:03d}",
                "description": desc,
                "closure_remark": "Stock indent sent to godown.",
                "status": "closed" if k % 3 != 0 else "open",
                "reopen_count": 1 if k % 4 == 0 else 0,
                "channel": "181-Call",
                "is_synthetic": True,
                "planted_pattern": "supply_stock_gap",
            }
        )
        idx += 1

    # Planted Pattern C: Pension delay from process bottleneck in Raisen (process_sla_delay)
    for k in range(170):
        created = end_dt - timedelta(days=rng.randint(20, 150))
        sla_due = created + timedelta(days=15)
        closed_c: datetime | None = (
            created + timedelta(days=rng.randint(25, 45)) if k % 3 == 0 else None
        )
        desc = rng.choice(
            [
                (
                    f"Old age pension SAMAGRA-8812{k % 9} stuck in verification "
                    "for 2 months in Raisen."
                ),
                "रायसेन में वृद्धावस्था पेंशन सत्यापन प्रक्रिया में 2 माह से लंबित है।",
                "penshan verification delay ho rahi h Raisen block me.",
            ]
        )
        records.append(
            {
                "complaint_id": f"SYN-181-{idx:06d}",
                "created_at": created.isoformat(),
                "closed_at": closed_c.isoformat() if closed_c else None,
                "sla_due_at": sla_due.isoformat(),
                "department": "Panchayat & Rural Development",
                "category": "Social Pension",
                "subcategory": "Verification Delay",
                "district": "Raisen",
                "block": "Bareli",
                "village": "Bareli-Gram-1",
                "complainant_id": f"9425100{k % 35:03d}",
                "description": desc,
                "closure_remark": "Under verification." if closed_c else None,
                "status": "closed" if closed_c else "open",
                "reopen_count": 1 if k % 5 == 0 else 0,
                "channel": "181-Call",
                "is_synthetic": True,
                "planted_pattern": "process_sla_delay",
            }
        )
        idx += 1

    # Planted Pattern D: Closure without resolution in PRD / Rajgarh (closure_without_resolution)
    for k in range(160):
        pair_id = k // 2
        base_dt = end_dt - timedelta(days=rng.randint(15, 110))
        is_second = k % 2 == 1
        created = base_dt + timedelta(days=10 if is_second else 0)
        closed = created + timedelta(days=2)
        desc = rng.choice(
            [
                "MGNREGA work MGN-4412 wage payment not received, marked closed without work.",
                "मनरेगा मजदूरी भुगतान नहीं मिला लेकिन बिना समाधान के शिकायत बंद कर दी गई।",
                "bina kaam kiye shikayat band kar di gayi Rajgarh me.",
            ]
        )
        records.append(
            {
                "complaint_id": f"SYN-181-{idx:06d}",
                "created_at": created.isoformat(),
                "closed_at": closed.isoformat(),
                "sla_due_at": (created + timedelta(days=15)).isoformat(),
                "department": "Panchayat & Rural Development",
                "category": "MGNREGA Wages",
                "subcategory": "Premature Closure",
                "district": "Rajgarh",
                "block": "Biaora",
                "village": "Biaora-Gram-3",
                "complainant_id": f"9755000{pair_id:03d}",
                "description": desc,
                "closure_remark": rng.choice(_GENERIC_CLOSURES),
                "status": "reopened" if is_second else "closed",
                "reopen_count": 2 if is_second else 1,
                "channel": "181-Call",
                "is_synthetic": True,
                "planted_pattern": "closure_without_resolution",
            }
        )
        idx += 1

    # Planted Pattern E: Sudden multi-district portal outage in last 14 days (systemic_portal_issue)
    for k in range(200):
        district = list(DISTRICTS.keys())[k % len(DISTRICTS)]
        block = DISTRICTS[district][0]
        created = end_dt - timedelta(days=rng.randint(0, 13))
        desc = rng.choice(
            [
                "Samagra e-KYC portal showing server error 502 across all centers.",
                "पोर्टल लॉगिन और ई-केवाईसी सर्वर एरर आ रहा है, ओटीपी नहीं आ रहा।",
                "portal server down error aa raha h ekyc nahi ho raha.",
            ]
        )
        records.append(
            {
                "complaint_id": f"SYN-181-{idx:06d}",
                "created_at": created.isoformat(),
                "closed_at": None,
                "sla_due_at": (created + timedelta(days=7)).isoformat(),
                "department": "Food & Civil Supplies",
                "category": "e-KYC Update",
                "subcategory": "Portal Outage",
                "district": district,
                "block": block,
                "village": f"{block}-Gram-1",
                "complainant_id": f"9993000{k:03d}",
                "description": desc,
                "closure_remark": None,
                "status": "open",
                "reopen_count": 0,
                "channel": "Web-Portal",
                "is_synthetic": True,
                "planted_pattern": "systemic_portal_issue",
            }
        )
        idx += 1

    # Fill remaining rows with realistic background & decoy complaints
    while len(records) < rows:
        records.append(_make_background_row(rng, idx, start_dt, span_days))
        idx += 1

    rng.shuffle(records)
    df = pd.DataFrame(records)

    data_path = out_dir / "synthetic_grievances.parquet"
    gt_path = out_dir / "synthetic_ground_truth.json"

    # Keep ground truth separate from raw ingest parquet
    gt = df[["complaint_id", "planted_pattern", "department", "district"]].to_dict(orient="records")
    df_ingest = df.drop(columns=["planted_pattern"])
    df_ingest.to_parquet(data_path, index=False)

    summary = {
        "synthetic_disclaimer": "SYNTHETIC DATA ONLY - Not real CM Helpline 181 statistics",
        "seed": seed,
        "total_rows": len(df),
        "planted_patterns": df["planted_pattern"].value_counts().to_dict(),
        "labels": gt,
    }
    gt_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return data_path, gt_path

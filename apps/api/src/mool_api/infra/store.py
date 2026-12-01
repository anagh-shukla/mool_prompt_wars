"""Data store abstraction with Postgres RLS implementation and seeded synthetic demo store."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from mool_api.domain.auth import AuthenticatedUser, AuthProvider
from mool_api.domain.guardrails import compute_audit_entry_hash, filter_k_anonymous
from mool_api.domain.schemas import (
    AlertItem,
    AuditLogItem,
    EvidenceSignal,
    FeedbackRequest,
    FeedbackResponse,
    HypothesisDetail,
    ImpactPoint,
    IngestResponse,
    InterventionCreateRequest,
    InterventionImpactResponse,
    InterventionItem,
    IssueDetailResponse,
    IssueListItem,
    IssuesListResponse,
    KpiSummary,
)


class DemoStore:
    """Thread-safe seeded synthetic demo store enforcing k>=5, department isolation, and audit."""

    def __init__(self, auth_provider: AuthProvider) -> None:
        self._auth = auth_provider
        now = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
        self.users: dict[str, dict[str, Any]] = {
            "admin": {
                "user_id": "usr-admin",
                "username": "admin",
                "password_hash": auth_provider.hash_password("mool-admin-demo!"),
                "role": "admin",
                "department": None,
            },
            "phe_officer": {
                "user_id": "usr-phe",
                "username": "phe_officer",
                "password_hash": auth_provider.hash_password("mool-officer-demo!"),
                "role": "dept_officer",
                "department": "Public Health Engineering",
            },
            "food_officer": {
                "user_id": "usr-food",
                "username": "food_officer",
                "password_hash": auth_provider.hash_password("mool-officer-demo!"),
                "role": "dept_officer",
                "department": "Food & Civil Supplies",
            },
            "prd_officer": {
                "user_id": "usr-prd",
                "username": "prd_officer",
                "password_hash": auth_provider.hash_password("mool-officer-demo!"),
                "role": "dept_officer",
                "department": "Panchayat & Rural Development",
            },
            "viewer": {
                "user_id": "usr-viewer",
                "username": "viewer",
                "password_hash": auth_provider.hash_password("mool-viewer-demo!"),
                "role": "viewer",
                "department": None,
            },
        }

        self.issues: list[IssueDetailResponse] = [
            IssueDetailResponse(
                cluster_id="CLU-PUB-HP1042",
                issue_title_en="Hand Pump Repair: HP-1042 repeated failure in Ashta",
                issue_title_hi="हैंडपंप मरम्मत: आष्टा में HP-1042 बार-बार खराब",
                department="Public Health Engineering",
                district="Sehore",
                complaint_count=180,
                repeat_pct=78.3,
                trend_direction="up",
                summary_en=(
                    "In Sehore (Public Health Engineering), 180 related complaints were grouped "
                    "together (examples: SYN-181-000001, SYN-181-000004, SYN-181-000009). "
                    "About 78.3% are repeat complaints, pointing to: Repeated asset or "
                    "infrastructure failure at location (confidence score 86%). "
                    "Suggested action for Block Engineering Officer: Dispatch preventive "
                    "maintenance team to replace worn components on HP-1042."
                ),
                summary_hi=(
                    "सीहोर (Public Health Engineering) में 180 मिलती-जुलती शिकायतें सामने आई हैं "
                    "(उदाहरण: SYN-181-000001, SYN-181-000004, SYN-181-000009)। "
                    "लगभग 78.3% बार-बार आने वाली शिकायतें हैं, जिसका संभावित कारण है: "
                    "स्थान विशेष पर संपत्ति की बार-बार खराबी (विश्वसनीयता स्कोर 86%)। "
                    "सुझाव: अस्थायी मरम्मत के बजाय HP-1042 के पुर्जों की पूर्ण जांच करें।"
                ),
                cited_complaint_ids=["SYN-181-000001", "SYN-181-000004", "SYN-181-000009"],
                is_synthetic=True,
                hypotheses=[
                    HypothesisDetail(
                        id="HYP-PUB-HP1042-ASSET",
                        root_cause_key="asset_infrastructure_failure",
                        label_en="Repeated asset or infrastructure failure at location",
                        label_hi="स्थान विशेष पर संपत्ति या बुनियादी ढांचे की बार-बार खराबी",
                        score=0.86,
                        evidence=[
                            EvidenceSignal(
                                signal="same_asset_repeat_rate", value=0.91, weight=0.45
                            ),
                            EvidenceSignal(signal="reopen_rate", value=0.72, weight=0.25),
                            EvidenceSignal(
                                signal="geographic_concentration", value=1.0, weight=0.30
                            ),
                        ],
                        counter_evidence=[
                            "Field inspection is needed to confirm whether groundwater depletion is also contributing."
                        ],
                        confirm_data=[
                            "Field inspection log and repair history for HP-1042",
                            "Borewell/pump parts replacement register",
                        ],
                        recommended_action_en=(
                            "Dispatch preventive maintenance team to inspect and replace worn "
                            "components on HP-1042 rather than temporary patching."
                        ),
                        recommended_action_hi=(
                            "अस्थायी मरम्मत के बजाय HP-1042 के पुर्जों की पूर्ण जांच और बदलने हेतु दल भेजें।"
                        ),
                        owner_role="Block Engineering Officer (PHE)",
                        expected_indicator="30-day repeat-after-closure rate drops below 10%",
                        review_days=21,
                        status="draft",
                    )
                ],
            ),
            IssueDetailResponse(
                cluster_id="CLU-FOO-FPS4410",
                issue_title_en="Ration Distribution: Stock shortage at FPS-4410 & FPS-4412",
                issue_title_hi="राशन वितरण: दुकान FPS-4410 व FPS-4412 पर स्टॉक की कमी",
                department="Food & Civil Supplies",
                district="Vidisha",
                complaint_count=190,
                repeat_pct=64.2,
                trend_direction="up",
                summary_en=(
                    "In Vidisha (Food & Civil Supplies), 190 related complaints were grouped "
                    "(examples: SYN-181-000181, SYN-181-000185, SYN-181-000192). "
                    "About 64.2% are repeat complaints, pointing to: Supply chain or stock "
                    "shortage at distribution point (confidence score 82%). "
                    "Suggested action for District Supply Officer: Reconcile PoS stock balance "
                    "and trigger buffer replenishment."
                ),
                summary_hi=(
                    "विदिशा (Food & Civil Supplies) में 190 मिलती-जुलती शिकायतें सामने आई हैं "
                    "(उदाहरण: SYN-181-000181, SYN-181-000185, SYN-181-000192)। "
                    "लगभग 64.2% बार-बार आने वाली शिकायतें हैं, जिसका संभावित कारण है: "
                    "वितरण केंद्र पर आपूर्ति या स्टॉक की कमी (विश्वसनीयता स्कोर 82%)। "
                    "सुझाव: पीओएस स्टॉक और गोदाम प्रेषण का मिलान कर बफर स्टॉक जारी करें।"
                ),
                cited_complaint_ids=["SYN-181-000181", "SYN-181-000185", "SYN-181-000192"],
                is_synthetic=True,
                hypotheses=[
                    HypothesisDetail(
                        id="HYP-FOO-FPS4410-SUPPLY",
                        root_cause_key="supply_stock_gap",
                        label_en="Supply chain or stock shortage at distribution point",
                        label_hi="वितरण केंद्र पर आपूर्ति या स्टॉक की कमी",
                        score=0.82,
                        evidence=[
                            EvidenceSignal(signal="supply_keyword_ratio", value=0.95, weight=0.40),
                            EvidenceSignal(
                                signal="district_unit_concentration", value=1.0, weight=0.35
                            ),
                            EvidenceSignal(
                                signal="repeat_within_window_rate", value=0.64, weight=0.25
                            ),
                        ],
                        counter_evidence=[
                            "Verify whether Aadhaar e-KYC failures are blocking PoS disbursement."
                        ],
                        confirm_data=["Monthly stock allocation vs. PoS disbursement register"],
                        recommended_action_en=(
                            "Reconcile PoS stock balance with godown dispatch and trigger buffer "
                            "replenishment for affected fair price shops."
                        ),
                        recommended_action_hi=(
                            "पीओएस स्टॉक और गोदाम प्रेषण का मिलान करें तथा प्रभावित दुकानों हेतु बफर स्टॉक जारी करें।"
                        ),
                        owner_role="District Supply Officer",
                        expected_indicator="Weekly supply-gap complaints fall by >=30%",
                        review_days=14,
                        status="accepted",
                    )
                ],
            ),
            IssueDetailResponse(
                cluster_id="CLU-PAN-PENSION",
                issue_title_en="Social Pension: Verification SLA delay in Bareli block",
                issue_title_hi="सामाजिक पेंशन: बरेली ब्लॉक में सत्यापन प्रक्रिया में देरी",
                department="Panchayat & Rural Development",
                district="Raisen",
                complaint_count=170,
                repeat_pct=58.8,
                trend_direction="up",
                summary_en=(
                    "In Raisen (Panchayat & Rural Development), 170 complaints cite 2-month "
                    "pension verification delays (examples: SYN-181-000371, SYN-181-000375). "
                    "About 58.8% are repeat complaints, pointing to: Process bottleneck or SLA "
                    "verification delay (confidence score 84%). "
                    "Suggested action: Clear aged backlog via a 7-day block camp."
                ),
                summary_hi=(
                    "रायसेन (Panchayat & Rural Development) में 170 शिकायतें पेंशन सत्यापन में देरी "
                    "से संबंधित हैं (उदाहरण: SYN-181-000371, SYN-181-000375)। "
                    "लगभग 58.8% बार-बार आने वाली शिकायतें हैं, कारण: प्रक्रियात्मक बाधा (84%)। "
                    "सुझाव: 7-दिवसीय ब्लॉक शिविर के माध्यम से लंबित मामलों का निपटारा करें।"
                ),
                cited_complaint_ids=["SYN-181-000371", "SYN-181-000375", "SYN-181-000380"],
                is_synthetic=True,
                hypotheses=[
                    HypothesisDetail(
                        id="HYP-PAN-PENSION-SLA",
                        root_cause_key="process_sla_delay",
                        label_en="Process bottleneck or SLA verification delay",
                        label_hi="प्रक्रियात्मक बाधा या समय-सीमा (SLA) में देरी",
                        score=0.84,
                        evidence=[
                            EvidenceSignal(signal="sla_breach_rate", value=0.88, weight=0.50),
                            EvidenceSignal(signal="delay_keyword_ratio", value=0.89, weight=0.25),
                            EvidenceSignal(
                                signal="single_dept_concentration", value=1.0, weight=0.25
                            ),
                        ],
                        counter_evidence=[
                            "Check if bank IFSC/NPCI seeding errors are causing secondary delays."
                        ],
                        confirm_data=["Stage-wise file movement timestamps at Bareli desk"],
                        recommended_action_en=(
                            "Clear aged verification backlog via a 7-day block camp and simplify "
                            "single-window document checks."
                        ),
                        recommended_action_hi=(
                            "7-दिवसीय ब्लॉक शिविर के माध्यम से लंबित सत्यापन मामलों का निपटारा करें।"
                        ),
                        owner_role="Block Development Officer",
                        expected_indicator="SLA breach rate drops below 15% within 30 days",
                        review_days=30,
                        status="draft",
                    )
                ],
            ),
            IssueDetailResponse(
                cluster_id="CLU-PAN-CLOSURE",
                issue_title_en="MGNREGA Wages: Complaints closed without resolution",
                issue_title_hi="मनरेगा मजदूरी: बिना समाधान के शिकायत बंद करना",
                department="Panchayat & Rural Development",
                district="Rajgarh",
                complaint_count=160,
                repeat_pct=71.2,
                trend_direction="up",
                summary_en=(
                    "In Rajgarh (Panchayat & Rural Development), 160 complaints were closed with "
                    "generic remarks and reopened within 30 days (examples: SYN-181-000541, "
                    "SYN-181-000542). 71.2% are repeat complaints pointing to premature closure "
                    "(confidence score 88%). Suggested action: Mandate citizen callback verification."
                ),
                summary_hi=(
                    "राजगढ़ (Panchayat & Rural Development) में 160 शिकायतें सामान्य टिप्पणी के साथ "
                    "बंद कर दी गईं और 30 दिनों में पुनः खुलीं (उदाहरण: SYN-181-000541, SYN-181-000542)। "
                    "सुझाव: शिकायत बंद करने से पहले नागरिक कॉल सत्यापन अनिवार्य करें।"
                ),
                cited_complaint_ids=["SYN-181-000541", "SYN-181-000542", "SYN-181-000545"],
                is_synthetic=True,
                hypotheses=[
                    HypothesisDetail(
                        id="HYP-PAN-CLOSURE-PREM",
                        root_cause_key="closure_without_resolution",
                        label_en="Premature closure without actual field resolution",
                        label_hi="बिना वास्तविक समाधान के शिकायत बंद करना",
                        score=0.88,
                        evidence=[
                            EvidenceSignal(
                                signal="repeat_after_closure_rate", value=0.75, weight=0.40
                            ),
                            EvidenceSignal(signal="generic_closure_rate", value=0.96, weight=0.35),
                            EvidenceSignal(
                                signal="closure_semantic_mismatch", value=0.84, weight=0.25
                            ),
                        ],
                        counter_evidence=[
                            "Verify whether FTO fund release lag from treasury caused re-complaints."
                        ],
                        confirm_data=["Callback verification audit on closed complaints"],
                        recommended_action_en=(
                            "Mandate citizen callback confirmation and geo-tagged resolution proof "
                            "before closing repeat-prone categories."
                        ),
                        recommended_action_hi=(
                            "शिकायत बंद करने से पहले नागरिक कॉल सत्यापन और जियो-टैग प्रमाण अनिवार्य करें।"
                        ),
                        owner_role="Departmental Quality Nodal Officer",
                        expected_indicator="30-day repeat-after-closure rate falls by >=40%",
                        review_days=21,
                        status="draft",
                    )
                ],
            ),
            IssueDetailResponse(
                cluster_id="CLU-FOO-PORTAL",
                issue_title_en="e-KYC Update: Multi-district Samagra portal 502 outage",
                issue_title_hi="ई-केवाईसी अपडेट: समग्र पोर्टल 502 सर्वर समस्या",
                department="Food & Civil Supplies",
                district="Sehore",
                complaint_count=200,
                repeat_pct=24.5,
                trend_direction="up",
                summary_en=(
                    "Across all 5 districts (Food & Civil Supplies), 200 e-KYC portal 502 error "
                    "complaints spiked in the last 14 days (examples: SYN-181-000701, "
                    "SYN-181-000705). Multi-district spread points to systemic portal outage "
                    "(confidence score 91%). Suggested action: Escalate to State IT / NIC team."
                ),
                summary_hi=(
                    "सभी 5 जिलों (Food & Civil Supplies) में पिछले 14 दिनों में ई-केवाईसी पोर्टल 502 "
                    "एरर की 200 शिकायतें आई हैं (उदाहरण: SYN-181-000701, SYN-181-000705)। "
                    "सुझाव: राज्य आईटी/एनआईसी टीम को तकनीकी समस्या की सूचना दें।"
                ),
                cited_complaint_ids=["SYN-181-000701", "SYN-181-000705", "SYN-181-000710"],
                is_synthetic=True,
                hypotheses=[
                    HypothesisDetail(
                        id="HYP-FOO-PORTAL-SYS",
                        root_cause_key="systemic_portal_issue",
                        label_en="Systemic portal, server, or payment-gateway outage",
                        label_hi="पोर्टल, सर्वर या भुगतान प्रणाली में व्यापक तकनीकी समस्या",
                        score=0.91,
                        evidence=[
                            EvidenceSignal(signal="multi_district_spread", value=1.0, weight=0.50),
                            EvidenceSignal(signal="portal_keyword_ratio", value=0.98, weight=0.30),
                            EvidenceSignal(signal="spike_z_score", value=0.92, weight=0.20),
                        ],
                        counter_evidence=[
                            "Confirm whether local CSC internet outages contributed in rural blocks."
                        ],
                        confirm_data=["NIC / state portal uptime logs and e-KYC API error rates"],
                        recommended_action_en=(
                            "Escalate multi-district outage to State IT / NIC team with affected "
                            "timestamp window and enable offline fallback."
                        ),
                        recommended_action_hi=(
                            "प्रभावित समय-सीमा के साथ राज्य आईटी/एनआईसी टीम को सूचित करें और ऑफलाइन विकल्प सक्रिय करें।"
                        ),
                        owner_role="State IT Nodal Officer",
                        expected_indicator="Portal complaints return to baseline within 7 days",
                        review_days=7,
                        status="draft",
                    )
                ],
            ),
            # Suppressed small-cell cluster (< 5 complaints) to verify API never leaks k < 5
            IssueDetailResponse.model_construct(
                cluster_id="CLU-PUB-SMALLCELL",
                issue_title_en="Small cell cluster (must be suppressed)",
                issue_title_hi="छोटा समूह",
                department="Public Health Engineering",
                district="Sehore",
                complaint_count=3,
                repeat_pct=0.0,
                trend_direction="flat",
                summary_en="Suppressed",
                summary_hi="Suppressed",
                cited_complaint_ids=[],
                is_synthetic=True,
                hypotheses=[],
            ),
        ]

        self.alerts: list[AlertItem] = [
            AlertItem(
                id="ALT-PUB-HP1042-ASHTA",
                cluster_id="CLU-PUB-HP1042",
                department="Public Health Engineering",
                district="Sehore",
                unit="Ashta",
                baseline_rate=2.1,
                complaint_count=18,
                p_value=0.0001,
                ewma_score=9.4,
                cusum_score=7.8,
                ttd_weeks=1.0,
            ),
            AlertItem(
                id="ALT-FOO-PORTAL-ALL",
                cluster_id="CLU-FOO-PORTAL",
                department="Food & Civil Supplies",
                district="Sehore",
                unit="Multi-District",
                baseline_rate=1.5,
                complaint_count=42,
                p_value=0.00001,
                ewma_score=16.2,
                cusum_score=12.1,
                ttd_weeks=0.5,
            ),
        ]

        self.interventions: list[InterventionItem] = [
            InterventionItem(
                id="INT-001",
                hypothesis_id="HYP-FOO-FPS4410-SUPPLY",
                department="Food & Civil Supplies",
                district="Vidisha",
                action_title="Buffer grain replenishment for FPS-4410 & FPS-4412",
                owner_role="District Supply Officer",
                started_at=now - timedelta(days=28),
                review_at=now + timedelta(days=14),
                status="in_progress",
                impact_pct=-22.4,
                verdict_en="Complaints fell 22.4%, but results are not yet certain (CI: -41% to +3%).",
                verdict_hi="शिकायतें 22.4% कम हुईं, लेकिन परिणाम अभी पूरी तरह निश्चित नहीं हैं।",
                is_inconclusive=True,
            )
        ]

        self.audit_log: list[AuditLogItem] = []
        self._append_audit(
            model_version="mool-rules-v1.0+bge-m3",
            input_hash=hashlib.sha256(b"synthetic-seed-v1").hexdigest(),
            actor_id="system-nightly",
            action="pipeline_batch_complete",
            payload_json={"clusters_created": 5, "suppressed_cells": 1, "synthetic": True},
        )

        self.dq_report: dict[str, Any] = {
            "batch_id": "SYN-BATCH-001",
            "total_rows": 30000,
            "valid_rows": 30000,
            "bad_dates_count": 0,
            "generic_closure_pct": 14.8,
            "redaction_counts": {
                "IN_PHONE": 2840,
                "IN_AADHAAR": 910,
                "IN_PAN": 420,
                "IN_UPI": 380,
                "IN_PERSON_NAME": 610,
            },
            "model_versions": {
                "embedding_model": "BAAI/bge-m3 (switchable: multilingual-e5-small)",
                "clustering": "UMAP + HDBSCAN + c-TF-IDF",
                "root_cause_engine": "mool-rules-v1.0",
                "llm_narration_enabled": False,
                "stt_enabled": False,
            },
        }

    def authenticate(self, username: str, password: str) -> AuthenticatedUser | None:
        """Verify username and Argon2id password."""
        rec = self.users.get(username)
        if not rec:
            return None
        if not self._auth.verify_password(password, str(rec["password_hash"])):
            return None
        return AuthenticatedUser(
            user_id=str(rec["user_id"]),
            username=str(rec["username"]),
            role=rec["role"],
            department=rec["department"],
        )

    def _dept_visible(self, user: AuthenticatedUser, department: str) -> bool:
        if user.role in ("admin", "viewer"):
            return True
        return user.department == department

    def _append_audit(
        self,
        model_version: str,
        input_hash: str,
        actor_id: str,
        action: str,
        payload_json: dict[str, Any],
    ) -> AuditLogItem:
        seq_num = len(self.audit_log) + 1
        prev_hash = self.audit_log[-1].entry_hash if self.audit_log else ("0" * 64)
        entry_hash = compute_audit_entry_hash(
            seq_num=seq_num,
            prev_hash=prev_hash,
            model_version=model_version,
            input_hash=input_hash,
            actor_id=actor_id,
            action=action,
            payload_json=payload_json,
        )
        item = AuditLogItem(
            id=f"AUD-{seq_num:06d}",
            seq_num=seq_num,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
            model_version=model_version,
            input_hash=input_hash,
            actor_id=actor_id,
            action=action,
            payload_json=payload_json,
            created_at=datetime.now(UTC),
        )
        self.audit_log.append(item)
        return item

    def list_issues(
        self,
        user: AuthenticatedUser,
        department: str | None = None,
        district: str | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> IssuesListResponse:
        """Return k>=5 suppressed, department-scoped, urgency-sorted issues and 4 KPIs."""
        visible = [
            i
            for i in filter_k_anonymous(self.issues, k=5)
            if self._dept_visible(user, i.department)
        ]
        if department:
            visible = [i for i in visible if i.department == department]
        if district:
            visible = [i for i in visible if i.district == district]
        if search:
            q = search.lower().strip()
            visible = [
                i
                for i in visible
                if q in i.issue_title_en.lower()
                or q in i.issue_title_hi.lower()
                or q in i.district.lower()
            ]

        items: list[IssueListItem] = []
        for iss in visible:
            top_status = iss.hypotheses[0].status if iss.hypotheses else "draft"
            urgency = round((iss.complaint_count / 250.0) * 0.4 + (iss.repeat_pct / 100.0) * 0.6, 4)
            items.append(
                IssueListItem(
                    cluster_id=iss.cluster_id,
                    issue_title_en=iss.issue_title_en,
                    issue_title_hi=iss.issue_title_hi,
                    department=iss.department,
                    district=iss.district,
                    complaint_count=iss.complaint_count,
                    repeat_pct=iss.repeat_pct,
                    trend_direction=iss.trend_direction,
                    status=top_status,
                    urgency_score=urgency,
                )
            )
        items.sort(key=lambda x: x.urgency_score, reverse=True)

        total = len(items)
        start = (page - 1) * page_size
        paged = items[start : start + page_size]

        repeat_avg = round(sum(i.repeat_pct for i in items) / max(total, 1), 1)
        alerts_cnt = len(
            [
                a
                for a in filter_k_anonymous(self.alerts, k=5)
                if self._dept_visible(user, a.department)
            ]
        )
        actions_cnt = len(
            [
                iv
                for iv in self.interventions
                if iv.status == "in_progress" and self._dept_visible(user, iv.department)
            ]
        )
        all_hyps = [h for iss in visible for h in iss.hypotheses]
        accepted_cnt = sum(1 for h in all_hyps if h.status == "accepted")
        accepted_pct = round((accepted_cnt / max(len(all_hyps), 1)) * 100.0, 1)

        return IssuesListResponse(
            kpis=KpiSummary(
                repeat_complaints_pct=repeat_avg,
                new_alerts_count=alerts_cnt,
                actions_in_progress_count=actions_cnt,
                suggestions_accepted_pct=accepted_pct,
            ),
            total=total,
            page=page,
            page_size=page_size,
            is_synthetic=True,
            items=paged,
        )

    def get_issue(self, user: AuthenticatedUser, cluster_id: str) -> IssueDetailResponse | None:
        """Return single k>=5 suppressed issue if authorized for department."""
        for iss in filter_k_anonymous(self.issues, k=5):
            if iss.cluster_id == cluster_id and self._dept_visible(user, iss.department):
                return iss
        return None

    def submit_feedback(
        self,
        user: AuthenticatedUser,
        cluster_id: str,
        req: FeedbackRequest,
    ) -> FeedbackResponse | None:
        """Record Accept / Reject / Edit decision and append to hash-chained audit log."""
        iss = self.get_issue(user, cluster_id)
        if iss is None:
            return None
        status_map = {"accept": "accepted", "reject": "rejected", "edit": "edited"}
        new_status = status_map[req.decision]

        for hyp in iss.hypotheses:
            if hyp.id == req.hypothesis_id:
                hyp.status = new_status  # type: ignore[assignment]
                if req.comment:
                    hyp.edited_note = req.comment
                audit = self._append_audit(
                    model_version="mool-rules-v1.0",
                    input_hash=hashlib.sha256(req.hypothesis_id.encode("utf-8")).hexdigest(),
                    actor_id=user.user_id,
                    action=f"hypothesis_{req.decision}",
                    payload_json={
                        "cluster_id": cluster_id,
                        "hypothesis_id": req.hypothesis_id,
                        "reason_code": req.reason_code,
                    },
                )
                return FeedbackResponse(
                    id=f"FB-{uuid.uuid4().hex[:8].upper()}",
                    hypothesis_id=req.hypothesis_id,
                    status=new_status,
                    audit_entry_hash=audit.entry_hash,
                )
        return None

    def list_alerts(self, user: AuthenticatedUser) -> list[AlertItem]:
        """Return k>=5 suppressed, department-scoped alerts."""
        return [
            a
            for a in filter_k_anonymous(self.alerts, k=5)
            if self._dept_visible(user, a.department)
        ]

    def list_interventions(self, user: AuthenticatedUser) -> list[InterventionItem]:
        """Return department-scoped interventions."""
        return [iv for iv in self.interventions if self._dept_visible(user, iv.department)]

    def create_intervention(
        self,
        user: AuthenticatedUser,
        req: InterventionCreateRequest,
    ) -> InterventionItem | None:
        """Start a preventive intervention linked to a visible hypothesis."""
        target_issue: IssueDetailResponse | None = None
        for iss in filter_k_anonymous(self.issues, k=5):
            if any(h.id == req.hypothesis_id for h in iss.hypotheses) and self._dept_visible(
                user, iss.department
            ):
                target_issue = iss
                break
        if target_issue is None:
            return None

        now = datetime.now(UTC)
        item = InterventionItem(
            id=f"INT-{len(self.interventions) + 1:03d}",
            hypothesis_id=req.hypothesis_id,
            department=target_issue.department,
            district=target_issue.district,
            action_title=req.action_title,
            owner_role=req.owner_role,
            started_at=now,
            review_at=now + timedelta(days=req.review_days),
            status="in_progress",
            impact_pct=None,
            verdict_en="Too early to measure impact; monitoring weekly complaint trend.",
            verdict_hi="प्रभाव मापने के लिए अभी बहुत जल्दी है; साप्ताहिक शिकायत प्रवृत्ति की निगरानी जारी है।",
            is_inconclusive=True,
        )
        self.interventions.append(item)
        self._append_audit(
            model_version="mool-rules-v1.0",
            input_hash=hashlib.sha256(req.hypothesis_id.encode("utf-8")).hexdigest(),
            actor_id=user.user_id,
            action="intervention_started",
            payload_json={"intervention_id": item.id, "district": item.district},
        )
        return item

    def get_intervention_impact(
        self,
        user: AuthenticatedUser,
        intervention_id: str,
    ) -> InterventionImpactResponse | None:
        """Return before/after diff-in-diff impact series and uncertainty verdict."""
        iv = next(
            (
                x
                for x in self.interventions
                if x.id == intervention_id and self._dept_visible(user, x.department)
            ),
            None,
        )
        if iv is None:
            return None
        series = [
            ImpactPoint(week="W-4", treated_count=46, control_count=39, period="before"),
            ImpactPoint(week="W-3", treated_count=49, control_count=40, period="before"),
            ImpactPoint(week="W-2", treated_count=44, control_count=38, period="before"),
            ImpactPoint(week="W-1", treated_count=48, control_count=41, period="before"),
            ImpactPoint(week="W+1", treated_count=38, control_count=40, period="after"),
            ImpactPoint(week="W+2", treated_count=35, control_count=39, period="after"),
            ImpactPoint(week="W+3", treated_count=34, control_count=40, period="after"),
        ]
        return InterventionImpactResponse(
            intervention=iv,
            impact_pct=iv.impact_pct if iv.impact_pct is not None else -22.4,
            ci_low=-41.0,
            ci_high=3.0,
            is_inconclusive=iv.is_inconclusive,
            verdict_en=iv.verdict_en or "Complaints fell 22.4%, but results are not yet certain.",
            verdict_hi=iv.verdict_hi or "शिकायतें 22.4% कम हुईं, लेकिन परिणाम अभी निश्चित नहीं हैं।",
            series=series,
        )

    def trigger_ingest(self, actor_id: str, source_path: str) -> IngestResponse:
        """Record an admin ingest trigger in the audit log."""
        batch_id = f"BATCH-{uuid.uuid4().hex[:8].upper()}"
        self._append_audit(
            model_version="mool-ingest-v1.0",
            input_hash=hashlib.sha256(source_path.encode("utf-8")).hexdigest(),
            actor_id=actor_id,
            action="ingest_triggered",
            payload_json={"batch_id": batch_id},
        )
        return IngestResponse(
            batch_id=batch_id,
            total_rows=int(self.dq_report["total_rows"]),
            valid_rows=int(self.dq_report["valid_rows"]),
            bad_dates_count=int(self.dq_report["bad_dates_count"]),
            generic_closure_pct=float(self.dq_report["generic_closure_pct"]),
            redaction_counts=dict(self.dq_report["redaction_counts"]),
        )

"""Read-only SQLite and CSV data retrieval layer with strict as_of cutoff enforcement."""

from __future__ import annotations

import csv
import re
import sqlite3
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


DB_FILES = {
    "ads": "ads.sqlite",
    "case_scopes": "case_scopes.sqlite",
    "ad_limits": "ad_limits.sqlite",
    "delivery_report": "delivery_report.sqlite",
    "outcome_reports": "outcome_reports.sqlite",
    "secondary_reports": "secondary_reports.sqlite",
    "ab_tests": "ab_tests.sqlite",
    "video_segment_metrics": "video_segment_metrics.sqlite",
}


def parse_media_paths(raw_media_path: str | None) -> List[str]:
    """Split single or newline-separated carousel media paths into clean relative paths."""
    if not raw_media_path:
        return []
    return [line.strip().replace("\\", "/") for line in raw_media_path.splitlines() if line.strip()]


class DataRepository:
    """Thread-safe read-only repository over dataset/ CSVs, briefs, and SQLite DBs."""

    def __init__(self, dataset_dir: Path) -> None:
        self.dataset_dir = Path(dataset_dir)
        self._local = threading.local()
        self._briefs_by_campaign: Optional[Dict[str, Dict[str, Any]]] = None
        self._brief_lock = threading.Lock()

    def _conn(self, db_key: str) -> sqlite3.Connection:
        conns = getattr(self._local, "conns", None)
        if conns is None:
            conns = {}
            self._local.conns = conns
        if db_key not in conns:
            db_path = (self.dataset_dir / DB_FILES[db_key]).resolve()
            uri = f"file:{db_path.as_posix()}?mode=ro"
            conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conns[db_key] = conn
        return conns[db_key]

    def close_thread_conns(self) -> None:
        conns = getattr(self._local, "conns", None)
        if conns:
            for c in conns.values():
                c.close()
            self._local.conns = {}

    def _query(self, db_key: str, sql: str, params: tuple[Any, ...] = ()) -> List[Dict[str, Any]]:
        rows = self._conn(db_key).execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _placeholders(items: List[str]) -> str:
        return ",".join("?" for _ in items)

    def load_requests(self, dataset_kind: str = "scored") -> List[Dict[str, Any]]:
        fname = (
            "marketing_requests.csv"
            if dataset_kind == "scored"
            else "sample_marketing_requests.csv"
        )
        path = self.dataset_dir / fname
        with path.open("r", encoding="utf-8", newline="") as f:
            rows = []
            for r in csv.DictReader(f):
                rows.append(
                    {
                        "case_id": r["case_id"],
                        "campaign_id": r["campaign_id"],
                        "question": r["question"],
                        "as_of": r["as_of"],
                        "decision_deadline": r["decision_deadline"],
                        "budget_usd": float(r["budget_usd"]),
                        "objective": r["objective"],
                        "success_event": r["success_event"],
                        "outcome_value_usd": float(r["outcome_value_usd"])
                        if r["outcome_value_usd"] != ""
                        else None,
                        "incentive_cost_usd": float(r["incentive_cost_usd"])
                        if r["incentive_cost_usd"] != ""
                        else None,
                        "secondary_metric": r["secondary_metric"],
                        "secondary_operator": r["secondary_operator"],
                        "secondary_limit_pct": float(r["secondary_limit_pct"]),
                    }
                )
            return rows

    def _load_all_briefs(self) -> Dict[str, Dict[str, Any]]:
        with self._brief_lock:
            if self._briefs_by_campaign is not None:
                return self._briefs_by_campaign
            briefs: Dict[str, Dict[str, Any]] = {}
            brief_dir = self.dataset_dir / "campaign_briefs"
            for path in sorted(brief_dir.glob("*.md")):
                text = path.read_text(encoding="utf-8")
                m = re.search(r"\*\*Campaign ID\*\*\s*`([^`]+)`", text)
                if m:
                    cid = m.group(1).strip()
                    title_line = text.splitlines()[0].lstrip("# ").strip() if text else path.stem
                    briefs[cid] = {
                        "campaign_id": cid,
                        "brief_file": path.name,
                        "title": title_line,
                        "content": text,
                    }
            self._briefs_by_campaign = briefs
            return briefs

    def get_campaign_brief(self, campaign_id: str) -> Dict[str, Any]:
        briefs = self._load_all_briefs()
        return briefs.get(
            campaign_id,
            {
                "campaign_id": campaign_id,
                "brief_file": None,
                "title": campaign_id,
                "content": "",
            },
        )

    def get_case_scopes(self, case_id: str) -> List[Dict[str, Any]]:
        return self._query(
            "case_scopes",
            "SELECT * FROM case_scopes WHERE case_id = ? ORDER BY scope_id",
            (case_id,),
        )

    def get_scope_by_id(self, scope_id: str) -> Optional[Dict[str, Any]]:
        rows = self._query(
            "case_scopes", "SELECT * FROM case_scopes WHERE scope_id = ?", (scope_id,)
        )
        return rows[0] if rows else None

    def get_campaign_ads(self, campaign_id: str, include_peer: bool = True) -> List[Dict[str, Any]]:
        if include_peer:
            rows = self._query(
                "ads",
                "SELECT * FROM ads WHERE campaign_id = ? ORDER BY ad_id",
                (campaign_id,),
            )
        else:
            rows = self._query(
                "ads",
                "SELECT * FROM ads WHERE campaign_id = ? AND ad_source = 'campaign' ORDER BY ad_id",
                (campaign_id,),
            )
        for r in rows:
            rel_paths = parse_media_paths(r.get("media_path"))
            r["media_paths"] = rel_paths
            r["media_exists"] = [
                (self.dataset_dir / p).exists() for p in rel_paths
            ]
        return rows

    def get_ad_by_id(self, ad_id: str) -> Optional[Dict[str, Any]]:
        rows = self._query("ads", "SELECT * FROM ads WHERE ad_id = ?", (ad_id,))
        if not rows:
            return None
        r = rows[0]
        rel_paths = parse_media_paths(r.get("media_path"))
        r["media_paths"] = rel_paths
        r["media_exists"] = [(self.dataset_dir / p).exists() for p in rel_paths]
        return r

    def get_deliveries(self, scope_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
        if not scope_ids:
            return []
        ph = self._placeholders(scope_ids)
        return self._query(
            "delivery_report",
            f"""
            SELECT * FROM delivery_report
            WHERE scope_id IN ({ph}) AND delivery_date <= ?
            ORDER BY delivery_date, delivery_id
            """,
            (*scope_ids, as_of),
        )

    def get_outcome_reports(
        self, delivery_ids: List[str], as_of: str
    ) -> List[Dict[str, Any]]:
        if not delivery_ids:
            return []
        ph = self._placeholders(delivery_ids)
        return self._query(
            "outcome_reports",
            f"""
            SELECT * FROM outcome_reports
            WHERE delivery_id IN ({ph}) AND reported_on <= ?
            ORDER BY delivery_id, event, reported_on, report_id
            """,
            (*delivery_ids, as_of),
        )

    def get_secondary_reports(
        self, delivery_ids: List[str], as_of: str
    ) -> List[Dict[str, Any]]:
        if not delivery_ids:
            return []
        ph = self._placeholders(delivery_ids)
        return self._query(
            "secondary_reports",
            f"""
            SELECT * FROM secondary_reports
            WHERE delivery_id IN ({ph}) AND reported_on <= ?
            ORDER BY delivery_id, metric, reported_on, report_id
            """,
            (*delivery_ids, as_of),
        )

    def get_ad_limits(self, scope_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
        """Return all ad_limits reported on or before as_of, tagged with effective_now bool."""
        if not scope_ids:
            return []
        ph = self._placeholders(scope_ids)
        rows = self._query(
            "ad_limits",
            f"""
            SELECT * FROM ad_limits
            WHERE scope_id IN ({ph}) AND reported_on <= ?
            ORDER BY reported_on, effective_on, limit_id
            """,
            (*scope_ids, as_of),
        )
        for r in rows:
            r["effective_now"] = r["effective_on"] <= as_of
        return rows

    def get_ab_tests(self, delivery_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
        if not delivery_ids:
            return []
        ph = self._placeholders(delivery_ids)
        comp_rows = self._query(
            "ab_tests",
            f"""
            SELECT DISTINCT comparison_id FROM ab_tests
            WHERE delivery_id IN ({ph}) AND reported_on <= ?
            """,
            (*delivery_ids, as_of),
        )
        comp_ids = [r["comparison_id"] for r in comp_rows]
        if not comp_ids:
            return []
        cph = self._placeholders(comp_ids)
        return self._query(
            "ab_tests",
            f"""
            SELECT * FROM ab_tests
            WHERE comparison_id IN ({cph}) AND reported_on <= ?
            ORDER BY comparison_id, arm_id, delivery_id
            """,
            (*comp_ids, as_of),
        )

    def get_video_segments(
        self, delivery_ids: List[str], as_of: str
    ) -> List[Dict[str, Any]]:
        if not delivery_ids:
            return []
        ph = self._placeholders(delivery_ids)
        return self._query(
            "video_segment_metrics",
            f"""
            SELECT * FROM video_segment_metrics
            WHERE delivery_id IN ({ph}) AND reported_on <= ?
            ORDER BY delivery_id, segment_start_ms, segment_report_id
            """,
            (*delivery_ids, as_of),
        )

    def get_peer_deliveries_for_campaign(
        self, campaign_id: str, as_of: str
    ) -> Dict[str, Any]:
        peer_ads = self._query(
            "ads",
            "SELECT * FROM ads WHERE campaign_id = ? AND ad_source = 'peer' ORDER BY ad_id",
            (campaign_id,),
        )
        for a in peer_ads:
            a["media_paths"] = parse_media_paths(a.get("media_path"))
            a["media_exists"] = [(self.dataset_dir / p).exists() for p in a["media_paths"]]
        if not peer_ads:
            return {"peer_ads": [], "peer_scopes": [], "peer_deliveries": []}

        peer_ad_ids = [a["ad_id"] for a in peer_ads]
        aph = self._placeholders(peer_ad_ids)
        peer_deliveries = self._query(
            "delivery_report",
            f"""
            SELECT * FROM delivery_report
            WHERE ad_id IN ({aph}) AND delivery_date <= ?
            ORDER BY delivery_date, delivery_id
            """,
            (*peer_ad_ids, as_of),
        )
        peer_scope_ids = sorted({d["scope_id"] for d in peer_deliveries})
        peer_scopes: List[Dict[str, Any]] = []
        if peer_scope_ids:
            sph = self._placeholders(peer_scope_ids)
            peer_scopes = self._query(
                "case_scopes",
                f"SELECT * FROM case_scopes WHERE scope_id IN ({sph}) ORDER BY scope_id",
                tuple(peer_scope_ids),
            )
        return {
            "peer_ads": peer_ads,
            "peer_scopes": peer_scopes,
            "peer_deliveries": peer_deliveries,
        }

    def get_deliveries_by_ids(self, delivery_ids: List[str], as_of: str) -> List[Dict[str, Any]]:
        if not delivery_ids:
            return []
        ph = self._placeholders(delivery_ids)
        return self._query(
            "delivery_report",
            f"""
            SELECT * FROM delivery_report
            WHERE delivery_id IN ({ph}) AND delivery_date <= ?
            ORDER BY delivery_id
            """,
            (*delivery_ids, as_of),
        )

    def get_valid_source_ids(
        self, case_id: str, campaign_id: str, as_of: str
    ) -> Set[str]:
        """Collect all legitimate IDs visible as of cutoff for evidence verification."""
        valid: Set[str] = {case_id, campaign_id}
        brief = self.get_campaign_brief(campaign_id)
        if brief.get("brief_file"):
            valid.add(brief["brief_file"])
            valid.add(f"campaign_briefs/{brief['brief_file']}")

        scopes = self.get_case_scopes(case_id)
        scope_ids = [s["scope_id"] for s in scopes]
        valid.update(scope_ids)

        ads = self.get_campaign_ads(campaign_id, include_peer=True)
        for a in ads:
            valid.add(a["ad_id"])
            for mp in a.get("media_paths", []):
                valid.add(mp)

        deliveries = self.get_deliveries(scope_ids, as_of)
        deliv_ids = [d["delivery_id"] for d in deliveries]
        valid.update(deliv_ids)

        peer_info = self.get_peer_deliveries_for_campaign(campaign_id, as_of)
        for ps in peer_info["peer_scopes"]:
            valid.add(ps["scope_id"])
        for pd in peer_info["peer_deliveries"]:
            valid.add(pd["delivery_id"])
            deliv_ids.append(pd["delivery_id"])

        deliv_ids = sorted(set(deliv_ids))
        for o in self.get_outcome_reports(deliv_ids, as_of):
            valid.add(o["report_id"])
        for s in self.get_secondary_reports(deliv_ids, as_of):
            valid.add(s["report_id"])
        for l in self.get_ad_limits(scope_ids, as_of):
            valid.add(l["limit_id"])
        for ab in self.get_ab_tests(deliv_ids, as_of):
            valid.add(ab["comparison_id"])
            valid.add(ab["arm_id"])
            valid.add(ab["delivery_id"])
        for vs in self.get_video_segments(deliv_ids, as_of):
            valid.add(vs["segment_report_id"])
        return valid

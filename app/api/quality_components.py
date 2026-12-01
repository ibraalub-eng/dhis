"""Quality component screens — one page per Quality Score component.

The Quality Reports screen shows the composite score one hospital-month at a
time. These endpoints feed the per-component screens (Completeness, Rule
Compliance, Consistency and Confidence) that list EVERY hospital-month in the
user's scope, so a component can be reviewed across the network instead of one
report at a time.

Values are read from the same stored rows the Quality Reports screen and the
dashboard read (``QualityScore`` components and ``ConfidenceScore``). Nothing
is recomputed here except completeness, which the dashboard also recalculates
at read time — so a stored value that predates an indicator setting change
cannot make this screen disagree with the KPI cards.
"""
from __future__ import annotations

import re
from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config_utils import get_config_dict
from app.core.deps import get_current_user, get_user_hospital_ids, require_permission
from app.database import get_db
from app.eligibility import exclude_disabled
from app.engine.pipeline import is_fallback_quality_row
from app.engine.quality.scoring import quality_weights, scoring_config_fingerprint
from app.models import ConfidenceScore, Hospital, Indicator, QualityScore, ValidationResult

router = APIRouter(
    prefix="/quality-components",
    tags=["quality-components"],
    dependencies=[Depends(require_permission("quality.read"))],
)

#: One entry per screen. ``field`` is the QualityScore column the page reads
#: (None when the page's own table is the source); ``target`` matches the
#: dashboard's component targets so both screens grade a value identically.
COMPONENTS: Dict[str, dict] = {
    "completeness": {
        "label": "Completeness",
        "field": "completeness",
        "weight_key": "completeness",
        "target": 90.0,
        "description": "Share of the required indicator values a hospital reported for the month.",
    },
    "compliance": {
        "label": "Rule Compliance",
        "field": "rule_compliance",
        "weight_key": "rule_compliance",
        "target": 85.0,
        "description": "Share of the validation rules that passed for the month.",
    },
    "consistency": {
        "label": "Consistency",
        "field": "consistency",
        "weight_key": "consistency",
        "target": 85.0,
        "description": "Agreement between related indicators reported in the same month.",
    },
    "confidence": {
        "label": "Confidence",
        "field": None,
        "weight_key": None,
        "target": None,
        "description": (
            "How far the month's reported values can be trusted. Confidence is a "
            "separate reliability score — it is not a weighted part of the Quality Score."
        ),
    },
}

_CONFIDENCE_LEVELS = ("high", "medium", "low", "critical")


def _meta(component: str) -> dict:
    meta = COMPONENTS.get(component)
    if meta is None:
        raise HTTPException(status_code=404, detail=f"Unknown quality component: {component}")
    return meta


def _round(value) -> Optional[float]:
    return round(float(value), 1) if value is not None else None


def _band(value, target) -> Optional[str]:
    """The dashboard's component targets, expressed as three states."""
    if value is None or target is None:
        return None
    if value >= target:
        return "on_target"
    if value >= target - 10:
        return "watch"
    return "below"


def _confidence_level(conf: Optional[ConfidenceScore]) -> Optional[str]:
    if conf is None or not conf.level:
        return None
    level = conf.level.strip().lower()
    return level if level in _CONFIDENCE_LEVELS else None


def _row(hospital_id, hospital, month, value, meta, score, conf, extra=None) -> dict:
    row = {
        "hospital_id": hospital_id,
        "hospital": hospital,
        "month": month,
        "value": _round(value),
        "level": (_confidence_level(conf) if meta["target"] is None
                  else _band(value, meta["target"])),
        "target": meta["target"],
        "gap": (round(float(value) - meta["target"], 1)
                if value is not None and meta["target"] is not None else None),
        "overall_score": _round(score.score) if score is not None else None,
        "rule_compliance": _round(score.rule_compliance) if score is not None else None,
        "completeness": _round(score.completeness) if score is not None else None,
        "consistency": _round(score.consistency) if score is not None else None,
        "outlier_penalty": _round(score.outlier_penalty) if score is not None else None,
        "confidence": _round(conf.overall_confidence) if conf is not None else None,
        "confidence_level": _confidence_level(conf),
        "indicator_count": conf.indicator_count if conf is not None else None,
        "high_count": conf.high_count if conf is not None else None,
        "medium_count": conf.medium_count if conf is not None else None,
        "low_count": conf.low_count if conf is not None else None,
        "critical_count": conf.critical_count if conf is not None else None,
    }
    if extra:
        row.update(extra)
    return row


def _weight(db: Session, weight_key: Optional[str]) -> Optional[float]:
    if weight_key is None:
        return None
    try:
        weights = quality_weights(get_config_dict(db, "quality"))
        return round(float(weights[weight_key]), 4)
    except Exception:
        return None


def _quality_scores(db: Session, hospitals) -> list:
    q = db.query(QualityScore).filter(QualityScore.hospital_id.in_(list(hospitals)))
    q = exclude_disabled(db, q, QualityScore)
    return q.order_by(QualityScore.hospital_id, QualityScore.month).all()


def _confidence_scores(db: Session, hospitals) -> list:
    q = (db.query(ConfidenceScore)
         .filter(ConfidenceScore.hospital_id.in_(list(hospitals)))
         .filter(ConfidenceScore.overall_confidence.isnot(None)))
    q = exclude_disabled(db, q, ConfidenceScore)
    return q.order_by(ConfidenceScore.hospital_id, ConfidenceScore.month).all()


def _scoring_fingerprint(db: Session) -> Optional[str]:
    """The configuration digest a stored row must match to count as current."""
    try:
        return scoring_config_fingerprint(get_config_dict(db, "quality"))
    except Exception:
        return None


def _consistency_from_rule_rows(db: Session, hospitals) -> dict:
    """(hospital, month) → consistency recomputed from its stored rule rows.

    One grouped query: the stored ``ValidationResult`` rows already carry every
    rule outcome of the run that produced the score, so applying today's
    severity weights to them shows whether the stored consistency still matches
    the rules and weights in force now.
    """
    from app.engine.quality.scoring import severity_weights

    weights = severity_weights(get_config_dict(db, "quality"))
    agg = (db.query(ValidationResult.hospital_id, ValidationResult.month,
                    ValidationResult.severity, ValidationResult.status,
                    func.count())
           .filter(ValidationResult.hospital_id.in_(list(hospitals)))
           .group_by(ValidationResult.hospital_id, ValidationResult.month,
                     ValidationResult.severity, ValidationResult.status)
           .all())
    totals: Dict[tuple, list] = {}
    for hid, month, severity, status, count in agg:
        weight = float(weights.get((severity or "").strip().upper(), 1.0)) * count
        bucket = totals.setdefault((hid, month), [0.0, 0.0])
        bucket[0] += weight
        if status == "FAIL":
            bucket[1] += weight
    return {key: (round((1.0 - failed / total) * 100.0, 1) if total else None)
            for key, (total, failed) in totals.items()}


def _quality_rows(db, hospitals, component) -> tuple:
    meta = COMPONENTS[component]
    stored = _quality_scores(db, hospitals)
    rows = [s for s in stored if not is_fallback_quality_row(s)]
    excluded_failed = len(stored) - len(rows)
    parts_by_row = None
    if component == "completeness":
        # Same read-time recalculation the dashboard uses, so the two screens
        # report one completeness number (stored rows go stale when the
        # completeness denominator changes). The parts also carry the counts
        # behind it, including "nothing was required" → N/A.
        parts_by_row = _completeness_parts(db, rows)
    # Stored components can predate the settings they were graded under. The
    # fingerprint says whether the scoring configuration moved; the rule rows
    # say whether the stored consistency still follows today's severity weights.
    current_fp = _scoring_fingerprint(db) if component != "completeness" else None
    recomputed_consistency = (_consistency_from_rule_rows(db, hospitals)
                              if component == "consistency" else {})
    conf_map = {(c.hospital_id, c.month): c for c in _confidence_scores(db, hospitals)}
    out = []
    for i, s in enumerate(rows):
        extra = None
        if parts_by_row is not None:
            parts = parts_by_row[i]
            value = parts["value"]
            extra = {k: parts[k] for k in (
                "applicable", "filled", "counted", "optional_filled",
                "required", "covered_by_total", "denominator",
                "manual_disabled", "auto_disabled")}
        else:
            value = getattr(s, meta["field"], None)
        if value is None and extra is None:
            continue
        if component in ("compliance", "consistency"):
            config_moved = bool(s.scoring_fingerprint and current_fp
                                and s.scoring_fingerprint != current_fp)
            recomputed = recomputed_consistency.get((s.hospital_id, s.month))
            rules_moved = (recomputed is not None and value is not None
                           and abs(float(recomputed) - float(value)) > 0.05)
            extra = dict(extra or {}, **{
                "stale": config_moved or rules_moved,
                "config_moved": config_moved,
                "recomputed_value": recomputed if rules_moved else None,
            })
        out.append(_row(s.hospital_id, hospitals.get(s.hospital_id, "Unknown"),
                        s.month, value, meta, s,
                        conf_map.get((s.hospital_id, s.month)), extra))
    return out, excluded_failed


def _completeness_parts(db, rows) -> list:
    """Completeness + its counts for every stored row, or stored values.

    Falls back to the stored number when the indicator/config tables cannot be
    read, exactly as the dashboard recalc does.
    """
    from app.engine.config_resolver import load_display_policy
    from app.engine.pipeline import compute_hospital_completeness_parts

    auto_disable_null = load_display_policy(db).auto_disable_null
    if auto_disable_null is None:
        return [{"value": float(s.completeness or 0), "applicable": True}
                for s in rows]
    out = []
    for s in rows:
        try:
            out.append(compute_hospital_completeness_parts(
                db, s.hospital_id, s.month,
                auto_disable_null=auto_disable_null))
        except Exception:
            out.append({"value": float(s.completeness or 0), "applicable": True})
    return out


MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

#: Severities the consistency formula knows, strongest wording first. A stored
#: severity outside this list still costs the baseline weight 1.0, exactly as
#: ``scoring._calc_consistency`` does.
_SEVERITY_ORDER = ("CRITICAL", "HIGH", "MEDIUM", "LOW")


def _scoped_hospital(db: Session, user, hospital_id: int) -> Hospital:
    """The hospital, only if it is active and inside the caller's scope."""
    q = db.query(Hospital).filter(Hospital.id == hospital_id,
                                  Hospital.is_active.is_(True))
    user_hosp_ids = get_user_hospital_ids(user, db)
    if user_hosp_ids is not None:
        q = q.filter(Hospital.id.in_(user_hosp_ids))
    hospital = q.first()
    if hospital is None:
        raise HTTPException(status_code=404,
                            detail="Hospital not found in your scope")
    return hospital


def _completeness_detail(db: Session, hospital_id: int, month: str) -> dict:
    """Why one hospital-month's completeness is what it is.

    Reads through the SAME helpers the score uses (disabled sets, covered-by-
    total, the required-code denominator), so the explanation cannot describe a
    different calculation from the number above it.
    """
    from app.engine.config_resolver import load_display_policy
    from app.engine.pipeline import compute_hospital_completeness_parts

    auto_disable_null = load_display_policy(db).auto_disable_null
    if auto_disable_null is None:
        # No resolved display policy means no completeness this screen can
        # stand behind; say so instead of inventing a denominator.
        return {"available": False,
                "reason": "The display policy could not be resolved."}

    parts = compute_hospital_completeness_parts(
        db, hospital_id, month, auto_disable_null=auto_disable_null)
    missing = parts.pop("missing")
    names = {}
    if missing:
        names = {
            code: name for (code, name) in db.query(Indicator.code, Indicator.name)
            .filter(Indicator.code.in_(missing)).all()
        }
    parts["missing"] = [{"code": c, "name": names.get(c, c)} for c in missing]
    if parts["value"] is not None:
        parts["value"] = round(parts["value"], 1)
    parts["available"] = True
    return parts


def _consistency_detail(db: Session, hospital_id: int, month: str) -> dict:
    """Why one hospital-month's consistency is what it is.

    The stored ``ValidationResult`` rows for the month are the exact rule
    outcomes the stored consistency was derived from, so the weights below add
    up to the number on the screen (severity weights from the live config, as
    ``scoring._calc_consistency`` applies them).
    """
    from app.engine.quality.scoring import severity_weights

    weights = severity_weights(get_config_dict(db, "quality"))
    rows = (db.query(ValidationResult)
            .filter(ValidationResult.hospital_id == hospital_id,
                    ValidationResult.month == month)
            .all())
    total_weight = 0.0
    failed_weight = 0.0
    failed = []
    by_severity: Dict[str, dict] = {}
    for r in rows:
        severity = (r.severity or "").strip().upper()
        weight = float(weights.get(severity, 1.0))
        total_weight += weight
        bucket = by_severity.setdefault(severity or "UNKNOWN", {
            "severity": severity or "UNKNOWN", "weight": weight,
            "rules": 0, "failed": 0,
        })
        bucket["rules"] += 1
        if r.status == "FAIL":
            failed_weight += weight
            bucket["failed"] += 1
            failed.append({
                "code": r.rule_code,
                "name": r.rule_description,
                "severity": severity or "UNKNOWN",
                "weight": weight,
                "details": r.details,
            })
    order = {name: i for i, name in enumerate(_SEVERITY_ORDER)}
    severities = sorted(by_severity.values(),
                        key=lambda b: (order.get(b["severity"], len(order)),
                                       b["severity"]))
    failed.sort(key=lambda f: (order.get(f["severity"], len(order)), f["code"]))
    computed = (round((1.0 - failed_weight / total_weight) * 100.0, 1)
                if total_weight else None)
    score = (db.query(QualityScore)
             .filter(QualityScore.hospital_id == hospital_id,
                     QualityScore.month == month)
             .first())
    stored = (round(float(score.consistency), 1)
              if score is not None and score.consistency is not None else None)
    return {
        "available": True,
        "applicable": bool(rows),
        "value": computed,
        "stored_value": stored,
        "recomputed_value": computed,
        "rules_total": len(rows),
        "rules_failed": len(failed),
        "total_weight": round(total_weight, 2),
        "failed_weight": round(failed_weight, 2),
        "severities": severities,
        "failed": failed,
    }


def _confidence_rows(db, hospitals) -> list:
    meta = COMPONENTS["confidence"]
    quality = {(s.hospital_id, s.month): s for s in _quality_scores(db, hospitals)
               if not is_fallback_quality_row(s)}
    out = []
    for c in _confidence_scores(db, hospitals):
        out.append(_row(c.hospital_id, hospitals.get(c.hospital_id, "Unknown"),
                        c.month, c.overall_confidence, meta,
                        quality.get((c.hospital_id, c.month)), c))
    return out


@router.get("/{component}")
def quality_component(
    component: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """Every hospital-month's result for one Quality Score component."""
    meta = _meta(component)
    user_hosp_ids = get_user_hospital_ids(user, db)
    hosp_q = db.query(Hospital).filter(Hospital.is_active.is_(True))
    if user_hosp_ids is not None:
        hosp_q = hosp_q.filter(Hospital.id.in_(user_hosp_ids))
    hospitals = {h.id: h.name for h in hosp_q.all()}

    rows: list = []
    excluded_failed = 0
    if hospitals:
        if component == "confidence":
            rows = _confidence_rows(db, hospitals)
        else:
            rows, excluded_failed = _quality_rows(db, hospitals, component)

    return {
        "component": component,
        "label": meta["label"],
        "description": meta["description"],
        "unit": "%",
        "target": meta["target"],
        "weight": _weight(db, meta["weight_key"]),
        "months": sorted({r["month"] for r in rows}),
        "rows": rows,
        "excluded_failed": excluded_failed,
        "stale_rows": sum(1 for r in rows if r.get("stale")),
        "scoring_fingerprint": _scoring_fingerprint(db),
    }


@router.get("/{component}/detail")
def quality_component_detail(
    component: str,
    hospital_id: int,
    month: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    """The causes behind one hospital-month's completeness or consistency.

    Computed on demand (one hospital-month per click) so the list payload stays
    small: explaining every row up front would re-evaluate the whole network.
    """
    _meta(component)
    if component not in ("completeness", "consistency"):
        raise HTTPException(status_code=400,
                            detail="An explanation is available for completeness "
                                   "and consistency only")
    if not MONTH_RE.match(str(month or "")):
        raise HTTPException(status_code=400, detail="Invalid month format")
    hospital = _scoped_hospital(db, user, hospital_id)
    detail = (_completeness_detail(db, hospital_id, month)
              if component == "completeness"
              else _consistency_detail(db, hospital_id, month))
    detail.update({"component": component, "hospital": hospital.name,
                   "hospital_id": hospital_id, "month": month})
    return detail

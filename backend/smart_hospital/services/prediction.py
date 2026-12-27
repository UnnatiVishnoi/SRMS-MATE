"""Modular, interpretable predictive maintenance intelligence.

The engine is intentionally separated from core work-order logic. It provides a
transparent statistical baseline model (``statistical-risk-v1.0``) and a registry
interface so future supervised ML models can be added without changing callers.
No training data, failure outcomes or accuracy figures are ever fabricated.
"""
import statistics
from abc import ABC, abstractmethod
from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from equipement.models import Equipement, StatutEquipement
from maintenance.models import BonTravail, BonTravailConsommable, DemandeIntervention, PlanMaintenance
from smart_hospital.models import PredictionSnapshot
from smart_hospital.services.qr import get_department, get_upcoming_maintenance
from stock.models import PorterSur

PREDICTION_MODEL_VERSION = 'statistical-risk-v1.0'
DEFAULT_WINDOW_DAYS = 180
MIN_HISTORY_EVENTS = 3
MIN_EQUIPMENT_AGE_DAYS = 90
RUN_COOLDOWN_MINUTES = 10

STATUS_WEIGHTS = {
    'HORS_SERVICE': 15,
    'A_LARRET': 12,
    'DEGRADE': 7,
    'EN_FONCTIONNEMENT': 0,
}

RISK_CATEGORY_LABELS = {
    'Critical': 'CRITICAL RISK',
    'High': 'HIGH RISK',
    'Medium': 'MEDIUM RISK',
    'Low': 'LOW RISK',
    'Insufficient data': 'INSUFFICIENT DATA',
}


def _round(value, digits=2):
    return round(float(value), digits)


def _risk_level(score):
    if score is None:
        return 'Insufficient data'
    if score >= 80:
        return 'Critical'
    if score >= 60:
        return 'High'
    if score >= 30:
        return 'Medium'
    return 'Low'


def _costs_by_equipment(bt_qs):
    """Confirmed consumable costs from work orders using latest recorded unit prices."""
    costs = {}
    lines = BonTravailConsommable.objects.filter(
        bon_travail__in=bt_qs, estConfirme=True
    ).select_related('consommable', 'bon_travail__demande_intervention')
    price_cache = {}
    for line in lines:
        eq_id = line.bon_travail.demande_intervention.equipement_id
        if line.consommable_id not in price_cache:
            price_cache[line.consommable_id] = (
                PorterSur.objects.filter(consommable_id=line.consommable_id)
                .order_by('-date_reference_prix')
                .values_list('prix_unitaire', flat=True)
                .first()
            )
        price = price_cache[line.consommable_id]
        if price is not None:
            costs[eq_id] = costs.get(eq_id, 0.0) + float(price) * line.quantite_utilisee
    return {k: _round(v) for k, v in costs.items()}


class BaseRiskModel(ABC):
    """Interface for pluggable predictive risk models."""

    version = 'base'

    @abstractmethod
    def calculate(self, equipment, now=None, window_days=DEFAULT_WINDOW_DAYS, high_cost_threshold=None):
        raise NotImplementedError


class StatisticalRiskModel(BaseRiskModel):
    """Transparent weighted risk estimate derived strictly from historical records."""

    version = PREDICTION_MODEL_VERSION

    def calculate(self, equipment, now=None, window_days=DEFAULT_WINDOW_DAYS, high_cost_threshold=None):
        now = now or timezone.now()
        cutoff = now - timedelta(days=window_days)
        month_ago = now - timedelta(days=30)

        all_di = DemandeIntervention.objects.filter(equipement=equipment, archive=False)
        all_bt = BonTravail.objects.filter(demande_intervention__equipement=equipment, archive=False)
        total_events = all_di.count() + all_bt.count()

        di_dates = list(all_di.filter(date_creation__gte=cutoff).order_by('date_creation')
                        .values_list('date_creation', flat=True))
        bt_window_qs = all_bt.filter(demande_intervention__date_creation__gte=cutoff)
        bt_dates = list(bt_window_qs.values_list('demande_intervention__date_creation', flat=True))

        recent_dis = sum(1 for dt in di_dates if dt >= month_ago)
        prior_dis = len(di_dates) - recent_dis
        prior_months = max(1.0, (window_days - 30) / 30.4)
        prior_rate = prior_dis / prior_months
        trend_ratio = (recent_dis / prior_rate) if prior_rate > 0 else (1.5 if recent_dis >= 2 else 1.0)
        increasing = trend_ratio >= 1.5 and recent_dis >= 2

        latest_status = StatutEquipement.objects.filter(equipement=equipment).order_by('-dateChangement').first()
        status = latest_status.statut if latest_status else 'UNKNOWN'
        status_points = STATUS_WEIGHTS.get(status, 0)

        overdue_pm = [pm for pm in get_upcoming_maintenance(equipment) if pm['is_overdue']]
        pm_points = min(20, len(overdue_pm) * 10)
        freq_points = min(30, len(di_dates) * 6)
        trend_points = 20 if increasing else min(10, max(0, _round((trend_ratio - 1) * 10)))

        cost = _round(sum(_costs_by_equipment(bt_window_qs).values()))
        high_cost = bool(high_cost_threshold is not None and cost > high_cost_threshold)
        cost_points = 15 if high_cost else 0

        # Real recorded downtime only (never estimated when dates are missing)
        downtime_seconds = 0.0
        downtime_records = 0
        for start, end in all_bt.filter(date_debut__isnull=False, date_fin__isnull=False).values_list(
            'date_debut', 'date_fin'
        ):
            if end > start:
                downtime_seconds += (end - start).total_seconds()
                downtime_records += 1
        downtime_hours = _round(downtime_seconds / 3600) if downtime_records else None

        mtbf_days = None
        if len(di_dates) >= 2:
            gaps = [(b - a).total_seconds() / 86400 for a, b in zip(di_dates, di_dates[1:])]
            mtbf_days = _round(statistics.mean(gaps))

        age_days = (now - equipment.dateCreation).days if equipment.dateCreation else 0
        insufficient = total_events < MIN_HISTORY_EVENTS or age_days < MIN_EQUIPMENT_AGE_DAYS

        factors = [
            {
                'factor': 'Failure frequency',
                'points': freq_points, 'max_points': 30,
                'detail': f"{len(di_dates)} intervention request(s) in {window_days} days",
            },
            {
                'factor': 'Increasing failure frequency',
                'points': trend_points, 'max_points': 20,
                'detail': f"{recent_dis} in last 30 days vs {prior_dis} in prior window (ratio {_round(trend_ratio)})",
            },
            {
                'factor': 'Overdue preventive maintenance',
                'points': pm_points, 'max_points': 20,
                'detail': f"{len(overdue_pm)} overdue threshold(s)",
            },
            {
                'factor': 'Current equipment status',
                'points': status_points, 'max_points': 15,
                'detail': f"Status '{status}'",
            },
            {
                'factor': 'Maintenance cost anomaly',
                'points': cost_points, 'max_points': 15,
                'detail': f"Confirmed consumable cost {cost:,.2f}"
                          + (' (above anomaly threshold)' if high_cost else ' (within normal range)'),
            },
        ]
        recommendations = []
        if insufficient:
            recommendations = ['Collect additional maintenance history before relying on a risk score.']
        else:
            if overdue_pm:
                recommendations.append('Perform preventive maintenance')
                recommendations.append('Review maintenance intervals')
            if increasing or len(di_dates) >= 3:
                recommendations.append('Investigate repeated failures')
            if status in ('DEGRADE', 'A_LARRET', 'HORS_SERVICE'):
                recommendations.append('Check equipment condition')
                recommendations.append('Schedule an inspection')
            if high_cost:
                recommendations.append('Review spare-parts usage and repair costs')
            if not recommendations:
                recommendations.append('Continue routine monitoring')

        confidence_score = _round(min(1.0, (min(total_events, 20) / 20) * 0.7
                                      + (min(max(age_days, 0), 365) / 365) * 0.3))
        confidence_level = 'high' if confidence_score >= 0.7 else ('medium' if confidence_score >= 0.4 else 'low')

        evidence = {
            'window_days': window_days,
            'window_start': cutoff.date().isoformat(),
            'total_historical_events': total_events,
            'intervention_requests_in_window': len(di_dates),
            'work_orders_in_window': len(bt_dates),
            'intervention_requests_last_30d': recent_dis,
            'intervention_requests_prior_window': prior_dis,
            'frequency_trend_ratio': _round(trend_ratio),
            'increasing_frequency': increasing,
            'overdue_preventive_maintenance': len(overdue_pm),
            'equipment_status': status,
            'confirmed_consumable_cost': cost,
            'high_cost_anomaly': high_cost,
            'equipment_age_days': age_days,
            'observation_months': _round(window_days / 30.4),
            'downtime_hours': downtime_hours,
            'downtime_records': downtime_records,
            'mean_time_between_failures_days': mtbf_days,
            'department': get_department(equipment) or (equipment.lieu.nomLieu if equipment.lieu_id else 'Unassigned'),
            'category': equipment.get_type_display() if equipment.type else (
                equipment.famille.nom if equipment.famille_id else None
            ),
            'confidence_basis': 'Data sufficiency only — not a validated prediction accuracy metric.',
        }

        if insufficient:
            score = None
            explanation = [
                f"Insufficient historical data: {total_events} recorded event(s) across all time "
                f"(minimum {MIN_HISTORY_EVENTS}) and {age_days} day(s) since registration "
                f"(minimum {MIN_EQUIPMENT_AGE_DAYS}). No numerical risk score is produced."
            ]
        else:
            score = min(100, sum(f['points'] for f in factors))
            explanation = [
                f"{f['factor']}: {f['detail']} → {f['points']}/{f['max_points']} points"
                for f in factors
            ] + [
                'This is a statistical risk estimate based on historical records, not a guaranteed failure prediction.'
            ]

        workload = _round(len(bt_dates) / (window_days / 30.4)) if not insufficient else 0.0
        return {
            'risk_score': score,
            'risk_level': _risk_level(score),
            'risk_category': RISK_CATEGORY_LABELS[_risk_level(score)],
            'insufficient_data': insufficient,
            'failure_count': len(di_dates),
            'work_order_count': len(bt_dates),
            'overdue_pm_count': len(overdue_pm),
            'estimated_monthly_workload': workload,
            'maintenance_cost': cost,
            'contributing_factors': factors,
            'recommendations': recommendations,
            'confidence': {
                'level': confidence_level,
                'score': confidence_score,
                'basis': evidence['confidence_basis'],
            },
            'explanation': explanation,
            'evidence': evidence,
        }


MODEL_REGISTRY = {StatisticalRiskModel.version: StatisticalRiskModel()}


def get_model(version=None):
    """Return a registered prediction model (extension point for future ML models)."""
    key = version or PREDICTION_MODEL_VERSION
    if key not in MODEL_REGISTRY:
        raise ValueError(f"Unknown prediction model version: {key}")
    return MODEL_REGISTRY[key]


def calculate_equipment_risk(equipment, now=None, window_days=DEFAULT_WINDOW_DAYS,
                             high_cost_threshold=None, model_version=None):
    return get_model(model_version).calculate(
        equipment, now=now, window_days=window_days, high_cost_threshold=high_cost_threshold
    )


def monthly_trends(window_days=DEFAULT_WINDOW_DAYS):
    """Monthly historical failure counts and confirmed consumable costs for charts."""
    now = timezone.now()
    cutoff = now - timedelta(days=window_days)
    dis = DemandeIntervention.objects.filter(archive=False, date_creation__gte=cutoff)
    bts = BonTravail.objects.filter(archive=False, demande_intervention__date_creation__gte=cutoff)

    buckets = {}
    for dt in dis.values_list('date_creation', flat=True):
        key = dt.strftime('%Y-%m')
        buckets.setdefault(key, {'month': key, 'failures': 0, 'work_orders': 0, 'cost': 0.0})
        buckets[key]['failures'] += 1
    for dt in bts.values_list('demande_intervention__date_creation', flat=True):
        key = dt.strftime('%Y-%m')
        buckets.setdefault(key, {'month': key, 'failures': 0, 'work_orders': 0, 'cost': 0.0})
        buckets[key]['work_orders'] += 1

    lines = BonTravailConsommable.objects.filter(
        bon_travail__in=bts, estConfirme=True
    ).select_related('bon_travail__demande_intervention', 'consommable')
    price_cache = {}
    for line in lines:
        if line.consommable_id not in price_cache:
            price_cache[line.consommable_id] = (
                PorterSur.objects.filter(consommable_id=line.consommable_id)
                .order_by('-date_reference_prix')
                .values_list('prix_unitaire', flat=True)
                .first()
            )
        price = price_cache[line.consommable_id]
        if price is not None:
            key = line.bon_travail.demande_intervention.date_creation.strftime('%Y-%m')
            buckets.setdefault(key, {'month': key, 'failures': 0, 'work_orders': 0, 'cost': 0.0})
            buckets[key]['cost'] = _round(buckets[key]['cost'] + float(price) * line.quantite_utilisee)

    return [{**b, 'cost': _round(b['cost'])} for _, b in sorted(buckets.items())]


def get_high_cost_threshold(window_days=DEFAULT_WINDOW_DAYS):
    """Mean + 1.5*std of positive equipment costs, or None when fewer than 3 samples."""
    cutoff = timezone.now() - timedelta(days=window_days)
    bts = BonTravail.objects.filter(archive=False, demande_intervention__date_creation__gte=cutoff)
    costs = [v for v in _costs_by_equipment(bts).values() if v > 0]
    if len(costs) < 3:
        return None
    return _round(statistics.mean(costs) + 1.5 * statistics.pstdev(costs))


def run_predictions(window_days=DEFAULT_WINDOW_DAYS, force=False, model_version=None):
    """Create a new snapshot for every active equipment (prediction history is preserved)."""
    model = get_model(model_version)
    now = timezone.now()
    last = PredictionSnapshot.objects.order_by('-generated_at').first()
    if last and not force and (now - last.generated_at) < timedelta(minutes=RUN_COOLDOWN_MINUTES):
        return {
            'created': 0,
            'skipped': 'cooldown',
            'last_run': last.generated_at.isoformat(),
            'model_version': model.version,
        }

    threshold = get_high_cost_threshold(window_days)
    equipments = list(Equipement.objects.filter(archive=False).order_by('id'))
    snapshots = []
    for eq in equipments:
        result = model.calculate(eq, now=now, window_days=window_days, high_cost_threshold=threshold)
        snapshots.append(PredictionSnapshot(
            equipment=eq,
            model_version=model.version,
            window_days=window_days,
            **result,
        ))
    created = PredictionSnapshot.objects.bulk_create(snapshots)
    return {
        'created': len(created),
        'skipped': None,
        'generated_at': now.isoformat(),
        'model_version': model.version,
        'window_days': window_days,
        'insufficient_data_count': sum(1 for s in created if s.insufficient_data),
        'high_risk_count': sum(1 for s in created if s.risk_level in ('High', 'Critical')),
    }


def evaluate_model_performance(min_labelled=10):
    """Honestly evaluate observable outcomes, or state that labelled data is insufficient.

    A labelled sample is a past snapshot followed within 30 days by a recorded
    intervention request for the same equipment (positive) or not (negative).
    """
    snapshots = list(
        PredictionSnapshot.objects.select_related('equipment')
        .order_by('-generated_at')[:500]
    )
    labelled = []
    for snap in snapshots:
        if snap.insufficient_data or snap.risk_score is None:
            continue
        window_end = snap.generated_at + timedelta(days=30)
        if window_end > timezone.now():
            continue
        positive = DemandeIntervention.objects.filter(
            equipement=snap.equipment, archive=False,
            date_creation__gte=snap.generated_at, date_creation__lte=window_end,
        ).exists()
        labelled.append((snap.risk_level in ('High', 'Critical'), positive))

    result = {
        'model_version': PREDICTION_MODEL_VERSION,
        'labelled_samples': len(labelled),
        'required_samples': min_labelled,
        'evaluable': len(labelled) >= min_labelled,
    }
    if not result['evaluable']:
        result['reason'] = (
            'Insufficient labelled failure outcomes to evaluate model performance; '
            'no accuracy, precision or recall is claimed.'
        )
        return result

    tp = sum(1 for pred, actual in labelled if pred and actual)
    fp = sum(1 for pred, actual in labelled if pred and not actual)
    fn = sum(1 for pred, actual in labelled if not pred and actual)
    result.update({
        'precision': _round(tp / (tp + fp)) if (tp + fp) else None,
        'recall': _round(tp / (tp + fn)) if (tp + fn) else None,
        'note': 'Observational baseline on historical snapshots; not a certified clinical accuracy metric.',
    })
    return result


def risk_by_department(snapshots):
    """Aggregate the latest risk levels per hospital department."""
    departments = {}
    for s in snapshots:
        dept = (s.evidence or {}).get('department') or 'Unassigned'
        row = departments.setdefault(dept, {'department': dept, 'total': 0, 'Critical': 0,
                                            'High': 0, 'Medium': 0, 'Low': 0, 'Insufficient data': 0})
        row['total'] += 1
        row[s.risk_level] = row.get(s.risk_level, 0) + 1
    return sorted(departments.values(), key=lambda x: (x['Critical'] + x['High'], x['total']), reverse=True)

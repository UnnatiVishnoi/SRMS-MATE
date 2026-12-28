"""QR code generation, label rendering and permission-scoped equipment lookup."""
import html
import io
import os
from datetime import date

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from smart_hospital.permissions import user_has_permission


def qr_target_url(request, token):
    """URL encoded in the QR code; override with SH_PUBLIC_BASE_URL for LAN/mobile access."""
    base = os.getenv('SH_PUBLIC_BASE_URL', '').strip().rstrip('/')
    if base:
        return f"{base}/qr-scan?token={token}"
    return request.build_absolute_uri(f'/qr-scan?token={token}')


def build_qr_svg(content):
    """Return an SVG QR image for the given URL/text."""
    import qrcode
    import qrcode.image.svg

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(content)
    qr.make(fit=True)
    image = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode('utf-8')


def build_qr_png(content, box_size=10, border=2):
    """Return a high-contrast PNG QR image suitable for printing."""
    import qrcode

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(content)
    qr.make(fit=True)
    image = qr.make_image(fill_color='#0f172a', back_color='white')
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    return buffer.getvalue()


def build_printable_label(equipment, token, qr_svg, target_url):
    """Return a self-contained, print-ready HTML label (no external assets)."""
    designation = html.escape(equipment.designation or '')
    reference = html.escape(equipment.reference or '—')
    location = html.escape(get_department(equipment) or (equipment.lieu.nomLieu if equipment.lieu_id else '—'))
    short_token = html.escape(token[:8])
    safe_url = html.escape(target_url, quote=True)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>SRMS-MATE Label — {designation}</title>
<style>
  @page {{ size: 80mm 50mm; margin: 0; }}
  body {{ font-family: Arial, Helvetica, sans-serif; margin: 0; padding: 6mm; width: 80mm; box-sizing: border-box; }}
  .label {{ border: 1px solid #222; border-radius: 4px; padding: 4mm; display: flex; gap: 4mm; align-items: center; }}
  .qr svg {{ width: 28mm; height: 28mm; display: block; }}
  .meta {{ flex: 1; min-width: 0; }}
  .brand {{ font-size: 9px; font-weight: bold; color: #5d5fef; letter-spacing: .06em; }}
  h1 {{ font-size: 13px; margin: 2px 0 4px; word-break: break-word; }}
  p {{ font-size: 10px; margin: 2px 0; color: #333; }}
  .foot {{ font-size: 8px; color: #666; margin-top: 4px; word-break: break-all; }}
</style></head><body>
<div class="label">
  <div class="qr">{qr_svg}</div>
  <div class="meta">
    <div class="brand">SRMS-MATE · BIOMEDICAL EQUIPMENT</div>
    <h1>{designation}</h1>
    <p><strong>Ref:</strong> {reference}</p>
    <p><strong>Dept/Location:</strong> {location}</p>
    <div class="foot">ID: {short_token} · {safe_url}</div>
  </div>
</div>
</body></html>"""


def get_department(equipment):
    """Walk up the location hierarchy to find the department (root ancestor)."""
    if not equipment.lieu_id:
        return ''
    current = equipment.lieu
    root = current
    seen = set()
    while current.lieuParent_id and current.lieuParent_id not in seen:
        seen.add(current.lieuParent_id)
        current = current.lieuParent
        root = current
    return root.nomLieu


def _calendar_ordinal_to_iso(value):
    try:
        return date.fromordinal(int(value)).isoformat()
    except (ValueError, OverflowError, TypeError):
        return None


def get_upcoming_maintenance(equipment):
    """Derive upcoming/overdue preventive maintenance from existing counters and thresholds."""
    from equipement.models import Declencher

    today = timezone.localdate()
    items = []
    declenchements = Declencher.objects.select_related(
        'compteur', 'planMaintenance', 'planMaintenance__type_plan_maintenance'
    ).filter(compteur__equipement=equipment, planMaintenance__isnull=False)
    for d in declenchements:
        is_calendar = d.compteur.type == 'Calendaire'
        if is_calendar:
            due_date = _calendar_ordinal_to_iso(d.prochaineMaintenance)
            overdue = bool(due_date and date.fromisoformat(due_date) < today)
            detail = f"Due {due_date}" if due_date else 'Threshold date unavailable'
        else:
            due_date = None
            overdue = d.compteur.valeurCourante >= d.prochaineMaintenance
            detail = f"Threshold {d.prochaineMaintenance:g} {d.compteur.unite} (current {d.compteur.valeurCourante:g})"
        items.append({
            'plan_name': d.planMaintenance.nom,
            'plan_type': d.planMaintenance.type_plan_maintenance.libelle,
            'counter_name': d.compteur.nomCompteur,
            'due_date': due_date,
            'detail': detail,
            'is_overdue': overdue,
            'anticipation_days': d.anticipationJours,
        })
    items.sort(key=lambda x: (not x['is_overdue'], x['due_date'] or '9999-12-31'))
    return items[:10]


def get_calibration_status(equipment):
    """Return explicit calibration record or fall back to calibration certificate documents."""
    calibration = getattr(equipment, 'calibration', None)
    if calibration is not None:
        return {
            'status': calibration.status,
            'last_calibration_date': calibration.last_calibration_date.isoformat() if calibration.last_calibration_date else None,
            'next_calibration_date': calibration.next_calibration_date.isoformat() if calibration.next_calibration_date else None,
            'certificate': calibration.certificate.nomDocument if calibration.certificate_id else None,
            'notes': calibration.notes,
            'source': 'calibration_record',
        }
    cert = equipment.documents.filter(
        Q(typeDocument__nomTypeDocument__icontains='calibrat') | Q(nomDocument__icontains='calibrat')
    ).order_by('-id').first()
    if cert:
        return {
            'status': 'certificate_on_file',
            'last_calibration_date': None,
            'next_calibration_date': None,
            'certificate': cert.nomDocument,
            'certificate_id': cert.id,
            'notes': 'Calibration certificate found among equipment documents; no scheduled date recorded.',
            'source': 'document',
        }
    return {
        'status': 'unknown',
        'last_calibration_date': None,
        'next_calibration_date': None,
        'certificate': None,
        'notes': 'No calibration record or certificate available.',
        'source': 'none',
    }


def _short(text, limit=220):
    s = (text or '').replace('\r', ' ').replace('\n', ' ')
    return s[:limit] + ('…' if len(s) > limit else '')


def build_equipment_timeline(equipment, user):
    """Chronological, permission-scoped timeline of all recorded equipment events."""
    from maintenance.models import BonTravail, BonTravailConsommable, PlanMaintenance
    from smart_hospital.models import EquipmentCalibration

    events = []
    if equipment.dateCreation:
        events.append({
            'type': 'registration', 'date': equipment.dateCreation.isoformat(),
            'title': 'Equipment registered',
            'detail': f"{equipment.designation} added to the registry",
            'reference': equipment.reference or f"EQ-{equipment.id:04d}", 'url': None,
        })

    for s in equipment.statuts.order_by('-dateChangement')[:30]:
        events.append({
            'type': 'status_change', 'date': s.dateChangement.isoformat(),
            'title': 'Status changed', 'detail': s.get_statut_display(),
            'reference': None, 'url': None,
        })

    if user_has_permission(user, 'di:viewList'):
        for d in equipment.demandes_intervention.filter(archive=False).order_by('-date_creation')[:40]:
            severity = ''
            if hasattr(d, 'qr_report'):
                severity = f" · {d.qr_report.severity}/{d.qr_report.priority}"
            events.append({
                'type': 'fault_report', 'date': d.date_creation.isoformat(),
                'title': f"DI-{d.id:04d}: {d.nom}",
                'detail': f"{d.get_statut_display()} · reported by {d.utilisateur.nomUtilisateur}{severity}",
                'reference': f"DI-{d.id:04d}",
                'url': f'/Failure/{d.id}' if user_has_permission(user, 'di:viewDetail') else None,
            })

    if user_has_permission(user, 'bt:viewList'):
        bts = BonTravail.objects.filter(
            demande_intervention__equipement=equipment, archive=False
        ).select_related('demande_intervention', 'responsable').prefetch_related(
            'utilisateur_assigne', 'consommables'
        ).order_by('-date_assignation')[:40]
        for b in bts:
            base_date = b.date_assignation or b.date_prevue or b.demande_intervention.date_creation
            assigned = ', '.join(
                f"{u.prenom} {u.nomFamille}".strip() for u in b.utilisateur_assigne.all()
            )
            events.append({
                'type': 'work_order_assignment',
                'date': (base_date or timezone.now()).isoformat(),
                'title': f"WO-{b.id:04d}: {b.nom}",
                'detail': f"{b.get_statut_display()} · {b.get_type_display()}"
                          + (f" · assigned to {assigned}" if assigned else ''),
                'reference': f"WO-{b.id:04d}",
                'url': f'/intervention/{b.id}' if user_has_permission(user, 'bt:viewDetail') else None,
            })
            if b.date_fin or b.date_cloture:
                events.append({
                    'type': 'repair_completion',
                    'date': (b.date_cloture or b.date_fin).isoformat(),
                    'title': f"WO-{b.id:04d} completed",
                    'detail': _short(b.diagnostic or 'Repair closed', 220),
                    'reference': f"WO-{b.id:04d}",
                    'url': f'/intervention/{b.id}' if user_has_permission(user, 'bt:viewDetail') else None,
                })
            parts = BonTravailConsommable.objects.filter(
                bon_travail=b, quantite_utilisee__gt=0
            ).select_related('consommable')
            for line in parts:
                events.append({
                    'type': 'spare_parts_usage',
                    'date': (b.date_fin or b.date_cloture or base_date or timezone.now()).isoformat(),
                    'title': f"Spare part used: {line.consommable.designation}",
                    'detail': f"Quantity {line.quantite_utilisee} on WO-{b.id:04d}",
                    'reference': f"WO-{b.id:04d}", 'url': None,
                })

    if user_has_permission(user, 'mp:viewList'):
        for plan in PlanMaintenance.objects.filter(equipement=equipment).order_by('-id')[:20]:
            events.append({
                'type': 'preventive_maintenance',
                'date': equipment.dateCreation.isoformat() if equipment.dateCreation else timezone.now().isoformat(),
                'title': f"Preventive plan: {plan.nom}",
                'detail': f"Type {plan.type_plan_maintenance.libelle}",
                'reference': f"PM-{plan.id:04d}",
                'url': f'/MaintenancePreventive' if user_has_permission(user, 'mp:viewList') else None,
            })

    calibration = getattr(equipment, 'calibration', None)
    if calibration is not None:
        events.append({
            'type': 'calibration',
            'date': calibration.updated_at.isoformat(),
            'title': 'Calibration record updated',
            'detail': f"Status: {calibration.status}"
                      + (f" · next due {calibration.next_calibration_date}" if calibration.next_calibration_date else ''),
            'reference': None, 'url': None,
        })

    events.sort(key=lambda e: e['date'] or '', reverse=True)
    return events[:80]


def build_equipment_lookup(equipment, user):
    """Permission-scoped equipment profile for an authenticated QR scan or ID lookup."""
    latest = equipment.statuts.order_by('-dateChangement').first()
    permissions = {
        'can_create_breakdown_request': user_has_permission(user, 'di:create'),
        'can_view_equipment_details': user_has_permission(user, 'eq:viewDetail'),
        'can_edit_calibration': user_has_permission(user, 'eq:edit'),
        'can_view_maintenance_details': user_has_permission(user, 'bt:viewList'),
    }
    di_history = []
    bt_history = []
    pending_requests = []
    assigned_technicians = []
    if user_has_permission(user, 'di:viewList'):
        dis = list(equipment.demandes_intervention.filter(archive=False).order_by('-date_creation')[:15])
        di_history = [
            {'id': d.id, 'name': d.nom, 'status': d.statut, 'date': d.date_creation.isoformat()}
            for d in dis[:10]
        ]
        pending_requests = [
            {'id': d.id, 'name': d.nom, 'status': d.statut, 'date': d.date_creation.isoformat()}
            for d in dis if d.statut in ('EN_ATTENTE', 'ACCEPTEE')
        ]
    if user_has_permission(user, 'bt:viewList'):
        from maintenance.models import BonTravail
        bts = list(
            BonTravail.objects.filter(demande_intervention__equipement=equipment, archive=False)
            .select_related('demande_intervention')
            .prefetch_related('utilisateur_assigne')
            .order_by('-date_assignation')[:15]
        )
        seen_tech = set()
        for b in bts:
            bt_history.append({
                'id': b.id, 'name': b.nom, 'status': b.statut, 'type': b.type,
                'date': (b.date_assignation or b.date_prevue).isoformat()
                if (b.date_assignation or b.date_prevue) else None,
            })
            for u in b.utilisateur_assigne.all():
                label = f"{u.prenom} {u.nomFamille}".strip() or u.nomUtilisateur
                if label not in seen_tech:
                    seen_tech.add(label)
                    assigned_technicians.append({'id': u.id, 'name': label, 'role': u.role.nomRole if u.role_id else None})

    warranty_doc = equipment.documents.filter(
        Q(typeDocument__nomTypeDocument__icontains='garant')
        | Q(nomDocument__icontains='warrant')
        | Q(nomDocument__icontains='garant')
    ).order_by('-id').first()

    return {
        'equipment_id': equipment.id,
        'asset_id': equipment.reference or f"EQ-{equipment.id:04d}",
        'designation': equipment.designation,
        'reference': equipment.reference,
        'serial_number': equipment.numSerie,
        'equipment_type': equipment.type,
        'category': equipment.get_type_display() if equipment.type else (
            equipment.famille.nom if equipment.famille_id else None
        ),
        'location': equipment.lieu.nomLieu if equipment.lieu_id else None,
        'department': get_department(equipment),
        'manufacturer': equipment.fabricant.nom if equipment.fabricant_id else None,
        'model': equipment.modele.nom if equipment.modele_id else None,
        'installation_date': equipment.dateMiseEnService.isoformat() if equipment.dateMiseEnService else None,
        'purchase_date': equipment.dateCreation.date().isoformat() if equipment.dateCreation else None,
        'purchase_price': str(equipment.prixAchat) if equipment.prixAchat is not None else None,
        'warranty': {
            'available': bool(warranty_doc),
            'document': warranty_doc.nomDocument if warranty_doc else None,
            'url': f'/media/{warranty_doc.cheminAcces.name}' if warranty_doc and warranty_doc.cheminAcces else None,
        },
        'image_url': equipment.lienImage.url if equipment.lienImage else None,
        'status': latest.statut if latest else 'UNKNOWN',
        'status_changed_at': latest.dateChangement.isoformat() if latest else None,
        'assigned_technicians': assigned_technicians,
        'calibration': get_calibration_status(equipment),
        'upcoming_maintenance': get_upcoming_maintenance(equipment),
        'pending_maintenance_requests': pending_requests,
        'related_work_orders': bt_history,
        'maintenance_history': {
            'intervention_requests': di_history,
            'work_orders': bt_history,
            'restricted': not (user_has_permission(user, 'di:viewList') or user_has_permission(user, 'bt:viewList')),
        },
        'timeline': build_equipment_timeline(equipment, user),
        'permissions': permissions,
        'profile_url': f'/EquipmentDetail/{equipment.id}' if user_has_permission(user, 'eq:viewDetail') else None,
    }

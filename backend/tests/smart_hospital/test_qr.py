"""Tests for Stage 1 — QR equipment tracking."""
from datetime import date, timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIRequestFactory

from donnees.models import Document, TypeDocument
from equipement.models import DocumentEquipement
from maintenance.models import DemandeIntervention
from smart_hospital.api.qr_views import (
    QREquipmentDetailView,
    QRImageView,
    QRLabelView,
    QRBreakdownRequestView,
    QRLookupView,
    CalibrationRemindersView,
)
from smart_hospital.models import EquipmentCalibration, EquipmentQRToken, SmartHospitalAudit
from tests.factories import EquipementFactory, LieuFactory, UtilisateurFactory


@pytest.fixture
def api_user():
    user = UtilisateurFactory()
    from utilisateur.models import Permission, RolePermission
    codes = [
        'eq:viewList', 'eq:viewDetail', 'sh:qr.view', 'sh:qr.scan',
        'di:create', 'di:viewList', 'bt:viewList', 'eq:edit',
    ]
    for code in codes:
        perm, _ = Permission.objects.get_or_create(nomPermission=code)
        RolePermission.objects.get_or_create(role=user.role, permission=perm)
    return user


@pytest.fixture
def equipment():
    root = LieuFactory(nomLieu='Biomedical Department')
    child = LieuFactory(nomLieu='ICU', lieuParent=root)
    return EquipementFactory(designation='Infusion Pump <A1>', reference='IP-100', lieu=child)


def call(view, user, method='get', data=None, **kwargs):
    factory = APIRequestFactory()
    req = getattr(factory, method)('/api/smart-hospital/', data or {})
    req.api_user = user
    return view.as_view()(req, **kwargs)


@pytest.mark.django_db
def test_qr_token_is_stable_unique_and_opaque(api_user, equipment):
    r1 = call(QREquipmentDetailView, api_user, equipment_id=equipment.id)
    assert r1.status_code == 200
    token1 = EquipmentQRToken.objects.get(equipment=equipment)
    r2 = call(QREquipmentDetailView, api_user, equipment_id=equipment.id)
    assert r2.data['token'] == token1.token
    assert token1.token != str(equipment.id)
    assert len(token1.token) >= 20
    assert r2.data['qr_image_url'].endswith(f'/qr/{equipment.id}/image/')

    other = EquipementFactory()
    r3 = call(QREquipmentDetailView, api_user, equipment_id=other.id)
    assert r3.data['token'] != token1.token


@pytest.mark.django_db
def test_qr_image_and_printable_label(api_user, equipment):
    token = EquipmentQRToken.objects.create(equipment=equipment)
    img = call(QRImageView, api_user, equipment_id=equipment.id)
    assert img.status_code == 200
    assert '<svg' in img.content.decode()
    assert '<path' in img.content.decode()
    assert len(token.token) >= 20

    label = call(QRLabelView, api_user, equipment_id=equipment.id)
    assert label.status_code == 200
    body = label.content.decode()
    assert 'Infusion Pump &lt;A1&gt;' in body  # HTML-escaped
    assert 'IP-100' in body
    assert 'Biomedical Department' in body
    assert 'attachment' in label['Content-Disposition']


@pytest.mark.django_db
def test_qr_lookup_scopes_data_and_audit(api_user, equipment):
    token = EquipmentQRToken.objects.create(equipment=equipment)
    r = call(QRLookupView, api_user, 'get', {'token': token.token})
    assert r.status_code == 200
    assert r.data['designation'] == equipment.designation
    assert r.data['department'] == 'Biomedical Department'
    assert r.data['location'] == 'ICU'
    assert r.data['permissions']['can_create_breakdown_request'] is True
    assert r.data['calibration']['status'] == 'unknown'
    token.refresh_from_db()
    assert token.scan_count == 1 and token.last_scanned_at is not None
    assert SmartHospitalAudit.objects.filter(action='qr_scanned').exists()


@pytest.mark.django_db
def test_qr_lookup_rejects_invalid_revoked_and_unauthorized(api_user, equipment):
    token = EquipmentQRToken.objects.create(equipment=equipment)
    assert call(QRLookupView, api_user, 'get', {'token': 'not-a-real-token'}).status_code == 404

    no_perm = UtilisateurFactory()
    assert call(QRLookupView, no_perm, 'get', {'token': token.token}).status_code == 403

    token.revoked = True
    token.save()
    assert call(QRLookupView, api_user, 'get', {'token': token.token}).status_code == 404


@pytest.mark.django_db
def test_breakdown_request_via_qr(api_user, equipment):
    token = EquipmentQRToken.objects.create(equipment=equipment)
    r = call(QRBreakdownRequestView, api_user, 'post', {
        'token': token.token,
        'commentaire': 'Pump alarm E-42 during infusion',
        'statut_suppose': 'DEGRADE',
    })
    assert r.status_code == 201
    di = DemandeIntervention.objects.get(pk=r.data['id'])
    assert di.equipement == equipment
    assert di.utilisateur == api_user
    assert di.statut == 'EN_ATTENTE'
    assert SmartHospitalAudit.objects.filter(action='qr_breakdown_request_created').exists()

    # Missing comment and invalid status
    assert call(QRBreakdownRequestView, api_user, 'post', {'token': token.token}).status_code == 400
    assert call(QRBreakdownRequestView, api_user, 'post', {
        'token': token.token, 'commentaire': 'x', 'statut_suppose': 'INVALID'
    }).status_code == 400

    # User without di:create cannot submit
    no_perm = UtilisateurFactory()
    assert call(QRBreakdownRequestView, no_perm, 'post', {
        'token': token.token, 'commentaire': 'x'
    }).status_code == 403


@pytest.mark.django_db
def test_calibration_status_and_reminders(api_user, equipment):
    today = date.today()
    EquipmentCalibration.objects.create(
        equipment=equipment,
        last_calibration_date=today - timedelta(days=360),
        next_calibration_date=today - timedelta(days=5),
    )
    token = EquipmentQRToken.objects.create(equipment=equipment)
    lookup = call(QRLookupView, api_user, 'get', {'token': token.token})
    assert lookup.data['calibration']['status'] == 'overdue'
    assert lookup.data['calibration']['source'] == 'calibration_record'

    reminders = call(CalibrationRemindersView, api_user)
    assert reminders.status_code == 200
    assert reminders.data['count'] == 1
    assert reminders.data['results'][0]['status'] == 'overdue'

    # Document-based fallback when no calibration record exists
    other = EquipementFactory()
    doc_type = TypeDocument.objects.create(nomTypeDocument='Calibration Certificate')
    doc = Document.objects.create(nomDocument='calib-2026.pdf', typeDocument=doc_type)
    DocumentEquipement.objects.create(equipement=other, document=doc)
    assert call(QRLookupView, api_user, 'get', {
        'token': EquipmentQRToken.objects.create(equipment=other).token
    }).data['calibration']['status'] == 'certificate_on_file'


@pytest.mark.django_db
def test_qr_list_requires_permission(api_user, equipment):
    EquipmentQRToken.objects.create(equipment=equipment)
    no_perm = UtilisateurFactory()
    assert call(QREquipmentDetailView, no_perm, equipment_id=equipment.id).status_code == 403


@pytest.mark.django_db
def test_qr_png_download(api_user, equipment):
    from smart_hospital.api.qr_views import QRPNGImageView
    token = EquipmentQRToken.objects.create(equipment=equipment)
    req = APIRequestFactory().get('/api/smart-hospital/qr/1/image.png/?download=1')
    req.api_user = api_user
    res = QRPNGImageView.as_view()(req, equipment_id=equipment.id)
    assert res.status_code == 200
    assert res['Content-Type'] == 'image/png'
    assert res.content.startswith(b'\x89PNG')
    assert 'attachment' in res['Content-Disposition']
    assert token.token[:8] in res['Content-Disposition']


@pytest.mark.django_db
def test_manual_equipment_id_lookup_and_unauthorized(api_user, equipment):
    from smart_hospital.api.qr_views import QREquipmentIdLookupView
    r = call(QREquipmentIdLookupView, api_user, 'get', {'equipment_id': str(equipment.id)})
    assert r.status_code == 200
    assert r.data['equipment_id'] == equipment.id
    assert r.data['asset_id'] == (equipment.reference or f"EQ-{equipment.id:04d}")
    assert 'timeline' in r.data and any(e['type'] == 'registration' for e in r.data['timeline'])

    assert call(QREquipmentIdLookupView, api_user, 'get', {'equipment_id': '999999'}).status_code == 404

    operator = UtilisateurFactory()
    from utilisateur.models import Permission, RolePermission
    p, _ = Permission.objects.get_or_create(nomPermission='sh:qr.scan')
    RolePermission.objects.get_or_create(role=operator.role, permission=p)
    assert call(QREquipmentIdLookupView, operator, 'get', {'equipment_id': str(equipment.id)}).status_code == 200
    # Operators cannot generate/download QR labels
    assert call(QREquipmentDetailView, operator, equipment_id=equipment.id).status_code == 403


@pytest.mark.django_db
def test_rich_qr_fault_report_with_image(api_user, equipment):
    from io import BytesIO
    from PIL import Image
    from smart_hospital.models import QRBreakdownReport

    token = EquipmentQRToken.objects.create(equipment=equipment)
    buf = BytesIO()
    Image.new('RGB', (20, 20), color='red').save(buf, format='PNG')
    img = SimpleUploadedFile('fault.png', buf.getvalue(), content_type='image/png')

    req = APIRequestFactory().post('/api/smart-hospital/qr/breakdown-request/', {
        'token': token.token,
        'nom': 'Pump alarm E-42',
        'commentaire': 'Alarm repeats every 10 minutes during infusion',
        'severite': 'HIGH',
        'priorite': 'CRITICAL',
        'images': [img],
    }, format='multipart')
    req.api_user = api_user
    res = QRBreakdownRequestView.as_view()(req)
    assert res.status_code == 201
    assert res.data['severity'] == 'HIGH' and res.data['priority'] == 'CRITICAL'
    assert res.data['reported_by'] == api_user.nomUtilisateur
    assert len(res.data['attachments']) == 1
    report = QRBreakdownReport.objects.get(demande_id=res.data['id'])
    assert report.severity == 'HIGH' and report.priority == 'CRITICAL'

    # Invalid severity rejected
    assert call(QRBreakdownRequestView, api_user, 'post', {
        'token': token.token, 'commentaire': 'x', 'severite': 'INVALID'
    }).status_code == 400

    # Full equipment timeline includes fault report and registration
    lookup = call(QRLookupView, api_user, 'get', {'token': token.token})
    types = {e['type'] for e in lookup.data['timeline']}
    assert {'registration', 'fault_report'} <= types
    assert lookup.data['pending_maintenance_requests']


@pytest.mark.django_db
def test_lookup_reports_missing_optional_fields_without_fabrication(api_user, equipment):
    token = EquipmentQRToken.objects.create(equipment=equipment)
    data = call(QRLookupView, api_user, 'get', {'token': token.token}).data
    assert data['installation_date'] is None
    assert data['warranty']['available'] is False
    assert data['assigned_technicians'] == []


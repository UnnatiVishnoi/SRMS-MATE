import pytest
from rest_framework.test import APIRequestFactory

from maintenance.api.viewsets import MaintenanceCalendarViewSet
from tests.factories import (
    CompteurFactory,
    DeclencherFactory,
    EquipementFactory,
    PlanMaintenanceFactory,
)


@pytest.fixture
def api_factory():
    return APIRequestFactory()


@pytest.mark.django_db
def test_should_return_calendar_triggers_with_anticipation(api_factory):
    """
    Les déclenchements calendaires exposent l'équipement, la date prévue,
    l'anticipation et la date de déclenchement effective.
    """
    # GIVEN
    equipement = EquipementFactory(designation="Pompe principale")
    compteur = CompteurFactory(equipement=equipement, type="Calendaire", unite="jours")
    plan = PlanMaintenanceFactory(equipement=equipement, nom="Révision trimestrielle")
    decl = DeclencherFactory(
        compteur=compteur,
        planMaintenance=plan,
        prochaineMaintenance=740000,
        anticipationJours=10,
    )

    # Autres déclenchements à exclure
    compteur_num = CompteurFactory(type="Numérique", unite="Heures")
    DeclencherFactory(compteur=compteur_num, prochaineMaintenance=500)
    equipement_archive = EquipementFactory(archive=True)
    compteur_archive = CompteurFactory(equipement=equipement_archive, type="Calendaire")
    DeclencherFactory(compteur=compteur_archive, prochaineMaintenance=740001)

    # WHEN
    view = MaintenanceCalendarViewSet.as_view({"get": "list"})
    response = view(api_factory.get("/api/maintenance/"))

    # THEN
    assert response.status_code == 200
    assert len(response.data) == 1
    item = response.data[0]
    assert item["id"] == decl.id
    assert item["equipement"]["nom"] == "Pompe principale"
    assert item["planMaintenance"]["nom"] == "Révision trimestrielle"
    assert item["prochaineMaintenance"] == 740000
    assert item["anticipationJours"] == 10
    assert item["dateDeclenchement"] == 739990

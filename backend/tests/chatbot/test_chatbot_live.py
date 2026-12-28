"""Test d'intégration réel avec l'API Gemini (exécuté uniquement si GEMINI_API_KEY est définie)."""

import pytest
from rest_framework.test import APIClient

from chatbot.services import is_configured
from equipement.models import StatutEquipement
from security.models import create_token
from tests.factories import EquipementFactory, UtilisateurFactory
from utilisateur.models import Permission, UtilisateurPermission

pytestmark = pytest.mark.skipif(
    not is_configured(),
    reason="GEMINI_API_KEY absente : test d'intégration live ignoré",
)


@pytest.mark.django_db
def test_live_assistant_answers_from_database(monkeypatch):
    """
    Vérifie le parcours complet : token -> permissions -> contexte DB -> Gemini réel.
    Aucun mock du SDK ni de la réponse n'est utilisé ici.
    """
    user = UtilisateurFactory()
    permission, _ = Permission.objects.get_or_create(nomPermission='eq:viewList')
    UtilisateurPermission.objects.get_or_create(utilisateur=user, permission=permission)

    equipement = EquipementFactory(designation='Pompe de dialyse LiveTest')
    StatutEquipement.objects.create(equipement=equipement, statut='EN_FONCTIONNEMENT')

    token = create_token(user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    response = client.post(
        '/api/chatbot/',
        {'message': "Quel est le statut de l'équipement Pompe de dialyse LiveTest ?"},
        format='json',
    )

    assert response.status_code == 200
    assert response.data['model']
    assert 'Pompe de dialyse LiveTest' in response.data['answer']
    assert 'General recommendations' in response.data['answer']

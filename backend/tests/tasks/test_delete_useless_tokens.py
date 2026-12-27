import pytest
from datetime import timedelta
from django.utils import timezone

from security.models import ApiToken
from tasks.deletedExpiredTokens import delete_useless_tokens
from tests.factories import UtilisateurFactory


@pytest.mark.django_db
def test_should_delete_expired_or_revoked_tokens_only():
    """
    Seuls les tokens expirés ou révoqués sont supprimés ; un token valide
    et non révoqué doit être conservé.
    """
    # GIVEN
    user = UtilisateurFactory()
    now = timezone.now()

    ApiToken.objects.create(
        token_hash='expired_hash',
        user=user,
        valid_until=now - timedelta(hours=1),
    )
    ApiToken.objects.create(
        token_hash='revoked_hash',
        user=user,
        valid_until=now + timedelta(hours=1),
        is_revoked=True,
    )
    valid = ApiToken.objects.create(
        token_hash='valid_hash',
        user=user,
        valid_until=now + timedelta(hours=1),
    )

    # WHEN
    deleted_count = delete_useless_tokens()

    # THEN
    assert deleted_count == 2
    assert list(ApiToken.objects.values_list('token_hash', flat=True)) == [valid.token_hash]


@pytest.mark.django_db
def test_should_return_zero_when_no_useless_tokens():
    """
    Sans token expiré ni révoqué, la tâche ne supprime rien et retourne 0.
    """
    # GIVEN
    user = UtilisateurFactory()
    ApiToken.objects.create(
        token_hash='active_hash',
        user=user,
        valid_until=timezone.now() + timedelta(hours=1),
    )

    # WHEN
    deleted_count = delete_useless_tokens()

    # THEN
    assert deleted_count == 0
    assert ApiToken.objects.filter(token_hash='active_hash').exists()

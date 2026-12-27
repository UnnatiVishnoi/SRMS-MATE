"""
Tâche planifiée : nettoyage des tokens d'API expirés ou révoqués.
"""

import logging

from django.db import DatabaseError
from django.db.models import Q
from django.utils import timezone

from security.models import ApiToken

logger = logging.getLogger('tasks')


def delete_useless_tokens():
    """
    Supprime uniquement les tokens d'API expirés (valid_until <= maintenant)
    ou révoqués (is_revoked=True). Les tokens valides sont conservés.

    Retourne le nombre de tokens supprimés (0 si aucun ou en cas d'erreur).
    """
    try:
        now = timezone.now()
        useless_tokens = ApiToken.objects.filter(
            Q(valid_until__lte=now) | Q(is_revoked=True)
        )
        deleted_count = useless_tokens.count()
        if deleted_count:
            useless_tokens.delete()
            logger.info(f"{deleted_count} token(s) d'API expiré(s) ou révoqué(s) supprimé(s).")
        return deleted_count
    except DatabaseError:
        logger.exception("Erreur dans le cron delete_useless_tokens")
        return 0

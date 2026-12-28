import os
import secrets
from io import StringIO

from django.core.management import call_command
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status


class SeedDemoDataView(APIView):
    """
    POST /api/tasks/seed-demo-data/

    Precharge un jeu de donnees de demonstration (equipements, utilisateurs,
    interventions, stocks) dans la base. Reserve au role Responsable GMAO :
    la commande sous-jacente (`seed_tp_data`) supprime les donnees existantes
    avant de recharger le jeu de demo, ce n'est donc pas une action anodine.
    """

    def post(self, request, *args, **kwargs):
        utilisateur = getattr(request, "api_user", None)
        role = getattr(getattr(utilisateur, "role", None), "nomRole", None)

        if role != "Responsable GMAO":
            return Response(
                {"error": "Only the SRMS-MATE Manager can load demonstration data."},
                status=status.HTTP_403_FORBIDDEN,
            )

        output = StringIO()
        try:
            call_command("seed_tp_data", stdout=output)
        except Exception as exc:
            return Response(
                {"error": f"Failed to load demonstration data: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {"message": "Demonstration data loaded successfully.", "detail": output.getvalue()},
            status=status.HTTP_200_OK,
        )


class RunScheduledTasksView(APIView):
    """
    POST /api/tasks/run-scheduled/

    Declenche les taches periodiques via un secret partage (X-Cron-Secret),
    alternative gratuite aux Cron Jobs payants de Render (ex. GitHub Actions).
    """

    def post(self, request, *args, **kwargs):
        expected = (os.getenv('CRON_SECRET') or '').strip()
        provided = request.headers.get('X-Cron-Secret', '')
        if not expected or not secrets.compare_digest(provided, expected):
            return Response(
                {"error": "Unauthorized"},
                status=status.HTTP_403_FORBIDDEN,
            )

        output = StringIO()
        try:
            call_command('run_scheduled_tasks', stdout=output)
        except Exception as exc:
            return Response(
                {"error": f"Scheduled tasks failed: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {"status": "ok", "detail": output.getvalue()},
            status=status.HTTP_200_OK,
        )

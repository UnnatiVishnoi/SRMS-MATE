import hashlib

from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from chatbot.api.serializers import ChatbotRequestSerializer
from chatbot.services import (
    READ_PERMISSIONS,
    ChatbotConfigurationError,
    ChatbotServiceError,
    ask_gemini,
    build_context,
    get_user_permissions,
    is_configured,
)
from security.models import ApiToken
from utilisateur.models import Utilisateur


class IsApiUtilisateur(BasePermission):
    """Vérifie que l'authentification a résolu un Utilisateur GIMAO."""

    def has_permission(self, request, view):
        return isinstance(getattr(request, 'user', None), Utilisateur)


class BearerApiTokenAuthentication(BaseAuthentication):
    """Authentification par token Bearer, cohérente avec ApiTokenMiddleware."""

    def authenticate(self, request):
        api_user = getattr(request._request, 'api_user', None)
        if api_user:
            return (api_user, None)

        auth = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth.startswith('Bearer '):
            return None

        token = auth[7:].strip()
        if not token:
            raise AuthenticationFailed('Token invalide')

        token_hash = hashlib.sha256(token.encode()).hexdigest()
        try:
            api_token = ApiToken.objects.get(token_hash=token_hash)
        except ApiToken.DoesNotExist as exc:
            raise AuthenticationFailed('Token invalide') from exc

        if not api_token.is_valid():
            raise AuthenticationFailed('Token expiré ou révoqué')
        return (api_token.user, None)

    def authenticate_header(self, request):
        return 'Bearer'


class ChatbotView(APIView):
    """Question-réponse en lecture seule sur les données autorisées de l'utilisateur."""

    authentication_classes = [BearerApiTokenAuthentication]
    permission_classes = [IsApiUtilisateur]

    def post(self, request):
        serializer = ChatbotRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        perms = set(get_user_permissions(user))
        if not perms.intersection(READ_PERMISSIONS):
            return Response(
                {"error": "Permission refusée : aucun accès en lecture aux données de maintenance."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not is_configured():
            return Response(
                {
                    "error": (
                        "GEMINI_API_KEY n'est pas configurée sur le serveur. "
                        "Définissez la variable d'environnement GEMINI_API_KEY pour activer l'assistant IA."
                    ),
                    "code": "not_configured",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        context = build_context(user)
        try:
            answer, model = ask_gemini(
                serializer.validated_data['message'],
                history=serializer.validated_data.get('history') or [],
                context=context,
            )
        except ChatbotConfigurationError as exc:
            return Response({"error": str(exc), "code": "not_configured"}, status=503)
        except ChatbotServiceError as exc:
            return Response({"error": str(exc), "code": "service_error"}, status=502)

        return Response(
            {
                "answer": answer,
                "model": model,
                "sources": "base_de_donnees_autorisee",
                "context_summary": {
                    key: len(value) if isinstance(value, list) else value
                    for key, value in context.items()
                    if key != 'perimetre_autorise'
                },
            },
            status=status.HTTP_200_OK,
        )

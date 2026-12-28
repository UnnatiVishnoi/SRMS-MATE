# gimao/urls.py
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from gimao.views import health_view, home_view, spa_view
from maintenance.api.viewsets import BonTravailViewSet
from tasks.views import SeedDemoDataView, RunScheduledTasksView

# ---- Personnalisation de l'interface d'administration ----
admin.site.site_header = "SRMS-MATE — Administration"
admin.site.site_title  = "SRMS-MATE Admin"
admin.site.index_title = "Administration Dashboard"

schema_view = get_schema_view(
    openapi.Info(
        title="SRMS-MATE API",
        default_version='v1',
        description="SRMS-MATE API — AI-Powered Biomedical Equipment and Maintenance Management System",
        contact=openapi.Contact(email="contact@srms-mate.local"),
        license=openapi.License(name="GNU Affero General Public License v3"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [

    path('health/', health_view, name='health'),
    path('admin/', admin.site.urls),
    
    # Swagger / API Documentation
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    
    # API endpoints
    path(
        'api/bons-travail/<int:pk>/update_consommable_distribution/',
        BonTravailViewSet.as_view({'patch': 'update_consommable_distribution'}),
        name='bon-travail-update-consommable-distribution-direct',
    ),
    path(
        'api/bons-travail/<int:pk>/cancel_mise_de_cote/',
        BonTravailViewSet.as_view({'patch': 'cancel_mise_de_cote'}),
        name='bon-travail-cancel-mise-de-cote-direct',
    ),
    path(
        'api/bons-travail/<int:pk>/set_recupere/',
        BonTravailViewSet.as_view({'patch': 'set_recupere'}),
        name='bon-travail-set-recupere-direct',
    ),
    path('api/', include('equipement.api.urls')),
    path('api/', include('maintenance.api.urls')),
    path('api/', include('utilisateur.api.urls')),
    path('api/', include('donnees.api.urls')),
    path('api/', include('stock.api.urls')),
    path('api/export/', include('exportData.urls')),
    path('api/import/', include('importData.urls')),
    path('api/tasks/seed-demo-data/', SeedDemoDataView.as_view(), name='seed-demo-data'),
    path('api/tasks/run-scheduled/', RunScheduledTasksView.as_view(), name='run-scheduled-tasks'),
    path('api/', include('chatbot.api.urls')),
    path('api/smart-hospital/', include('smart_hospital.urls')),
]


if getattr(settings, 'SERVE_FRONTEND', False):
    # SPA client-side routes must not be swallowed by /api, /admin, /static, /media or docs.
    urlpatterns += [
        re_path(r'^(?!api/|admin/|static/|media/|health/|swagger|redoc).*$', spa_view, name='spa-fallback'),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

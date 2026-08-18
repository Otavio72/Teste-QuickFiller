"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from transcricoes.views import upload_documento, exportar_planilha_api ,criar_transcricao_api,healthz,transcricao_api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", upload_documento, name="upload_documento"),

    path(
        "api/transcricoes",
        criar_transcricao_api,
        name="criar_transcricao_api"
    ),

    path(
        "api/transcricoes/<str:transcricao_id>",
        transcricao_api,
        name="transcricao_api"
    ),

    path(
        "api/transcricoes/<str:transcricao_id>/planilha",
        exportar_planilha_api,
        name="exportar_planilha_api"
    ),

    path("healthz", 
         healthz, 
         name="healthz"
         ),
]


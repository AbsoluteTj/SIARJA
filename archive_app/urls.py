"""
URL configuration for my_archive_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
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
# my_archive_project/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from rest_framework.routers import DefaultRouter
# BARIS TAMBAHAN: Import view baru (arsip_view dan about_view) + view detail baru
from archive_app.views import ArsipViewSet, download_file, home, arsip_view, about_view, arsip_detail_view  # Tambah arsip_detail_view

router = DefaultRouter()
router.register(r'arsip', ArsipViewSet, basename='arsip')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/arsip/download/<path:filename>/', download_file, name='download_file'),
    path('', home, name='home'),
    
    # BARIS TAMBAHAN: URL untuk menu navigasi yang baru
    path('arsip/', arsip_view, name='arsip'),
    path('arsip/detail.html', arsip_detail_view, name='arsip_detail'),  # BARU: Untuk detail.html dengan query ?id=
    path('about/', about_view, name='about'),
    
    path('frontend/<path:path>/', serve, {'document_root': settings.BASE_DIR / 'frontend'}),
]

# Tambahkan baris ini untuk development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

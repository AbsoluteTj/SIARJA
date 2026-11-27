"""
URL configuration for my_archive_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from rest_framework.routers import DefaultRouter
from archive_app.views import ArsipViewSet, download_file, home, arsip_view, about_view, arsip_detail_view

router = DefaultRouter()
router.register(r'arsip', ArsipViewSet, basename='arsip')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/arsip/download/<path:filename>/', download_file, name='download_file'),
    path('', home, name='home'),
    
    path('arsip/', arsip_view, name='arsip'),
    path('arsip/detail.html', arsip_detail_view, name='arsip_detail'),
    path('about/', about_view, name='about'),
    
    path('frontend/<path:path>/', serve, {'document_root': settings.BASE_DIR / 'frontend'}),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

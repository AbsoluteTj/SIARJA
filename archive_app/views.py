from django.shortcuts import render, redirect, get_object_or_404
from rest_framework import generics, filters, viewsets
from django_filters.rest_framework import DjangoFilterBackend
from .models import Arsip
from .serializers import ArsipSerializer
from .services import hitung_status_akhir_arsip  # <-- Tambahkan import ini
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.http import FileResponse, Http404, HttpResponse
from django.conf import settings
import os


@method_decorator(csrf_exempt, name='dispatch')
class ArsipViewSet(viewsets.ModelViewSet):
    queryset = Arsip.objects.all()
    serializer_class = ArsipSerializer
    
    # Tambahkan filter backends dan fields di sini
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['rak_arsip', 'kurun_waktu']
    search_fields = ['nomor_berkas', 'uraian_informasi', 'kode_klasifikasi']

def download_file(request, filename):
    file_path = os.path.join(settings.MEDIA_ROOT, filename)
    
    if os.path.exists(file_path):
        return FileResponse(open(file_path, 'rb'), as_attachment=True)
    raise Http404("File tidak ditemukan.")  

def home(request):
    with open(os.path.join(settings.BASE_DIR, 'frontend', 'index.html'), encoding='utf-8') as f:
        return HttpResponse(f.read())
        
# BARIS TAMBAHAN: Function untuk halaman Arsip
def arsip_view(request):
    file_path = os.path.join(settings.BASE_DIR, 'frontend', 'arsip.html')
    if os.path.exists(file_path):
        with open(file_path, encoding='utf-8') as f:
            return HttpResponse(f.read())
    raise Http404("Halaman Arsip tidak ditemukan.")

# BARIS TAMBAHAN: Function untuk halaman About
def about_view(request):
    file_path = os.path.join(settings.BASE_DIR, 'frontend', 'about.html')
    if os.path.exists(file_path):
        with open(file_path, encoding='utf-8') as f:
            return HttpResponse(f.read())
    raise Http404("Halaman About tidak ditemukan.")

# BARU: Function untuk halaman Detail Arsip (serve statis detail.html)
def arsip_detail_view(request):
    file_path = os.path.join(settings.BASE_DIR, 'frontend', 'detail.html')  
    if os.path.exists(file_path):
        with open(file_path, encoding='utf-8') as f:
            return HttpResponse(f.read())
    raise Http404("Halaman Detail Arsip tidak ditemukan.")


# ==========================================
# BARU: Function untuk Sistem Pakar (Forward Chaining)
# ==========================================
def halaman_penentuan_status(request):
    daftar_arsip = Arsip.objects.all()
    hasil_diagnosis = None
    
    if request.method == 'POST':
        arsip_id = request.POST.get('arsip_id')
        arsip = get_object_or_404(Arsip, id=arsip_id)
        
        # Ambil nilai dari input radio button di form (F3 - F7)
        f3 = request.POST.get('f3_dipakai') == 'ya'
        f4 = request.POST.get('f4_sejarah') == 'ya'
        f5 = request.POST.get('f5_perkara') == 'ya'
        f6 = request.POST.get('f6_dilarang') == 'ya'
        f7 = request.POST.get('f7_berkelanjutan') == 'ya'
        
        # Jalankan mesin inferensi dari services.py
        hasil_diagnosis = hitung_status_akhir_arsip(
            arsip=arsip,
            f3_dipakai=f3,
            f4_sejarah=f4,
            f5_perkara=f5,
            f6_dilarang=f6,
            f7_berkelanjutan=f7
        )
        
    context = {
        'daftar_arsip': daftar_arsip,
        'hasil_diagnosis': hasil_diagnosis,
    }
    return render(request, 'archive_app/penentuan_status.html', context)
# archive_app/admin.py

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.widgets import AutocompleteSelect
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html

from .models import Arsip, BeritaAcara, JRA, KeputusanStatus
from .services import hitung_status_akhir_arsip, STATUS_FINAL, WARNA_STATUS

# Menambahkan menu "Penentuan Status Akhir Arsip" di dashboard admin
admin.site.index_template = 'admin/index_custom.html'
admin.site.login_template = 'admin/login_siarja.html'
admin.site.site_header = 'SIARJA'
admin.site.site_title = 'SIARJA'
admin.site.index_title = 'Beranda Petugas'

# Nama field jawaban penilaian admin (F3 - F7) pada form
FAKTA = ('f3_dipakai', 'f4_sejarah', 'f5_perkara', 'f6_dilarang', 'f7_berkelanjutan')


_index_asli = admin.site.index


def _index_sesuai_peran(request, extra_context=None):
    """Kepala Dinas (hanya boleh melihat) langsung diarahkan ke Daftar Arsip Musnah setelah login."""
    u = request.user
    if (u.is_authenticated and u.is_staff and not u.has_perm('archive_app.change_arsip')
            and u.has_perm('archive_app.view_arsip')):
        return redirect('admin:daftar_arsip_musnah')
    return _index_asli(request, extra_context)


admin.site.index = _index_sesuai_peran


def baca_ids(teks):
    return [int(x) for x in (teks or '').split(',') if x.strip().isdigit()]


class TetapkanJRAForm(forms.Form):
    ids = forms.CharField(widget=forms.HiddenInput)
    jra = forms.ModelChoiceField(queryset=JRA.objects.all(), label='Jenis arsip (JRA)')

    def __init__(self, *args, admin_site=None, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields['jra']
        campo.widget = AutocompleteSelect(Arsip._meta.get_field('jra'), admin_site)
        campo.widget.choices = campo.choices      # daftar pilihan harus dipasang ulang pada widget baru


class CatatBeritaAcaraForm(forms.Form):
    ids = forms.CharField(widget=forms.HiddenInput)
    nomor = forms.CharField(max_length=100, label='Nomor berita acara')
    tanggal_pemusnahan = forms.DateField(label='Tanggal pemusnahan',
                                         widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'))
    dokumen = forms.FileField(required=False, label='Dokumen berita acara (PDF, boleh dikosongkan)')

    def clean_dokumen(self):
        f = self.cleaned_data.get('dokumen')
        if f and not f.name.lower().endswith('.pdf'):
            raise forms.ValidationError('File harus berformat PDF.')
        return f


def badge_status(nilai):
    """Label status berwarna (Musnah = merah, Dipermanenkan = hijau, Dinilai Kembali = oranye)."""
    nilai = (nilai or '').strip()
    warna = WARNA_STATUS.get(nilai)
    if not warna:
        return format_html('<span style="color:#999;">Belum ditetapkan</span>')
    return format_html(
        '<span style="background:{};color:#fff;padding:2px 8px;border-radius:3px;font-weight:bold;">{}</span>',
        warna, nilai)


@admin.register(JRA)
class JRAAdmin(admin.ModelAdmin):
    list_display = ('jenis_singkat', 'subbagian', 'retensi_aktif', 'retensi_inaktif', 'keterangan_jra', 'status_baca')
    search_fields = ('jenis_arsip', 'subbagian', 'bagian')   # dipakai kotak pencarian di form Arsip
    list_filter = ('status_baca', 'keterangan_jra', 'bagian')
    list_per_page = 50

    @admin.display(description='Jenis arsip')
    def jenis_singkat(self, obj):
        teks = ' '.join(obj.jenis_arsip.split())
        return teks if len(teks) <= 90 else teks[:90] + '...'


@admin.register(BeritaAcara)
class BeritaAcaraAdmin(admin.ModelAdmin):
    list_display = ('nomor', 'tanggal_pemusnahan', 'jumlah_arsip', 'dokumen_pdf')
    search_fields = ('nomor',)
    readonly_fields = ('dicatat_oleh', 'dicatat_pada')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_jml=Count('daftar_arsip'))

    @admin.display(description='Jumlah arsip', ordering='_jml')
    def jumlah_arsip(self, obj):
        return obj._jml

    @admin.display(description='Dokumen')
    def dokumen_pdf(self, obj):
        if obj.dokumen:
            return format_html('<a href="{}" target="_blank">Buka PDF</a>', obj.dokumen.url)
        return '-'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.dicatat_oleh = request.user
        super().save_model(request, obj, form, change)


class KeputusanInline(admin.TabularInline):
    """Riwayat keputusan pada halaman detail arsip (hanya dibaca)."""
    model = KeputusanStatus
    extra = 0
    can_delete = False
    fields = ('dikonfirmasi_pada', 'status_akhir', 'dikonfirmasi_oleh', 'alasan')
    readonly_fields = fields
    verbose_name_plural = 'Riwayat keputusan status akhir'

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Arsip)
class ArsipAdmin(admin.ModelAdmin):
    list_display = ('nomor_berkas', 'uraian_informasi', 'kurun_waktu', 'rak_arsip', 'jra', 'status_akhir_warna')
    search_fields = ('nomor_berkas', 'uraian_informasi')
    list_filter = ('nasib_akhir', ('berita_acara', admin.EmptyFieldListFilter), 'rak_arsip', 'kurun_waktu')
    actions = ['aksi_tetapkan_jra', 'aksi_catat_berita_acara']
    autocomplete_fields = ['jra']      # kotak pilih + cari jenis arsip JRA
    list_select_related = ('jra',)
    inlines = [KeputusanInline]
    readonly_fields = ('status_akhir_warna',)

    # "Nasib akhir" tidak diketik manual: hanya diisi lewat Konfirmasi dan simpan di sistem pakar.
    fieldsets = (
        ('Status akhir arsip', {'fields': ('status_akhir_warna',)}),
        ('Data arsip', {'fields': (
            'nomor_berkas', 'kode_klasifikasi', 'uraian_informasi', 'kurun_waktu', 'jumlah',
            'tingkat_perkembangan', 'keterangan', 'nomor_definitif_boks', 'lokasi_simpan',
            'jangka_simpan', 'rak_arsip', 'kategori_arsip', 'file_lampiran', 'jra', 'berita_acara',
        )}),
    )

    @admin.display(description='Status akhir', ordering='nasib_akhir')
    def status_akhir_warna(self, obj):
        return badge_status(obj.nasib_akhir) if obj else badge_status('')

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('penentuan-status-pakar/', self.admin_site.admin_view(self.penentuan_status_view), name='penentuan_status_pakar'),
            path('daftar-arsip-musnah/', self.admin_site.admin_view(self.daftar_arsip_musnah_view), name='daftar_arsip_musnah'),
            path('tetapkan-jra/', self.admin_site.admin_view(self.tetapkan_jra_view), name='tetapkan_jra_massal'),
            path('catat-berita-acara/', self.admin_site.admin_view(self.catat_berita_acara_view), name='catat_berita_acara'),
        ]
        return custom_urls + urls

    def penentuan_status_view(self, request):
        # Hanya pengguna yang boleh mengubah arsip (arsiparis/admin) yang boleh memakai halaman ini
        if not self.has_change_permission(request):
            raise PermissionDenied

        daftar_arsip = Arsip.objects.all().order_by('id')
        hasil_diagnosis = None
        selected_arsip = None
        jawaban = {k: 'tidak' for k in FAKTA}

        if request.method == 'POST':
            arsip_id = request.POST.get('arsip_id')
            if arsip_id:
                selected_arsip = get_object_or_404(Arsip.objects.select_related('jra'), id=arsip_id)
                jawaban = {k: ('ya' if request.POST.get(k) == 'ya' else 'tidak') for k in FAKTA}

                # Jalankan mesin inferensi Forward Chaining dari services.py
                hasil_diagnosis = hitung_status_akhir_arsip(
                    arsip=selected_arsip,
                    f3_dipakai=jawaban['f3_dipakai'] == 'ya',
                    f4_sejarah=jawaban['f4_sejarah'] == 'ya',
                    f5_perkara=jawaban['f5_perkara'] == 'ya',
                    f6_dilarang=jawaban['f6_dilarang'] == 'ya',
                    f7_berkelanjutan=jawaban['f7_berkelanjutan'] == 'ya',
                )

                if request.POST.get('aksi') == 'konfirmasi':
                    if self._simpan_keputusan(request, selected_arsip, hasil_diagnosis, jawaban):
                        return redirect(request.path)

        status = hasil_diagnosis['status_akhir'] if hasil_diagnosis else ''
        sudah_musnah = bool(selected_arsip and selected_arsip.nasib_akhir == 'Musnah')
        riwayat_terakhir = (selected_arsip.riwayat_keputusan.select_related('dikonfirmasi_oleh').first()
                            if selected_arsip else None)

        context = {
            **self.admin_site.each_context(request),
            'daftar_arsip': daftar_arsip,
            'hasil_diagnosis': hasil_diagnosis,
            'selected_arsip': selected_arsip,
            'jawaban': jawaban,
            'warna_status': WARNA_STATUS.get(status, '#7f8c8d'),
            'bisa_dikonfirmasi': status in STATUS_FINAL and not sudah_musnah,
            'sudah_musnah': sudah_musnah,
            'status_tersimpan': (selected_arsip.nasib_akhir if selected_arsip and
                                 selected_arsip.nasib_akhir in WARNA_STATUS else ''),
            'warna_tersimpan': WARNA_STATUS.get(selected_arsip.nasib_akhir, '#7f8c8d') if selected_arsip else '',
            'riwayat_terakhir': riwayat_terakhir,
            'title': 'Penentuan Status Akhir Arsip (Sistem Pakar)',
        }
        return render(request, 'admin/penentuan_status.html', context)

    def _simpan_keputusan(self, request, arsip, hasil, jawaban):
        """Simpan keputusan. Mengembalikan True jika berhasil."""
        status = hasil['status_akhir']

        if status not in STATUS_FINAL:
            messages.error(request, f'Hasil "{status}" bukan status akhir, jadi tidak dapat disimpan.')
            return False
        # Pastikan yang disimpan sama dengan yang tadi dilihat arsiparis
        if (request.POST.get('arsip_ditampilkan') != str(arsip.id)
                or request.POST.get('status_ditampilkan') != status):
            messages.error(request, 'Pilihan arsip atau jawaban berubah setelah hasil ditampilkan. '
                                    'Tekan "Tentukan status akhir" lagi, lalu konfirmasi.')
            return False
        if arsip.nasib_akhir == 'Musnah':
            messages.error(request, 'Arsip ini sudah berstatus Musnah dan tidak dapat diubah lagi.')
            return False

        info = hasil.get('info') or {}
        with transaction.atomic():
            KeputusanStatus.objects.create(
                arsip=arsip,
                status_akhir=status,
                alasan=hasil['alasan'],
                rekomendasi=hasil['rekomendasi'],
                jejak_aturan='\n'.join(hasil.get('jejak', [])),
                jawaban_admin=jawaban,
                jenis_arsip_jra=info.get('jenis_arsip', ''),
                usia_arsip=info.get('usia_arsip'),
                dikonfirmasi_oleh=request.user,
            )
            Arsip.objects.filter(pk=arsip.pk).update(nasib_akhir=status)

        messages.success(request, f'Keputusan "{status}" untuk arsip nomor {arsip.nomor_berkas} '
                                  f'(kurun waktu {arsip.kurun_waktu}) berhasil disimpan.')
        return True

    # ---------------------------------------------------------------- Daftar Arsip Musnah
    def daftar_arsip_musnah_view(self, request):
        """Daftar Arsip Musnah (wireframe 3.13): dapat dilihat Admin dan Kepala Dinas."""
        if not self.has_view_permission(request):
            raise PermissionDenied

        dasar = Arsip.objects.filter(nasib_akhir='Musnah')
        total = dasar.count()
        selesai = dasar.filter(berita_acara__isnull=False).count()

        q = (request.GET.get('q') or '').strip()
        status = request.GET.get('status') or ''
        qs = dasar.select_related('jra', 'berita_acara').order_by('kurun_waktu', 'id')
        if q:
            qs = qs.filter(Q(nomor_berkas__icontains=q) | Q(uraian_informasi__icontains=q) |
                           Q(jra__jenis_arsip__icontains=q) | Q(kode_klasifikasi__icontains=q))
        if status == 'selesai':
            qs = qs.filter(berita_acara__isnull=False)
        elif status == 'menunggu':
            qs = qs.filter(berita_acara__isnull=True)

        halaman = Paginator(qs, 50).get_page(request.GET.get('page'))
        context = {
            **self.admin_site.each_context(request),
            'title': 'Daftar Arsip Musnah',
            'halaman': halaman, 'q': q, 'status': status,
            'total': total, 'selesai': selesai, 'menunggu': total - selesai,
            'bisa_mencatat': self.has_change_permission(request) and request.user.has_perm('archive_app.add_beritaacara'),
            'opts': self.model._meta,
        }
        return render(request, 'admin/daftar_arsip_musnah.html', context)

    # ---------------------------------------------------------------- Aksi massal
    def _halaman_massal(self, request, template, form, jumlah, judul, url_nama, status=200):
        context = {
            **self.admin_site.each_context(request),
            'title': judul, 'form': form, 'jumlah': jumlah,
            'post_url': reverse(url_nama),
            'kembali': reverse('admin:archive_app_arsip_changelist'),
            'opts': self.model._meta,
        }
        resp = TemplateResponse(request, template, context)
        resp.status_code = status
        return resp

    @admin.action(description='Tetapkan jenis arsip (JRA) untuk arsip terpilih', permissions=['change'])
    def aksi_tetapkan_jra(self, request, queryset):
        ids = ','.join(str(i) for i in queryset.values_list('pk', flat=True))
        form = TetapkanJRAForm(initial={'ids': ids}, admin_site=self.admin_site)
        return self._halaman_massal(request, 'admin/tetapkan_jra.html', form, queryset.count(),
                                    'Tetapkan jenis arsip (JRA)', 'admin:tetapkan_jra_massal')

    @admin.action(description='Catat berita acara pemusnahan untuk arsip terpilih', permissions=['change'])
    def aksi_catat_berita_acara(self, request, queryset):
        if not request.user.has_perm('archive_app.add_beritaacara'):
            raise PermissionDenied
        layak = queryset.filter(nasib_akhir='Musnah', berita_acara__isnull=True)
        if not layak.exists():
            self.message_user(request, 'Tidak ada arsip berstatus Musnah yang belum punya berita acara '
                                       'di antara arsip yang dipilih.', messages.WARNING)
            return None
        ids = ','.join(str(i) for i in layak.values_list('pk', flat=True))
        form = CatatBeritaAcaraForm(initial={'ids': ids})
        return self._halaman_massal(request, 'admin/catat_berita_acara.html', form, layak.count(),
                                    'Catat berita acara pemusnahan', 'admin:catat_berita_acara')

    def tetapkan_jra_view(self, request):
        if not self.has_change_permission(request):
            raise PermissionDenied
        if request.method != 'POST':
            return redirect('admin:archive_app_arsip_changelist')
        form = TetapkanJRAForm(request.POST, admin_site=self.admin_site)
        ids = baca_ids(request.POST.get('ids'))
        if form.is_valid() and ids:
            jra = form.cleaned_data['jra']
            n = Arsip.objects.filter(pk__in=ids).update(jra=jra)
            self.message_user(request, f'{n} arsip dihubungkan ke JRA: {jra}', messages.SUCCESS)
            return redirect('admin:archive_app_arsip_changelist')
        return self._halaman_massal(request, 'admin/tetapkan_jra.html', form, len(ids),
                                    'Tetapkan jenis arsip (JRA)', 'admin:tetapkan_jra_massal')

    def catat_berita_acara_view(self, request):
        if not (self.has_change_permission(request) and request.user.has_perm('archive_app.add_beritaacara')):
            raise PermissionDenied
        if request.method != 'POST':
            return redirect('admin:archive_app_arsip_changelist')
        form = CatatBeritaAcaraForm(request.POST, request.FILES)
        ids = baca_ids(request.POST.get('ids'))
        if form.is_valid() and ids:
            nomor = form.cleaned_data['nomor'].strip()
            tanggal = form.cleaned_data['tanggal_pemusnahan']
            dokumen = form.cleaned_data['dokumen']
            ba = BeritaAcara.objects.filter(nomor=nomor).first()
            if ba and ba.tanggal_pemusnahan != tanggal:
                form.add_error('tanggal_pemusnahan',
                               f'Nomor ini sudah tercatat dengan tanggal {ba.tanggal_pemusnahan:%d-%m-%Y}.')
            else:
                layak = Arsip.objects.filter(pk__in=ids, nasib_akhir='Musnah', berita_acara__isnull=True)
                if not layak.exists():
                    form.add_error(None, 'Tidak ada arsip yang layak dicatat (harus berstatus Musnah '
                                         'dan belum punya berita acara).')
                else:
                    with transaction.atomic():
                        if not ba:
                            ba = BeritaAcara(nomor=nomor, tanggal_pemusnahan=tanggal, dicatat_oleh=request.user)
                        if dokumen and not ba.dokumen:
                            ba.dokumen = dokumen
                        ba.save()
                        n = layak.update(berita_acara=ba)
                    self.message_user(request, f'Berita acara {ba.nomor} tercatat untuk {n} arsip.',
                                      messages.SUCCESS)
                    return redirect('admin:daftar_arsip_musnah')
        return self._halaman_massal(request, 'admin/catat_berita_acara.html', form, len(ids),
                                    'Catat berita acara pemusnahan', 'admin:catat_berita_acara')

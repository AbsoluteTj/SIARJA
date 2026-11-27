import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

POLA_KURUN_WAKTU = re.compile(r'^(\d{4}(-\d{4})?|-)$')


def rapikan_kurun_waktu(nilai):
    """Buang spasi berlebih. Contoh: ' 2009 - 2011 ' -> '2009-2011'."""
    nilai = ' '.join(str(nilai or '').split())
    return re.sub(r'\s*-\s*', '-', nilai)


def periksa_kurun_waktu(nilai):
    """Rapikan lalu pastikan isinya tahun saja: 2012, 2009-2011, atau - (jika tidak diketahui)."""
    nilai = rapikan_kurun_waktu(nilai)
    if not POLA_KURUN_WAKTU.match(nilai):
        raise ValidationError(
            'Isi tahun saja, tanpa kata lain. Contoh: 2012 atau 2009-2011 '
            '(atau tanda - jika tahun tidak diketahui).')
    return nilai


class JRA(models.Model):
    """Satu baris Jadwal Retensi Arsip (Perbup Jombang No. 65 Tahun 2024)."""

    KETERANGAN_CHOICES = [
        ('Musnah', 'Musnah'),
        ('Permanen', 'Permanen'),
        ('Musnah Kecuali', 'Musnah Kecuali'),
    ]
    STATUS_BACA_CHOICES = [
        ('bersih', 'Bersih'),
        ('bersyarat', 'Angka terbaca, ada syarat tambahan'),
        ('perlu_dicek', 'Perlu dicek manual'),
    ]

    baris_csv = models.PositiveIntegerField(unique=True, null=True, blank=True,
                                            help_text='Nomor baris data di file CSV (dipakai saat import ulang)')
    halaman = models.CharField(max_length=50, blank=True)
    bagian = models.CharField(max_length=300, blank=True)
    subbagian = models.CharField(max_length=300, blank=True)
    nomor = models.CharField(max_length=50, blank=True)
    jenis_arsip = models.TextField()

    # Teks asli dari CSV (tidak diubah)
    retensi_aktif_teks = models.TextField(blank=True)
    retensi_inaktif_teks = models.TextField(blank=True)
    keterangan_teks = models.TextField(blank=True)

    # Nilai yang dipakai sistem pakar (hasil pembacaan otomatis, boleh dikoreksi di admin)
    retensi_aktif = models.PositiveSmallIntegerField(null=True, blank=True, help_text='Dalam tahun')
    retensi_inaktif = models.PositiveSmallIntegerField(null=True, blank=True, help_text='Dalam tahun')
    keterangan_jra = models.CharField(max_length=20, choices=KETERANGAN_CHOICES, blank=True)

    status_baca = models.CharField(max_length=20, choices=STATUS_BACA_CHOICES, default='bersih')
    catatan = models.TextField(blank=True)

    class Meta:
        ordering = ['baris_csv', 'id']
        verbose_name = 'JRA'
        verbose_name_plural = 'JRA (Jadwal Retensi Arsip)'

    def __str__(self):
        jenis = ' '.join(self.jenis_arsip.split())
        if len(jenis) > 90:
            jenis = jenis[:90] + '...'
        bagian = self.subbagian or self.bagian
        ret = f"{self.retensi_aktif if self.retensi_aktif is not None else '?'}+" \
              f"{self.retensi_inaktif if self.retensi_inaktif is not None else '?'} th"
        ket = self.keterangan_jra or '?'
        return f"[{bagian}] {jenis} ({ret}, {ket})"


class BeritaAcara(models.Model):
    """Berita acara pemusnahan arsip. Satu berita acara dapat mencakup banyak arsip."""
    nomor = models.CharField(max_length=100, unique=True, verbose_name='Nomor berita acara')
    tanggal_pemusnahan = models.DateField(verbose_name='Tanggal pemusnahan')
    dokumen = models.FileField(upload_to='berita_acara/', blank=True, null=True,
                               validators=[FileExtensionValidator(['pdf'])],
                               verbose_name='Dokumen berita acara (PDF)',
                               help_text='Boleh dikosongkan.')
    dicatat_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name='+')
    dicatat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-tanggal_pemusnahan', '-id']
        verbose_name = 'Berita acara pemusnahan'
        verbose_name_plural = 'Berita acara pemusnahan'

    def __str__(self):
        return f"{self.nomor} ({self.tanggal_pemusnahan:%d-%m-%Y})"


class Arsip(models.Model):
    nomor_berkas = models.CharField(max_length=20)
    kode_klasifikasi = models.CharField(max_length=50)
    uraian_informasi = models.TextField()
    kurun_waktu = models.CharField(max_length=20)
    jumlah = models.IntegerField()
    tingkat_perkembangan = models.CharField(max_length=50)
    keterangan = models.TextField(blank=True, null=True)
    nomor_definitif_boks = models.CharField(max_length=50)
    lokasi_simpan = models.CharField(max_length=100)
    jangka_simpan = models.CharField(max_length=50, blank=True,
                                     help_text='Boleh dikosongkan (mengikuti JRA).')
    nasib_akhir = models.CharField(max_length=50, blank=True,
                                   help_text='Boleh dikosongkan. Diisi dari hasil keputusan sistem pakar.')
    rak_arsip = models.CharField(max_length=50)
    kategori_arsip = models.CharField(max_length=100, blank=True, null=True)
    file_lampiran = models.FileField(upload_to='lampiran/', blank=True, null=True)
    tanggal_unggah = models.DateTimeField(auto_now_add=True)
    jra = models.ForeignKey(JRA, null=True, blank=True, on_delete=models.SET_NULL,
                            related_name='daftar_arsip', verbose_name='Jenis arsip (JRA)')
    berita_acara = models.ForeignKey(BeritaAcara, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name='daftar_arsip', verbose_name='Berita acara pemusnahan')

    class Meta:
        constraints = [
            # Nomor berkas boleh sama, asal kurun waktunya berbeda (mis. nomor 25 tahun 2009 dan 25 tahun 2012)
            models.UniqueConstraint(fields=['nomor_berkas', 'kurun_waktu'],
                                    name='unik_nomor_berkas_per_kurun_waktu'),
        ]

    def clean(self):
        super().clean()
        if self.kurun_waktu:
            try:
                self.kurun_waktu = periksa_kurun_waktu(self.kurun_waktu)
            except ValidationError as e:
                raise ValidationError({'kurun_waktu': e.messages})

    def save(self, *args, **kwargs):
        self.kurun_waktu = rapikan_kurun_waktu(self.kurun_waktu)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Arsip: {self.nomor_berkas}"


class KeputusanStatus(models.Model):
    """Riwayat keputusan status akhir arsip yang dikonfirmasi arsiparis lewat sistem pakar."""

    STATUS_CHOICES = [
        ('Musnah', 'Musnah'),
        ('Dipermanenkan', 'Dipermanenkan'),
        ('Dinilai Kembali', 'Dinilai Kembali'),
    ]

    arsip = models.ForeignKey(Arsip, on_delete=models.CASCADE, related_name='riwayat_keputusan')
    status_akhir = models.CharField(max_length=20, choices=STATUS_CHOICES)
    alasan = models.TextField(blank=True)
    rekomendasi = models.TextField(blank=True)
    jejak_aturan = models.TextField(blank=True, help_text='Aturan Forward Chaining yang dijalankan')
    jawaban_admin = models.JSONField(default=dict, blank=True, help_text='Jawaban penilaian F3 - F7')
    jenis_arsip_jra = models.TextField(blank=True)
    usia_arsip = models.PositiveSmallIntegerField(null=True, blank=True)
    dikonfirmasi_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                          on_delete=models.SET_NULL, related_name='+')
    dikonfirmasi_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-dikonfirmasi_pada', '-id']
        verbose_name = 'Riwayat keputusan status akhir'
        verbose_name_plural = 'Riwayat keputusan status akhir'

    def __str__(self):
        return f"{self.arsip.nomor_berkas}: {self.status_akhir}"

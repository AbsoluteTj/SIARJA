import re
from datetime import datetime

# Status akhir yang boleh disimpan sebagai keputusan (hasil R6, R7, R8)
STATUS_FINAL = ('Musnah', 'Dipermanenkan', 'Dinilai Kembali')

# Warna label status di halaman admin
WARNA_STATUS = {
    'Musnah': '#c0392b',            # merah
    'Dipermanenkan': '#27ae60',     # hijau
    'Dinilai Kembali': '#e67e22',   # oranye
    'Belum Jatuh Tempo': '#7f8c8d', # abu-abu
    'Data Belum Lengkap': '#7f8c8d',
}

NAMA_RULE_REKOMENDASI = (
    "Peraturan Bupati Jombang Nomor 65 Tahun 2024"
)


def _data_kurang(alasan):
    return {
        'status_akhir': 'Data Belum Lengkap',
        'alasan': f'Penentuan tidak bisa dilakukan: {alasan}.',
        'rekomendasi': 'Lengkapi datanya di halaman admin, lalu coba lagi.',
        'info': None,
        'jejak': [],
    }


def _tahun_arsip(kurun_waktu):
    """Ambil tahun dari kurun_waktu. Jika berupa rentang (mis. 2009-2011), dipakai tahun terbaru."""
    tahun = [int(t) for t in re.findall(r'(?:19|20)\d{2}', str(kurun_waktu or ''))]
    return max(tahun) if tahun else None


def ringkasan_jra(arsip):
    """Data JRA + usia arsip (untuk ditampilkan). Mengembalikan (info, pesan_kurang)."""
    jra = arsip.jra
    if jra is None:
        return None, "arsip ini belum dihubungkan ke JRA (isi kolom 'Jenis arsip (JRA)' di data arsip)"
    if jra.retensi_aktif is None or jra.retensi_inaktif is None:
        return None, ("retensi aktif/inaktif pada baris JRA yang dipilih belum terbaca "
                      "(perbaiki di menu JRA, lihat kolom Catatan)")
    if jra.keterangan_jra not in ('Musnah', 'Permanen', 'Musnah Kecuali'):
        return None, ("keterangan JRA (Musnah/Permanen/Musnah Kecuali) pada baris JRA yang dipilih "
                      "belum jelas (perbaiki di menu JRA)")
    tahun_arsip = _tahun_arsip(arsip.kurun_waktu)
    if tahun_arsip is None:
        return None, "kurun waktu arsip belum memuat tahun (misalnya 2009)"

    usia = datetime.now().year - tahun_arsip
    total = jra.retensi_aktif + jra.retensi_inaktif
    info = {
        'jenis_arsip': ' '.join(jra.jenis_arsip.split()),
        'retensi_aktif': jra.retensi_aktif,
        'retensi_inaktif': jra.retensi_inaktif,
        'total_retensi': total,
        'keterangan_jra': jra.keterangan_jra,
        'keterangan_teks': jra.keterangan_teks,
        'tahun_arsip': tahun_arsip,
        'usia_arsip': usia,
        'masa_retensi': 'habis' if usia >= total else 'belum habis',
        'catatan': jra.catatan if jra.status_baca != 'bersih' else '',
    }
    return info, None


def hitung_status_akhir_arsip(arsip, f3_dipakai=False, f4_sejarah=False, f5_perkara=False,
                              f6_dilarang=False, f7_berkelanjutan=False):
    """
    Mesin inferensi Forward Chaining (aturan R1 - R9) untuk penentuan status akhir arsip.
    Retensi dan keterangan diambil dari tabel JRA (Perbup Jombang No. 65 Tahun 2024).
    """
    info, kurang = ringkasan_jra(arsip)
    if kurang:
        return _data_kurang(kurang)

    usia = info['usia_arsip']
    total = info['total_retensi']
    ket = info['keterangan_jra']
    jejak = []

    # ---------------- TAHAP 1: Penurunan fakta (R1 - R5) ----------------
    # R1: usia >= (retensi aktif + retensi inaktif)  ->  masa_retensi = "habis"
    habis = usia >= total
    if habis:
        jejak.append(f'R1: usia {usia} th >= retensi aktif + inaktif ({total} th) -> masa_retensi = habis')

    # R9: usia < (retensi aktif + retensi inaktif)  ->  belum jatuh tempo (tanpa status)
    if not habis:
        jejak.append(f'R9: usia {usia} th < retensi aktif + inaktif ({total} th) -> belum jatuh tempo')
        return {
            'status_akhir': 'Belum Jatuh Tempo',
            'alasan': f'Usia arsip ({usia} tahun) belum mencapai total masa retensi ({total} tahun).',
            'rekomendasi': 'Arsip masih dalam masa simpan retensi aktif/inaktif dan belum memerlukan '
                           'proses penilaian akhir.',
            'info': info,
            'jejak': jejak,
        }

    perlu_penilaian = False
    pemicu = []

    # R2: keterangan JRA = "Musnah, Kecuali"
    if ket == 'Musnah Kecuali':
        perlu_penilaian = True
        pemicu.append('keterangan JRA "Musnah, Kecuali" (ada pengecualian)')
        jejak.append('R2: keterangan JRA = Musnah, Kecuali -> perlu_penilaian = ya')

    # R3: keterangan "Musnah" DAN (masih dipakai pemda ATAU bernilai sejarah ATAU nilai guna berkelanjutan)
    if ket == 'Musnah' and (f3_dipakai or f4_sejarah or f7_berkelanjutan):
        perlu_penilaian = True
        if f3_dipakai:
            pemicu.append('masih dipakai untuk kepentingan pemerintah daerah')
        if f4_sejarah:
            pemicu.append('bernilai sejarah')
        if f7_berkelanjutan:
            pemicu.append('nilai guna berkelanjutan masih dipakai')
        jejak.append('R3: keterangan JRA = Musnah dan (masih dipakai / bernilai sejarah / nilai guna '
                     'berkelanjutan = ya) -> perlu_penilaian = ya')

    # R4: habis DAN terkait perkara
    if f5_perkara:
        perlu_penilaian = True
        pemicu.append('terkait perkara/kasus/sengketa/perselisihan')
        jejak.append('R4: habis dan terkait perkara = ya -> perlu_penilaian = ya')

    # R5: habis DAN dilarang peraturan
    if f6_dilarang:
        perlu_penilaian = True
        pemicu.append('pemusnahan dilarang peraturan perundang-undangan')
        jejak.append('R5: habis dan dilarang peraturan = ya -> perlu_penilaian = ya')

    # ---------------- TAHAP 2: Penentuan status akhir (R6 - R8) ----------------
    if perlu_penilaian:
        # R6
        jejak.append('R6: masa_retensi = habis dan perlu_penilaian = ya -> Dinilai Kembali')
        status = 'Dinilai Kembali'
        alasan = ('Masa retensi arsip sudah habis, tetapi ada pertimbangan khusus: '
                  + '; '.join(pemicu) + '.')
        rekomendasi = ('Tahan atau perpanjang masa simpan sampai penilaian selesai; hasilnya '
                       'dimusnahkan, diperpanjang, atau diserahkan sebagai arsip permanen '
                       '(Peraturan Bupati Jombang Nomor 65 Tahun 2024).')
    elif ket == 'Permanen':
        # R7
        jejak.append('R7: masa_retensi = habis, perlu_penilaian = tidak, keterangan JRA = Permanen -> Dipermanenkan')
        status = 'Dipermanenkan'
        alasan = 'Masa retensi arsip telah habis dan berdasarkan JRA dikategorikan sebagai arsip permanen.'
        rekomendasi = ('Serahkan kepada Lembaga Kearsipan Daerah sebagai arsip permanen '
                       '(Peraturan Bupati Jombang Nomor 65 Tahun 2024) dan (Peraturan Bupati Jombang '
                       'Nomor 35 Tahun 2025 Tentang Penyusutan, 2025).')
    else:
        # R8 (ket == 'Musnah' dan tidak ada pemicu)
        jejak.append('R8: masa_retensi = habis, perlu_penilaian = tidak, keterangan JRA = Musnah -> Musnah')
        status = 'Musnah'
        alasan = ('Masa retensi arsip telah habis, JRA berketerangan Musnah, serta tidak ada halangan '
                  'perkara, larangan peraturan, atau nilai guna khusus.')
        rekomendasi = ('Buat berita acara pemusnahan. Persetujuan pemusnahan arsip jika retensi arsip '
                       'di bawah atau kurang dari 10 tahun, maka persetujuan pemusnahan arsip diajukan atau '
                       'mendapat persetujuan dari pimpinan daerah/bupati. Sedangkan retensi arsip 10 tahun '
                       'atau lebih maka pemusnahan arsip wajib mendapatkan pertimbangan panitia penilai '
                       'arsip dan persetujuan dari ANRI. Dan setelah pemusnahan dilakukan dokumentasi dan '
                       'berita acara')

    return {
        'status_akhir': status,
        'alasan': alasan,
        'rekomendasi': rekomendasi,
        'info': info,
        'jejak': jejak,
    }

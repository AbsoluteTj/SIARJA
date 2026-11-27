import csv
import re

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from archive_app.models import JRA


TAHUN = re.compile(r'(\d+)\s*Tahun', re.IGNORECASE)
HANYA_TAHUN = re.compile(r'(?:\s*\d+\s*Tahun\s*)+', re.IGNORECASE)


def rapikan(teks):
    return ' '.join((teks or '').split())


def baca_retensi(teks):
    """Return (angka | None, status, catatan). status: bersih / bersyarat / perlu_dicek"""
    teks = rapikan(teks)
    if not teks:
        return None, 'perlu_dicek', 'retensi kosong'
    angka = [int(a) for a in TAHUN.findall(teks)]
    if not angka:
        return None, 'perlu_dicek', f'angka tahun tidak ditemukan: "{teks}"'
    if HANYA_TAHUN.fullmatch(teks):            # hanya "N Tahun" (mungkin berulang)
        if len(set(angka)) == 1:
            if len(angka) == 1:
                return angka[0], 'bersih', ''
            return angka[0], 'bersyarat', 'nilai berulang (sel gabungan di tabel asli)'
        return None, 'perlu_dicek', f'beberapa angka berbeda dalam satu sel: "{teks}"'
    if len(set(angka)) == 1 and len(angka) == 1:
        return angka[0], 'bersyarat', f'retensi bersyarat: "{teks}"'
    return None, 'perlu_dicek', f'teks retensi tidak jelas: "{teks}"'


def baca_keterangan(teks):
    teks = rapikan(teks)
    low = teks.lower()
    if not teks:
        return '', 'perlu_dicek', 'keterangan kosong'
    if low == 'musnah':
        return 'Musnah', 'bersih', ''
    if low == 'permanen':
        return 'Permanen', 'bersih', ''
    if low.startswith('musnah') and 'kecuali' in low:
        return 'Musnah Kecuali', 'bersih', ''
    kata = set(low.split())
    if kata == {'musnah'}:
        return 'Musnah', 'bersyarat', 'kata berulang (sel gabungan di tabel asli)'
    if kata == {'permanen'}:
        return 'Permanen', 'bersyarat', 'kata berulang (sel gabungan di tabel asli)'
    return '', 'perlu_dicek', f'keterangan tidak jelas: "{teks}"'


URUTAN = {'bersih': 0, 'bersyarat': 1, 'perlu_dicek': 2}


class Command(BaseCommand):
    help = 'Memasukkan Jadwal Retensi Arsip (JRA) dari file CSV ke database. Aman dijalankan berulang.'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', nargs='?', default='JRA_Jombang_2024.csv',
                            help='Nama/lokasi file CSV (default: JRA_Jombang_2024.csv)')

    def handle(self, *args, **opts):
        path = opts['csv_file']
        try:
            f = open(path, encoding='utf-8-sig', newline='')
        except FileNotFoundError:
            raise CommandError(
                f'File "{path}" tidak ditemukan. Taruh file CSV di folder yang sama dengan manage.py, '
                f'lalu jalankan lagi.')
        with f:
            baris = list(csv.DictReader(f))
        wajib = {'jenis_arsip', 'retensi_aktif', 'retensi_inaktif', 'keterangan'}
        if not baris or not wajib.issubset(baris[0].keys()):
            raise CommandError('Kolom CSV tidak sesuai. Harus ada: ' + ', '.join(sorted(wajib)))

        baru = diperbarui = judul = 0
        hitung = {'bersih': 0, 'bersyarat': 0, 'perlu_dicek': 0}
        with transaction.atomic():
            for no, r in enumerate(baris, start=1):
                if not (r['retensi_aktif'].strip() or r['retensi_inaktif'].strip() or r['keterangan'].strip()):
                    judul += 1          # baris judul/kelompok, bukan data JRA
                    continue
                aktif, s1, c1 = baca_retensi(r['retensi_aktif'])
                inaktif, s2, c2 = baca_retensi(r['retensi_inaktif'])
                ket, s3, c3 = baca_keterangan(r['keterangan'])
                status = max((s1, s2, s3), key=lambda s: URUTAN[s])
                catatan = '; '.join(x for x in (
                    f'aktif: {c1}' if c1 else '', f'inaktif: {c2}' if c2 else '', f'keterangan: {c3}' if c3 else '') if x)
                obj, dibuat = JRA.objects.update_or_create(
                    baris_csv=no,
                    defaults=dict(
                        halaman=r.get('halaman', '').strip(), bagian=r.get('bagian', '').strip(),
                        subbagian=r.get('subbagian', '').strip(), nomor=r.get('no', '').strip(),
                        jenis_arsip=rapikan(r['jenis_arsip']),
                        retensi_aktif_teks=rapikan(r['retensi_aktif']),
                        retensi_inaktif_teks=rapikan(r['retensi_inaktif']),
                        keterangan_teks=rapikan(r['keterangan']),
                        retensi_aktif=aktif, retensi_inaktif=inaktif, keterangan_jra=ket,
                        status_baca=status, catatan=catatan,
                    ))
                baru += dibuat
                diperbarui += (not dibuat)
                hitung[status] += 1


        self.stdout.write(self.style.SUCCESS('Import JRA selesai.'))
        self.stdout.write(f'  Data baru        : {baru}')
        self.stdout.write(f'  Data diperbarui  : {diperbarui}')
        self.stdout.write(f'  Baris judul dilewati: {judul}')
        self.stdout.write(f'  Bersih           : {hitung["bersih"]}')
        self.stdout.write(f'  Ada syarat tambahan (angka terbaca): {hitung["bersyarat"]}')
        self.stdout.write(f'  Perlu dicek manual: {hitung["perlu_dicek"]}')
        self.stdout.write('Baris "perlu dicek" bisa diperbaiki di Admin > JRA (filter: Status baca).')

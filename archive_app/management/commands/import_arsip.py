import csv
import io
import re

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from archive_app.models import Arsip, periksa_kurun_waktu

WAJIB = ('nomor_berkas', 'kurun_waktu', 'uraian_informasi')


def baca_teks(path):
    with open(path, 'rb') as f:
        mentah = f.read()
    for enc in ('utf-8-sig', 'cp1252'):
        try:
            return mentah.decode(enc)
        except UnicodeDecodeError:
            continue
    raise CommandError('Encoding file tidak dikenali. Simpan CSV sebagai UTF-8.')


class Command(BaseCommand):
    help = ('Memasukkan data arsip dari file CSV (tanpa file lampiran). '
            'Gunakan --uji untuk hanya memeriksa tanpa menyimpan.')

    def add_arguments(self, parser):
        parser.add_argument('csv_file', help='Nama/lokasi file CSV')
        parser.add_argument('--uji', action='store_true', help='Hanya periksa file, tidak menyimpan apa pun')

    def handle(self, *args, **opts):
        try:
            teks = baca_teks(opts['csv_file'])
        except FileNotFoundError:
            raise CommandError(f'File "{opts["csv_file"]}" tidak ditemukan. Taruh file CSV di folder yang '
                               f'sama dengan manage.py, lalu jalankan lagi.')
        try:
            dialek = csv.Sniffer().sniff(teks[:3000], delimiters=',;\t')
        except csv.Error:
            dialek = csv.excel
        baris = list(csv.DictReader(io.StringIO(teks), dialect=dialek))
        if not baris:
            raise CommandError('File CSV kosong.')
        kolom = {k.strip() for k in baris[0].keys() if k}
        kurang = [k for k in WAJIB if k not in kolom]
        if kurang:
            raise CommandError('Kolom wajib belum ada: ' + ', '.join(kurang) +
                               '. Kolom yang terbaca: ' + ', '.join(sorted(kolom)))

        galat, baru, ada = [], [], 0
        terlihat = set()
        sudah = set(Arsip.objects.values_list('nomor_berkas', 'kurun_waktu'))
        for no, r in enumerate(baris, start=2):          # baris 1 = judul kolom
            r = {(k or '').strip(): (v or '').strip() for k, v in r.items()}
            nomor, uraian = r.get('nomor_berkas', ''), r.get('uraian_informasi', '')
            if not nomor and not uraian:
                continue                                  # baris kosong
            if not nomor or not uraian:
                galat.append(f'Baris {no}: nomor_berkas dan uraian_informasi wajib diisi.')
                continue
            try:
                kurun = periksa_kurun_waktu(r.get('kurun_waktu', ''))
            except ValidationError:
                galat.append(f'Baris {no} (nomor {nomor}): kurun_waktu "{r.get("kurun_waktu", "")}" '
                             f'harus berupa tahun saja, contoh 2012 atau 2009-2011.')
                continue
            if len(nomor) > 20:
                galat.append(f'Baris {no}: nomor_berkas terlalu panjang (maks. 20 karakter).')
                continue
            kunci = (nomor, kurun)
            if kunci in sudah or kunci in terlihat:
                ada += 1
                continue
            terlihat.add(kunci)
            angka = re.findall(r'\d+', r.get('jumlah', ''))
            baru.append(Arsip(
                nomor_berkas=nomor,
                kode_klasifikasi=(r.get('kode_klasifikasi') or '-')[:50],
                uraian_informasi=uraian,
                kurun_waktu=kurun,
                jumlah=int(angka[0]) if angka else 1,
                tingkat_perkembangan=(r.get('tingkat_perkembangan') or '-')[:50],
                keterangan=r.get('keterangan', ''),
                nomor_definitif_boks=(r.get('nomor_definitif_boks') or '-')[:50],
                lokasi_simpan=(r.get('lokasi_simpan') or '-')[:100],
                rak_arsip=(r.get('rak_arsip') or '-')[:50],
                jangka_simpan='',
                nasib_akhir='',
            ))

        if galat:
            self.stdout.write(self.style.ERROR('Ada kesalahan di file CSV. TIDAK ADA data yang disimpan:'))
            for g in galat[:30]:
                self.stdout.write('  - ' + g)
            if len(galat) > 30:
                self.stdout.write(f'  ... dan {len(galat) - 30} kesalahan lain.')
            raise CommandError('Perbaiki file CSV lalu jalankan lagi.')

        if opts['uji']:
            self.stdout.write(self.style.SUCCESS('Pemeriksaan selesai (mode --uji, tidak ada yang disimpan).'))
        else:
            with transaction.atomic():
                Arsip.objects.bulk_create(baru, batch_size=200)
            self.stdout.write(self.style.SUCCESS('Import arsip selesai.'))
        self.stdout.write(f'  Arsip baru        : {len(baru)}')
        self.stdout.write(f'  Dilewati (sudah ada): {ada}')
        self.stdout.write('Langkah berikutnya: hubungkan arsip ke JRA di Admin > Arsips '
                          '(pilih beberapa arsip > Action "Tetapkan jenis arsip (JRA)").')

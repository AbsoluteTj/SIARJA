from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand

ADMIN = 'Admin (Arsiparis)'
KEPALA = 'Kepala Dinas'


def izin(model, *aksi):
    return [f'{a}_{model}' for a in aksi]


class Command(BaseCommand):
    help = 'Membuat grup peran Admin dan Kepala Dinas beserta akun default (admin & kepaladinas). Aman dijalankan berulang.'

    def handle(self, *args, **opts):
        peran = {
            ADMIN: (izin('arsip', 'add', 'change', 'delete', 'view') +
                    izin('jra', 'add', 'change', 'delete', 'view') +
                    izin('beritaacara', 'add', 'change', 'delete', 'view') +
                    izin('keputusanstatus', 'view')),
            KEPALA: (izin('arsip', 'view') + izin('jra', 'view') +
                     izin('beritaacara', 'view') + izin('keputusanstatus', 'view')),
        }
        grup_dict = {}
        for nama, daftar in peran.items():
            grup, _ = Group.objects.get_or_create(name=nama)
            perms = Permission.objects.filter(content_type__app_label='archive_app', codename__in=daftar)
            grup.permissions.set(perms)
            grup_dict[nama] = grup
            self.stdout.write(self.style.SUCCESS(f'Grup "{nama}": {perms.count()} hak akses.'))

        # Akun Admin: username 'admin', password 'Admin123!', superuser & staff
        user_admin, _ = User.objects.get_or_create(username='admin')
        user_admin.set_password('Admin123!')
        user_admin.is_staff = True
        user_admin.is_superuser = True
        user_admin.is_active = True
        user_admin.save()
        user_admin.groups.add(grup_dict[ADMIN])
        self.stdout.write(self.style.SUCCESS("Akun Admin siap: username='admin', password='Admin123!'"))

        # Akun Kepala Dinas: username 'kepaladinas', password 'Kepala123!', staff tapi bukan superuser
        user_kepala, _ = User.objects.get_or_create(username='kepaladinas')
        user_kepala.set_password('Kepala123!')
        user_kepala.is_staff = True
        user_kepala.is_superuser = False
        user_kepala.is_active = True
        user_kepala.save()
        user_kepala.groups.set([grup_dict[KEPALA]])
        self.stdout.write(self.style.SUCCESS("Akun Kepala Dinas siap: username='kepaladinas', password='Kepala123!'"))


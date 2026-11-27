from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import Arsip, periksa_kurun_waktu

class ArsipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Arsip
        fields = '__all__'  # Mengambil semua field dari model Arsip
        read_only_fields = ['nasib_akhir']  # hanya diisi lewat sistem pakar (Konfirmasi dan simpan)

    def validate_kurun_waktu(self, value):
        try:
            return periksa_kurun_waktu(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)

    def get_file_lampiran(self, obj):
        if obj.file_lampiran:
            # Mengembalikan URL dengan parameter 'download=True'
            return f"{obj.file_lampiran.url}?download=true"
        return None    
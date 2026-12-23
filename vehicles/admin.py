from django.contrib import admin

from .models import Owner, OwnerDocument, Vehicle, VehicleDocument


@admin.register(Owner)
class OwnerAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone")
    search_fields = ("name", "email", "phone")


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("registration_number", "make", "model", "year", "status", "purchase_date")
    list_filter = ("status", "make", "year")
    search_fields = ("registration_number", "vehicle_number", "make", "model")


@admin.register(VehicleDocument)
class VehicleDocumentAdmin(admin.ModelAdmin):
    list_display = ("name", "document_type", "vehicle", "expiry_date")
    list_filter = ("document_type",)
    search_fields = ("name", "document_number")


@admin.register(OwnerDocument)
class OwnerDocumentAdmin(admin.ModelAdmin):
    list_display = ("owner", "document_type", "created_at")
    list_filter = ("document_type",)
    search_fields = ("owner__name",)

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver


MAX_OWNER_DOCUMENT_IMAGE_SIZE = 5 * 1024 * 1024


def validate_owner_document_image_size(image):
    if image.size > MAX_OWNER_DOCUMENT_IMAGE_SIZE:
        raise ValidationError("Each document image must be 5 MB or smaller.")


class Owner(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    class Status(models.TextChoices):
        BOUGHT = "bought", "Bought"
        SOLD = "sold", "Sold"

    make = models.CharField("Vehicle name", max_length=80)
    model = models.CharField("Vehicle model", max_length=80)
    year = models.PositiveSmallIntegerField("Vehicle year")
    registration_number = models.CharField("Registration number", max_length=24, unique=True)
    vehicle_number = models.CharField("Vehicle number", max_length=32, blank=True)
    status = models.CharField("Type", max_length=8, choices=Status.choices, default=Status.BOUGHT)
    owner = models.ForeignKey(
        Owner, on_delete=models.SET_NULL, related_name="vehicles", null=True, blank=True
    )
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    purchase_date = models.DateField(null=True, blank=True)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sale_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-purchase_date", "make", "model"]

    def __str__(self):
        return f"{self.year} {self.make} {self.model} ({self.registration_number})"


class VehicleDocument(models.Model):
    class DocumentType(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        INSURANCE = "insurance", "Insurance"
        INSPECTION = "inspection", "Inspection"
        TITLE = "title", "Title"
        OTHER = "other", "Other"

    name = models.CharField(max_length=120)
    document_type = models.CharField(max_length=16, choices=DocumentType.choices)
    document_number = models.CharField(max_length=80, blank=True)
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.SET_NULL, related_name="documents", null=True, blank=True
    )
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class OwnerDocument(models.Model):
    class DocumentType(models.TextChoices):
        NATIONAL_ID = "national_id", "National ID"
        DRIVER_LICENSE = "driver_license", "Driver license"
        PASSPORT = "passport", "Passport"
        PROOF_OF_ADDRESS = "proof_of_address", "Proof of address"
        OTHER = "other", "Other"

    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=24, choices=DocumentType.choices)
    front_side = models.ImageField(
        upload_to="owner_documents/%Y/%m/",
        blank=True,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
            validate_owner_document_image_size,
        ],
    )
    back_side = models.ImageField(
        upload_to="owner_documents/%Y/%m/",
        blank=True,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
            validate_owner_document_image_size,
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["document_type", "created_at"]

    def __str__(self):
        return f"{self.owner}: {self.get_document_type_display()}"

    def save(self, *args, **kwargs):
        previous_files = {}
        if self.pk:
            previous = type(self).objects.filter(pk=self.pk).only("front_side", "back_side").first()
            if previous:
                previous_files = {
                    "front_side": previous.front_side.name,
                    "back_side": previous.back_side.name,
                }

        super().save(*args, **kwargs)

        for field_name, previous_name in previous_files.items():
            current_file = getattr(self, field_name)
            if previous_name and previous_name != current_file.name:
                current_file.storage.delete(previous_name)


@receiver(post_delete, sender=OwnerDocument)
def delete_owner_document_images(sender, instance, **kwargs):
    for field_name in ("front_side", "back_side"):
        uploaded_image = getattr(instance, field_name)
        if uploaded_image:
            uploaded_image.delete(save=False)

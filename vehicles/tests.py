from datetime import date
from io import BytesIO
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from .models import Owner, OwnerDocument, Vehicle, VehicleDocument


def uploaded_png(name):
    image_data = BytesIO()
    Image.new("RGB", (1, 1), color="white").save(image_data, format="PNG")
    return SimpleUploadedFile(name, image_data.getvalue(), content_type="image/png")


class VehicleManagementTests(TestCase):
    def test_dashboard_and_bought_vehicle_crud(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        response = self.client.post(reverse("car-add"), {
            "make": "Volvo",
            "vehicle_number": "VOL-001",
            "model": "XC60",
            "year": "2022",
            "registration_number": "DEMO-001",
            "status": Vehicle.Status.BOUGHT,
            "purchase_price": "24000.00",
            "purchase_date": "2025-01-10",
        })
        vehicle = Vehicle.objects.get(registration_number="DEMO-001")
        self.assertRedirects(response, reverse("cars", kwargs={"status": "bought"}))
        self.assertContains(self.client.get(reverse("cars", kwargs={"status": "bought"})), "Volvo XC60")

        response = self.client.post(reverse("car-edit", args=[vehicle.pk]), {
            "make": "Volvo",
            "model": "XC60",
            "year": "2022",
            "registration_number": "DEMO-001",
            "vehicle_number": "VOL-001",
            "status": Vehicle.Status.SOLD,
            "purchase_price": "24000.00",
            "purchase_date": "2025-01-10",
            "sale_price": "27500.00",
            "sale_date": "2025-02-10",
        })
        vehicle.refresh_from_db()
        self.assertRedirects(response, reverse("cars", kwargs={"status": "sold"}))
        self.assertEqual(vehicle.status, Vehicle.Status.SOLD)
        self.assertEqual(vehicle.vehicle_number, "VOL-001")
        self.assertEqual(vehicle.purchase_price, 24000)
        self.assertEqual(vehicle.purchase_date, date(2025, 1, 10))
        self.assertContains(
            self.client.get(reverse("sales-report")),
            "$27500.00",
        )

        response = self.client.post(reverse("car-edit", args=[vehicle.pk]), {
            "make": "Volvo",
            "vehicle_number": "VOL-001",
            "model": "XC60",
            "year": "2022",
            "registration_number": "DEMO-001",
            "status": Vehicle.Status.BOUGHT,
            "purchase_price": "24000.00",
            "purchase_date": "2025-01-10",
        })
        vehicle.refresh_from_db()
        self.assertRedirects(response, reverse("cars", kwargs={"status": "bought"}))
        self.assertEqual(vehicle.sale_price, 27500)
        self.assertEqual(vehicle.sale_date, date(2025, 2, 10))

        response = self.client.post(reverse("car-delete", args=[vehicle.pk]))
        self.assertRedirects(response, reverse("cars", kwargs={"status": "bought"}))
        self.assertFalse(Vehicle.objects.filter(pk=vehicle.pk).exists())

    def test_owner_and_document_crud(self):
        owner_response = self.client.post(reverse("owner-add"), {
            "name": "Alex Morgan",
            "email": "alex@example.test",
            "phone": "555-0100",
            "address": "10 Main Street",
            "documents-TOTAL_FORMS": "1",
            "documents-INITIAL_FORMS": "0",
            "documents-MIN_NUM_FORMS": "0",
            "documents-MAX_NUM_FORMS": "1000",
        })
        owner = Owner.objects.get(name="Alex Morgan")
        self.assertRedirects(owner_response, reverse("owners"))
        self.assertContains(self.client.get(reverse("owners")), "alex@example.test")

        vehicle = Vehicle.objects.create(
            make="Honda", model="Civic", year=2021, registration_number="DEMO-002",
            purchase_price="18000.00", purchase_date=date(2025, 1, 1), owner=owner,
        )
        document_response = self.client.post(reverse("document-add"), {
            "name": "Annual insurance",
            "document_type": VehicleDocument.DocumentType.INSURANCE,
            "document_number": "POL-100",
            "vehicle": vehicle.pk,
            "issue_date": "2025-01-01",
            "expiry_date": "2026-01-01",
            "notes": "",
        })
        document = VehicleDocument.objects.get(document_number="POL-100")
        self.assertRedirects(document_response, reverse("documents"))
        self.assertContains(self.client.get(reverse("documents")), "Annual insurance")

        self.client.post(reverse("document-delete", args=[document.pk]))
        self.client.post(reverse("owner-delete", args=[owner.pk]))
        self.assertFalse(VehicleDocument.objects.filter(pk=document.pk).exists())
        self.assertFalse(Owner.objects.filter(pk=owner.pk).exists())
        vehicle.refresh_from_db()
        self.assertIsNone(vehicle.owner_id)

    def test_owner_form_uploads_front_and_back_document_images(self):
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(reverse("owner-add"), {
                "name": "Jamie Lee",
                "email": "jamie@example.test",
                "phone": "555-0101",
                "address": "20 Oak Street",
                "documents-TOTAL_FORMS": "1",
                "documents-INITIAL_FORMS": "0",
                "documents-MIN_NUM_FORMS": "0",
                "documents-MAX_NUM_FORMS": "1000",
                "documents-0-document_type": OwnerDocument.DocumentType.DRIVER_LICENSE,
                "documents-0-front_side": uploaded_png("front.png"),
                "documents-0-back_side": uploaded_png("back.png"),
            })

            self.assertRedirects(response, reverse("owners"))
            owner = Owner.objects.get(name="Jamie Lee")
            document = owner.documents.get()
            self.assertEqual(document.document_type, OwnerDocument.DocumentType.DRIVER_LICENSE)
            self.assertTrue(document.front_side.storage.exists(document.front_side.name))
            self.assertTrue(document.back_side.storage.exists(document.back_side.name))
            Vehicle.objects.create(
                make="Toyota",
                model="RAV4",
                year=2024,
                registration_number="JAMIE-001",
                vehicle_number="JAMIE-01",
                purchase_price="28000.00",
                purchase_date=date(2025, 1, 10),
                owner=owner,
            )
            response = self.client.get(reverse("documents"))
            self.assertContains(response, "Jamie Lee")
            self.assertContains(response, "JAMIE-01")
            self.assertContains(response, "Driver license")
            self.assertNotContains(response, "No documents added yet")

            original_front = document.front_side.name

            document.front_side = uploaded_png("replacement.png")
            document.save()
            self.assertFalse(document.front_side.storage.exists(original_front))

            front_name = document.front_side.name
            back_name = document.back_side.name
            owner.delete()
            self.assertFalse(document.front_side.storage.exists(front_name))
            self.assertFalse(document.back_side.storage.exists(back_name))

    def test_owner_document_requires_both_sides(self):
        response = self.client.post(reverse("owner-add"), {
            "name": "Taylor Kim",
            "email": "",
            "phone": "",
            "address": "",
            "documents-TOTAL_FORMS": "1",
            "documents-INITIAL_FORMS": "0",
            "documents-MIN_NUM_FORMS": "0",
            "documents-MAX_NUM_FORMS": "1000",
            "documents-0-document_type": OwnerDocument.DocumentType.PASSPORT,
            "documents-0-front_side": uploaded_png("front.png"),
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Owner.objects.filter(name="Taylor Kim").exists())
        self.assertContains(response, "Complete all document fields.")

    def test_owner_document_rejects_unsupported_file_formats(self):
        response = self.client.post(reverse("owner-add"), {
            "name": "Morgan Davis",
            "email": "",
            "phone": "",
            "address": "",
            "documents-TOTAL_FORMS": "1",
            "documents-INITIAL_FORMS": "0",
            "documents-MIN_NUM_FORMS": "0",
            "documents-MAX_NUM_FORMS": "1000",
            "documents-0-document_type": OwnerDocument.DocumentType.PASSPORT,
            "documents-0-front_side": SimpleUploadedFile(
                "front.pdf", b"not an image", content_type="application/pdf"
            ),
            "documents-0-back_side": uploaded_png("back.png"),
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Owner.objects.filter(name="Morgan Davis").exists())

    def test_sales_report_filters_by_sale_date(self):
        Vehicle.objects.create(
            make="Toyota", model="Corolla", year=2020, registration_number="DEMO-003",
            status=Vehicle.Status.SOLD, purchase_price="12000.00",
            purchase_date=date(2024, 1, 1), sale_price="14000.00",
            sale_date=date(2025, 4, 15),
        )
        Vehicle.objects.create(
            make="Mazda", model="3", year=2021, registration_number="DEMO-004",
            status=Vehicle.Status.SOLD, purchase_price="15000.00",
            purchase_date=date(2024, 2, 1), sale_price="16500.00",
            sale_date=date(2025, 6, 15),
        )
        response = self.client.get(reverse("sales-report"), {"start": "2025-04-01", "end": "2025-04-30"})
        self.assertContains(response, "Toyota Corolla")
        self.assertNotContains(response, "Mazda 3")
        self.assertContains(response, "$14000.00")

    def test_vehicle_form_shows_required_fields_for_selected_type(self):
        from .forms import VehicleForm

        bought_form = VehicleForm()
        self.assertTrue(bought_form.fields["purchase_date"].required)
        self.assertTrue(bought_form.fields["purchase_price"].required)
        self.assertTrue(bought_form.fields["sale_date"].disabled)

        sold_form = VehicleForm(data={"status": Vehicle.Status.SOLD})
        self.assertFalse(sold_form.fields["purchase_date"].required)
        self.assertTrue(sold_form.fields["purchase_date"].disabled)
        self.assertTrue(sold_form.fields["sale_date"].required)
        self.assertTrue(sold_form.fields["sale_price"].required)

    def test_sold_vehicle_can_be_created_without_purchase_fields(self):
        response = self.client.post(reverse("car-add"), {
            "make": "Nissan",
            "vehicle_number": "NIS-005",
            "model": "Leaf",
            "year": "2023",
            "registration_number": "DEMO-005",
            "status": Vehicle.Status.SOLD,
            "sale_price": "21000.00",
            "sale_date": "2025-03-01",
        })
        vehicle = Vehicle.objects.get(registration_number="DEMO-005")
        self.assertRedirects(response, reverse("cars", kwargs={"status": "sold"}))
        self.assertIsNone(vehicle.purchase_date)
        self.assertIsNone(vehicle.purchase_price)

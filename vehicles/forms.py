from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import Owner, OwnerDocument, Vehicle, VehicleDocument


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control"


class VehicleForm(StyledModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound:
            status = self.data.get("status", self.instance.status)
        else:
            status = self.initial.get("status", self.instance.status)

        for field_name in ("purchase_date", "purchase_price"):
            self.fields[field_name].required = status == Vehicle.Status.BOUGHT
            self.fields[field_name].disabled = status != Vehicle.Status.BOUGHT
        for field_name in ("sale_date", "sale_price"):
            self.fields[field_name].required = status == Vehicle.Status.SOLD
            self.fields[field_name].disabled = status != Vehicle.Status.SOLD

    class Meta:
        model = Vehicle
        fields = [
            "make", "vehicle_number", "registration_number", "model", "owner", "year",
            "status", "purchase_date", "sale_date", "purchase_price", "sale_price",
        ]
        widgets = {
            "purchase_date": forms.DateInput(attrs={"type": "date"}),
            "sale_date": forms.DateInput(attrs={"type": "date"}),
            "purchase_price": forms.NumberInput(attrs={"step": "0.01"}),
            "sale_price": forms.NumberInput(attrs={"step": "0.01"}),
        }


class OwnerForm(StyledModelForm):
    class Meta:
        model = Owner
        fields = ["name", "email", "phone", "address"]


class OwnerDocumentForm(StyledModelForm):
    class Meta:
        model = OwnerDocument
        fields = ["document_type", "front_side", "back_side"]
        widgets = {
            "front_side": forms.FileInput(
                attrs={"accept": "image/jpeg,image/png,image/webp"}
            ),
            "back_side": forms.FileInput(
                attrs={"accept": "image/jpeg,image/png,image/webp"}
            ),
        }


class OwnerDocumentInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                continue
            if not any(
                form.cleaned_data.get(field)
                for field in ("document_type", "front_side", "back_side")
            ):
                continue
            for field in ("document_type", "front_side", "back_side"):
                if not form.cleaned_data.get(field):
                    form.add_error(field, ValidationError("Complete all document fields."))


OwnerDocumentFormSet = inlineformset_factory(
    Owner,
    OwnerDocument,
    form=OwnerDocumentForm,
    formset=OwnerDocumentInlineFormSet,
    extra=1,
    can_delete=True,
)


class VehicleDocumentForm(StyledModelForm):
    class Meta:
        model = VehicleDocument
        fields = [
            "name", "document_type", "document_number", "vehicle",
            "issue_date", "expiry_date", "notes",
        ]
        widgets = {
            "issue_date": forms.DateInput(attrs={"type": "date"}),
            "expiry_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

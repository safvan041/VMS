from django.contrib import messages
from django.db.models import Sum
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from .forms import OwnerDocumentFormSet, OwnerForm, VehicleDocumentForm, VehicleForm
from .models import Owner, OwnerDocument, Vehicle, VehicleDocument


class DashboardView(TemplateView):
    template_name = "vehicles/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sold = Vehicle.objects.filter(status=Vehicle.Status.SOLD)
        context.update({
            "bought_count": Vehicle.objects.filter(status=Vehicle.Status.BOUGHT).count(),
            "sold_count": sold.count(),
            "owner_count": Owner.objects.count(),
            "document_count": VehicleDocument.objects.count() + OwnerDocument.objects.count(),
            "sales_total": sold.aggregate(total=Sum("sale_price"))["total"] or 0,
            "recent_vehicles": Vehicle.objects.select_related("owner")[:5],
        })
        return context


class VehicleListView(ListView):
    model = Vehicle
    template_name = "vehicles/vehicle_list.html"
    context_object_name = "vehicles"

    def dispatch(self, request, *args, **kwargs):
        self.status = kwargs["status"]
        if self.status not in Vehicle.Status.values:
            raise Http404("Unknown vehicle status")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return Vehicle.objects.filter(status=self.status).select_related("owner")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status"] = self.status
        context["page_title"] = "Bought cars" if self.status == Vehicle.Status.BOUGHT else "Sold cars"
        return context


class VehicleFormMixin:
    model = Vehicle
    form_class = VehicleForm
    template_name = "vehicles/form.html"

    def get_success_url(self):
        messages.success(self.request, "Vehicle saved successfully.")
        return reverse("cars", kwargs={"status": self.object.status})


class VehicleCreateView(VehicleFormMixin, CreateView):
    extra_context = {"page_title": "Add vehicle", "cancel_url": "/cars/bought/"}


class VehicleUpdateView(VehicleFormMixin, UpdateView):
    extra_context = {"page_title": "Edit vehicle"}


class VehicleDeleteView(DeleteView):
    model = Vehicle
    template_name = "vehicles/confirm_delete.html"

    def get_success_url(self):
        status = self.object.status
        messages.success(self.request, "Vehicle deleted.")
        return reverse("cars", kwargs={"status": status})


class OwnerListView(ListView):
    model = Owner
    template_name = "vehicles/owner_list.html"
    context_object_name = "owners"


class OwnerFormMixin:
    model = Owner
    form_class = OwnerForm
    template_name = "vehicles/form.html"
    success_url = "/owners/"

    def get_document_formset(self):
        if not hasattr(self, "_document_formset"):
            kwargs = {
                "instance": self.object,
                "prefix": "documents",
            }
            if self.request.method == "POST":
                kwargs.update({"data": self.request.POST, "files": self.request.FILES})
            self._document_formset = OwnerDocumentFormSet(**kwargs)
        return self._document_formset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["document_formset"] = self.get_document_formset()
        return context

    def form_valid(self, form):
        document_formset = self.get_document_formset()
        if not document_formset.is_valid():
            return self.form_invalid(form)

        self.object = form.save()
        document_formset.instance = self.object
        document_formset.save()
        messages.success(self.request, "Owner saved successfully.")
        return HttpResponseRedirect(self.get_success_url())


class OwnerCreateView(OwnerFormMixin, CreateView):
    extra_context = {"page_title": "Add owner", "cancel_url": "/owners/"}


class OwnerUpdateView(OwnerFormMixin, UpdateView):
    extra_context = {"page_title": "Edit owner", "cancel_url": "/owners/"}


class OwnerDeleteView(DeleteView):
    model = Owner
    template_name = "vehicles/confirm_delete.html"
    success_url = "/owners/"

    def form_valid(self, form):
        messages.success(self.request, "Owner deleted.")
        return super().form_valid(form)


class DocumentListView(ListView):
    model = VehicleDocument
    template_name = "vehicles/document_list.html"
    context_object_name = "documents"
    queryset = VehicleDocument.objects.select_related("vehicle")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["owner_documents"] = OwnerDocument.objects.select_related(
            "owner"
        ).prefetch_related("owner__vehicles")
        return context


class DocumentFormMixin:
    model = VehicleDocument
    form_class = VehicleDocumentForm
    template_name = "vehicles/form.html"
    success_url = "/documents/"

    def form_valid(self, form):
        messages.success(self.request, "Document saved successfully.")
        return super().form_valid(form)


class DocumentCreateView(DocumentFormMixin, CreateView):
    extra_context = {"page_title": "Add document", "cancel_url": "/documents/"}


class DocumentUpdateView(DocumentFormMixin, UpdateView):
    extra_context = {"page_title": "Edit document", "cancel_url": "/documents/"}


class DocumentDeleteView(DeleteView):
    model = VehicleDocument
    template_name = "vehicles/confirm_delete.html"
    success_url = "/documents/"

    def form_valid(self, form):
        messages.success(self.request, "Document deleted.")
        return super().form_valid(form)


class SalesReportView(ListView):
    model = Vehicle
    template_name = "vehicles/sales_report.html"
    context_object_name = "vehicles"

    def get_queryset(self):
        queryset = Vehicle.objects.filter(status=Vehicle.Status.SOLD).select_related("owner")
        start = parse_date(self.request.GET.get("start", ""))
        end = parse_date(self.request.GET.get("end", ""))
        if start:
            queryset = queryset.filter(sale_date__gte=start)
        if end:
            queryset = queryset.filter(sale_date__lte=end)
        return queryset.order_by("-sale_date", "make", "model")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sales_total"] = sum((vehicle.sale_price or 0 for vehicle in context["vehicles"]), 0)
        context["start"] = self.request.GET.get("start", "")
        context["end"] = self.request.GET.get("end", "")
        return context

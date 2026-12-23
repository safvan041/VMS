from django.urls import path

from . import views


urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("cars/add/", views.VehicleCreateView.as_view(), name="car-add"),
    path("cars/<int:pk>/edit/", views.VehicleUpdateView.as_view(), name="car-edit"),
    path("cars/<int:pk>/delete/", views.VehicleDeleteView.as_view(), name="car-delete"),
    path("cars/<str:status>/", views.VehicleListView.as_view(), name="cars"),
    path("owners/", views.OwnerListView.as_view(), name="owners"),
    path("owners/add/", views.OwnerCreateView.as_view(), name="owner-add"),
    path("owners/<int:pk>/edit/", views.OwnerUpdateView.as_view(), name="owner-edit"),
    path("owners/<int:pk>/delete/", views.OwnerDeleteView.as_view(), name="owner-delete"),
    path("documents/", views.DocumentListView.as_view(), name="documents"),
    path("documents/add/", views.DocumentCreateView.as_view(), name="document-add"),
    path("documents/<int:pk>/edit/", views.DocumentUpdateView.as_view(), name="document-edit"),
    path("documents/<int:pk>/delete/", views.DocumentDeleteView.as_view(), name="document-delete"),
    path("reports/sales/", views.SalesReportView.as_view(), name="sales-report"),
]

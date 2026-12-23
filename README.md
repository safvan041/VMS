# Fleetdesk — vehicle management demo

A small Django application for managing vehicle inventory, owners, vehicle-document records, and sales. The app is intended as a local CRUD demonstration; it does not require a third-party service.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Use **Bought cars** or **Sold cars** to add and manage vehicles. Set a vehicle's status to **Sold** and add its sale price and date for it to appear in the sales report. Owner and document records can be created, edited, and deleted from their respective pages.

Owner forms also support document uploads. Add a document type and upload both sides as JPG, PNG, or WebP images (maximum 5 MB each). Files are stored locally under `media/owner_documents/`.

The built-in Django admin is available at `/admin/` after creating a superuser with `python manage.py createsuperuser`.

This demo defaults to SQLite and development settings. Before deployment, set a unique `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=0`, configure `DJANGO_ALLOWED_HOSTS`, and use production-grade deployment settings and database backups.
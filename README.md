# Tender Management System

Tender Management System is a full-stack Django + React application for:

- Tender document ingestion and AI-assisted metadata extraction
- Multi-stage tender workflow execution with role/group-based access
- Dynamic stage forms with shared-field support
- Local document storage and retrieval APIs
- Real-time processing updates using SSE + Redis

This repo contains backend services, frontend SPA, and internal support/admin utilities.

## Table of Contents

- [What Is In This Repo](#what-is-in-this-repo)
- [Core Flows](#core-flows)
- [Tech Stack](#tech-stack)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Environment Configuration](#environment-configuration)
- [Local Development Setup](#local-development-setup)
- [Docker Setup](#docker-setup)
- [API Overview](#api-overview)
- [Data Model Summary](#data-model-summary)
- [Document Storage Design](#document-storage-design)
- [Management Commands and Utility Scripts](#management-commands-and-utility-scripts)
- [Frontend Routes](#frontend-routes)
- [Troubleshooting](#troubleshooting)
- [Security Notes](#security-notes)

## What Is In This Repo

Backend Django project: `aluabot`

Main apps:

- `document_data_bot`: ingestion, extraction pipeline, SSE progress stream, tender schema APIs, mindmap generation
- `tender_management_system`: workflow tenders, stage actions, shared fields, deadlines, notifications
- `internal_services`: config management, notifications, local document upload/get/delete APIs
- `accounts`: login/logout/profile/password-reset flow and permission checks
- `frontend`: React + Vite SPA mounted by Django under `/frontend/`

Top-level URL mounts (from `aluabot/urls.py`):

- `/document_data_bot/`
- `/tender_management_system/`
- `/internal_services/`
- `/frontend/`
- `/auth/`
- `/admin/`

## Core Flows

### 1) Upload Document -> Extract -> Save Tender Schema

Endpoint: `POST /document_data_bot/tenders/` (multipart with `file`)

1. Backend validates upload (`pdf/doc/docx/txt/zip`, max 50 MB).
1. File is written to a temporary path.
1. Background job starts (`process_tender_async`) and returns `202` + `job_id` immediately.
1. Pipeline extracts text (Docling remote -> Docling local -> extractor fallback).
1. LLM extracts tender fields and saves/updates `TenderSchema`.
1. Uploaded docs are persisted to local storage via `internal_services.view.document_upload.upload_document_helper`.
1. Saved file references are stored in `TenderSchema.pdf_path`.
1. Progress is streamed via SSE at `GET /document_data_bot/tenders/progress_stream/?job_id=<id>`.

ZIP behavior:

- ZIP extraction allows `.pdf`, `.doc`, `.docx`, `.txt`, `.xls`, `.xlsx`, `.xlsm` to be extracted and saved.
- Only text-compatible files (`.pdf`, `.doc`, `.docx`, `.txt`) are sent for text extraction/LLM.
- Spreadsheet files are still saved into `pdf_path` document list.

### 2) Tender Workflow Lifecycle

Endpoint base: `/tender_management_system/tenders/`

1. Workflow tender (`Tender`) is created referencing existing `TenderSchema`.
1. Stage metadata and stage data are initialized from config tables.
1. Users update stages through `update_stage` action.
1. Role/group checks and stage lock checks are enforced.
1. Actions such as `save`, `submit`, `reject`, `send_back`, field add/delete, shared-field actions are applied.
1. Notification events are triggered through `internal_services.notifications`.

### 3) Tender Detail Document Display

Endpoint: `GET /document_data_bot/tenders/{tender_id}/`

- Response includes `pdf_path` and a normalized alias `documents`.
- Frontend `TenderDetail` uses `documents` (fallback `pdf_path`) and opens file URLs directly from DB values.
- File URLs are served by:
  - `/internal_services/get_documents_from_local/<app>/<field>/<key>/<encoded_name>/`

## Tech Stack

Backend:

- Python 3.11+
- Django + Django REST Framework
- PostgreSQL
- Redis (SSE progress pub/sub)
- LangChain + Ollama / Groq integrations
- Docling, PyMuPDF, pdfplumber, pytesseract, python-docx

Frontend:

- React 19 + Vite
- React Router
- React Query
- Tailwind + Radix UI

Infra / Utilities:

- Docker / Docker Compose
- WhiteNoise static serving

## Repository Structure

```text
.
|-- aluabot/                    # Django project config (settings, urls)
|-- accounts/                   # auth/profile/password reset logic
|-- document_data_bot/          # AI extraction + tender schema APIs + SSE
|-- tender_management_system/   # workflow and stage actions
|-- internal_services/          # config, notifications, local file services
|-- frontend/                   # React SPA (Vite)
|-- templates/                  # Django templates
|-- media/                      # runtime media files
|-- output/                     # exported mindmaps/dbjson artifacts
|-- manage.py
|-- requirements.txt
|-- docker-compose.yml
`-- dockerfile
```

## Prerequisites

Recommended:

- Python `3.11+`
- Node.js `20+`
- PostgreSQL `14+`
- Redis `6+`

System packages commonly required by extraction:

- `tesseract-ocr`
- `poppler-utils`

Optional integrations:

- Ollama runtime (if using local/remote Ollama model endpoints)
- Docling remote service (`DOCLING_REMOTE_URL`)
- Azure app ID for Graph mail integrations

## Environment Configuration

Create `.env` in project root.

Important: this project currently reads several values as JSON strings (`ALLOWED_HOSTS`, `INSTALLED_APPS`, `MIDDLEWARE`, etc.). Keep them valid JSON arrays.

### Required core variables

```env
ENVIORNMENT=local
DEBUG=True
SECRET_KEY=replace-me

ALLOWED_HOSTS=["127.0.0.1","localhost"]
INSTALLED_APPS=["django.contrib.admin","django.contrib.auth","django.contrib.contenttypes","django.contrib.sessions","django.contrib.messages","django.contrib.staticfiles","django_crontab","corsheaders","rest_framework","rest_framework.authtoken","django_filters","accounts.apps.AccountsConfig","frontend.apps.FrontendConfig","document_data_bot.apps.DocumentDataBotConfig","tender_management_system.apps.TenderManagementSystemConfig","internal_services.apps.InternalServicesConfig"]
MIDDLEWARE=["django.middleware.security.SecurityMiddleware","whitenoise.middleware.WhiteNoiseMiddleware","corsheaders.middleware.CorsMiddleware","django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware","django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware","django.contrib.messages.middleware.MessageMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware"]

DATABASE_ENGINE=django.db.backends.postgresql
DATABASE_NAME=tender_bot_db
DATABASE_USER=postgres
DATABASE_PASS=postgres
DATABASE_HOST=127.0.0.1
DATABASE_PORT=5432

SESSION_COOKIE_AGE=36000
REDIS_URL=redis://127.0.0.1:6379/0

INTERNAL_DOCUMENTS_ROOT=D:/tender-documents

CSRF_COOKIE_DOMAIN=127.0.0.1
CSRF_COOKIE_SECURE=False
SESSION_COOKIE_DOMAIN=127.0.0.1
SESSION_COOKIE_SECURE=False
INTERNAL_IPS=["127.0.0.1","localhost"]
CORS_ALLOWED_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]
CSRF_TRUSTED_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]

ALUA_BOT_USERNAME=alua_bot
OLLAMA_MODEL_NAME=qwen3.5:cloud
EMBEDDINGS_MODEL_NAME=nomic-embed-text
DOCLING_REMOTE_URL=http://127.0.0.1:8081

AWS_ACCESS_KEY_ID=optional
AWS_SECRET_ACCESS_KEY=optional
AZURE_APP_ID=optional
MAX_FILE_UPLOAD_SIZE_MB=10
```

### Frontend env (`frontend/.env`)

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/
```

## Local Development Setup

### 1) Backend setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
```

Bootstrap groups/config rows (recommended first time):

```bash
python add_admin_support.py setup_all
```

Run backend:

```bash
python manage.py runserver 0.0.0.0:8000
```

### 2) Redis

Run Redis and verify `REDIS_URL` points to it.

### 3) Frontend dev server

```bash
cd frontend
npm install
npm run dev
```

Open app:

- `http://127.0.0.1:8000/frontend/` (Django-mounted route)
- `http://localhost:5173` (Vite dev server)

Note: `/frontend/` is protected by Django login (`@login_required` in `frontend/views.py`).

### 4) Production frontend build

```bash
cd frontend
npm run build
```

Then Django serves generated assets from `frontend/dist`.

## Docker Setup

```bash
docker compose up --build
```

Current compose behavior:

- Runs only `web` service (Django)
- Uses env from `.env.docker`
- Expects PostgreSQL running outside container (`DATABASE_HOST=host.docker.internal` by default)

## API Overview

### `document_data_bot`

Base: `/document_data_bot/tenders/`

- `GET /` list tenders (search/filter/sort/pagination)
- `POST /` create by file upload (async) or save JSON payload directly
- `GET /{tender_id}/` detail (includes `documents` list from `pdf_path`)
- `PATCH /{tender_id}/` update schema
- `DELETE /{tender_id}/` delete schema
- `GET /progress_stream/?job_id=<uuid>` SSE progress events
- `POST /{tender_id}/generate_mindmap/`
- `GET /{tender_id}/preview_pdf/`
- `GET /stats/`
- `POST /export_excel/`

### `tender_management_system`

Base: `/tender_management_system/tenders/`

- CRUD for workflow tender
- `PATCH /{id}/update_stage/` (save/submit/reject/send_back/add/delete field/shared field)
- `PATCH /{id}/update_form_metadata/`
- `GET /{id}/active_stages/`

Shared fields base: `/tender_management_system/shared-fields/`

- CRUD
- `POST /{id}/add_field/`
- `DELETE /{id}/delete_field/`
- `PATCH /{id}/save_data/`

### `accounts` (`/auth/`)

- `GET|PUT /profile/`
- `POST /profile/avatar/`
- `GET /check-auth/`
- `GET /check-auth-permission/?permissions=a,b`
- `GET|POST /login/` (template/form login flow)
- `GET|POST /logout_view/`
- `GET|POST /set-password/<uidb64>/<token>/`
- `GET|POST /change-password/`

### `internal_services`

- Config/version endpoints under `/internal_services/config/...`
- Notifications: `GET|POST /internal_services/notifications/`
- Local document endpoints:
  - `POST /internal_services/upload_documents_to_local/<app>/<field>/<key>/`
  - `GET /internal_services/get_documents_from_local/<app>/<field>/<key>/<filename>/`
  - `DELETE /internal_services/delete_documents_from_local/<app>/<field>/<key>/<filename>/`

## Data Model Summary

- `document_data_bot.TenderSchema`
  - extracted tender metadata
  - `md_text` (cleaned extracted text)
  - `mindmap_json`
  - `pdf_path` (JSON list of saved document descriptors)
- `document_data_bot.TenderChangeLog`
  - field-level change diffs on updates/re-uploads
- `tender_management_system.Tender`
  - workflow state, stage data, deadlines, status
- `tender_management_system.SharedField`
  - reusable dynamic field blocks
- `accounts.Profile`
  - avatar, bio, force password reset
- `internal_services.*_config` + `UserNotifications`

## Document Storage Design

Local storage helper: `internal_services/view/document_upload.py`

Storage root:

- `INTERNAL_DOCUMENTS_ROOT` from settings, else fallback to `MEDIA_ROOT/documents`

Saved path format:

- `<root>/<app_name>/<normalized_field_name>/<key>/<encoded_filename>`

DB representation (`TenderSchema.pdf_path` item):

```json
{
  "document_name": "file.pdf",
  "document_encoded_name": "user_20260225120000_uuid--file.pdf",
  "document_url": "/internal_services/get_documents_from_local/document_data_bot/tender_files/TNDR-1001/user_20260225120000_uuid--file.pdf"
}
```

Tender detail API maps `pdf_path` to `documents` for frontend consumption.

## Management Commands and Utility Scripts

### Django management commands

```bash
python manage.py process_tender <file_path> --mode schema
python manage.py process_tender <file_path> --mode mindmap --tender-id TNDR-1001
python manage.py process_documents <file_or_folder_path> --recursive
python manage.py fetch_tender_json TNDR-1001
```

Note: `clear_tender_data` command references legacy models and is not aligned with current models.

### Utility scripts

```bash
python add_admin_support.py setup_all
python db_list_tables.py
python db_describe_table.py <table_name>
python drop_table.py
python drop_all_tables.py
```

`drop_table.py` and `drop_all_tables.py` are destructive.

## Frontend Routes

Base: `/frontend/`

Key routes:

- `/frontend/`
- `/frontend/profile`
- `/frontend/tender/create-tender`
- `/frontend/tender/tender-list`
- `/frontend/tender/tender-detail/:id`
- `/frontend/tender/tender-fill/:id`
- `/frontend/tender/logbook`
- `/frontend/tender/data-table`
- `/frontend/tender/mindmap/:id`

## Troubleshooting

### SSE progress not updating

- Ensure Redis is running
- Check `REDIS_URL` value
- Verify SSE endpoint:
  - `/document_data_bot/tenders/progress_stream/?job_id=<id>`

### Files uploaded but missing in tender detail

- Verify save step completed in background job logs
- Check `TenderSchema.pdf_path` for that tender
- Confirm `INTERNAL_DOCUMENTS_ROOT` exists and is writable
- Confirm frontend reads `documents` field from detail response

### Excel files in ZIP not visible in extracted text

Expected behavior:

- `.xls/.xlsx/.xlsm` are stored in `pdf_path` and visible in saved files list
- They are not sent to text extraction/LLM processing

### CORS/CSRF issues in local dev

- Match frontend origin in both `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`
- Ensure cookie domain/secure settings match your host/protocol

### Frontend not loading inside Django

- Check login session (`/frontend/` is protected)
- In debug mode, ensure Vite server is running on `http://localhost:5173`
- In production mode, run `npm run build` in `frontend/`

## Security Notes

- Do not commit `.env` containing real credentials
- Rotate any leaked keys immediately
- Use `DEBUG=False` and strict hosts/origins in production
- Use HTTPS + secure cookie settings in production
- Restrict document storage path permissions

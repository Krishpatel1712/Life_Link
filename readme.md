# LifeLink — Organ Donation Management Platform

LifeLink is an educational web application built with Django. It provides separate portals for donors, patients who need an organ, hospitals, and administrators. The platform brings together organ donation registrations, hospital information, requests, appointments, inventory, and status tracking.

> **Important:** LifeLink is an educational prototype. It is not intended for clinical use, real-world organ allocation, or medical decision-making. The project does not currently include a trained AI/ML model for medical matching; matching and search features use limited application logic.

## Features

- **Public website:** Home, About, Contact, hospital directory, hospital details, and donation information.
- **Donor portal:** Sign up and log in, manage a profile, register an organ donation, view donation status, manage appointments, and receive notifications.
- **Patient portal:** Sign up and log in, manage a profile, submit an organ request, check request status, manage appointments, and receive notifications.
- **Hospital portal:** Dashboard, donor and patient lists, organ inventory management, request and transit status updates, appointments, and reports.
- **Admin panel:** Review hospital registration requests; manage hospitals, doctors, organs, donors, and recipients; and view certificates and contact messages.
- **Additional features:** Donation certificates, order tracking, and hospital information.

## Technology

- Python
- Django 4.2
- SQLite fallback or MySQL, depending on local database availability
- Django templates, views, and URL routing

## Project structure

```text
lifelink/       Django project settings and root URL configuration
userapp/        Public website and shared donation, order, and tracking features
donorapp/       Donor portal
patientapp/     Patient portal
hospitalapp/    Hospital portal
adminapp/       Custom administration panel
media/          Uploaded media files
manage.py       Django command-line utility
db.sqlite3      Local SQLite database
```

## Run locally

Python 3.10 or later is recommended. In PowerShell, run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Django>=4.2,<5.0"
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000/> in your browser. The custom admin panel is available at `/adminapp/`. Django's built-in administration site is available at `/admin/` when configured with a Django superuser.

This repository does not include a `requirements.txt` file. The settings select MySQL when a server is reachable at `localhost:3306`; otherwise, they use the included `db.sqlite3` SQLite database. MySQL use may require installing a compatible Python database driver and configuring the database credentials.

## Current limitations

- There is no trained OCR or AI/ML model in the current application. Model ideas in [PROJECT_IMPROVEMENT_PLAN.md](PROJECT_IMPROVEMENT_PLAN.md) are proposals for future work.
- Organ matching is not clinically validated. Medical decisions must be made independently by qualified healthcare professionals.
- The included development settings enable `DEBUG`. Before deployment, configure the secret key, debug mode, allowed hosts, email credentials, and database settings securely through environment variables.
- The SQLite database may contain local development or sample data.

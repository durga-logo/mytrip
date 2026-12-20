# MY TRIP — Travel & Tourism Management System

A full-stack **Travel & Tourism Management System** built with **Python**, **Django 6**, **SQLite**, and **Bootstrap 5**. Plan itineraries, compare flight and hotel prices, explore curated vacation/business packages, chat with a live rule-based travel assistant, and manage bookings in real time across User and Admin dashboards — with **zero paid third-party APIs** or external database setup.

## Features

- **User & Admin Authentication:** Role-based login (`is_staff` / `is_superuser`), registration, logout, profile management, CSRF protection, and `@login_required` / `@staff_required` access guards.
- **Flights Module:** Search and filter by origin, destination, departure date, and airline; sort by price, duration, or departure time; side-by-side price comparison table; **Cheapest** / **Fastest** badges; seat booking with atomic inventory updates.
- **Hotels Module:** Filter by city, price range, and star rating; compare nightly rates; book rooms with check-in/check-out date validation and automatic total cost calculation.
- **Travel Packages:** Curated **Vacation** and **Business** packages with inclusions, duration, pricing, and day-by-day itinerary breakdowns.
- **Itinerary Planner:** Day-by-day trip schedule where logged-in users can add/remove booked or saved flights, hotels, packages, and custom activities, plus a print-friendly view.
- **Floating Interactive Chatbot Widget:** Available on all user-facing pages; queries live SQLite flights, hotels, packages, and the authenticated user's bookings via a CSRF-protected JSON endpoint (`/chatbot/api/message/`).
- **Custom Admin Dashboard & Django Admin:** Real-time KPIs, booking confirm/cancel actions (automatically syncing status and restoring seats/rooms), user directory, and full CRUD for flights, hotels, and packages (including inline daily schedules).

## Demo Credentials

Created automatically by `python manage.py seed_data`:

| Role | Username | Password | Dashboard |
| --- | --- | --- | --- |
| **Admin** | `admin` | `Admin@12345` | `/accounts/admin-dashboard/` & `/admin/` |
| **Demo User** | `demo_user` | `Demo@12345` | `/accounts/dashboard/` |

## Project Structure

```text
├── manage.py
├── requirements.txt
├── voyagehub/          # Django settings, URLs, WSGI/ASGI (SQLite default)
├── core/               # Airlines, Flights, Hotels, TravelPackages, search views & seed_data command
├── accounts/           # Auth, UserProfile, User Dashboard & Custom Admin Dashboard CRUD
├── bookings/           # Bookings, atomic inventory service & day-by-day Itinerary Planner
├── chatbot/            # Rule-based live catalog chatbot engine & JSON API endpoint
├── templates/          # Bootstrap 5 templates & floating chatbot widget
└── static/             # Custom CSS (app.css) & chatbot client JS (chatbot.js)
```

## Quick Setup

### 1. Create & activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Apply migrations & seed sample data
```bash
python manage.py migrate
python manage.py seed_data
```

*(The `seed_data` command is idempotent and prints the demo credentials in your terminal.)*

### 4. Run the development server
```bash
python manage.py runserver
```

Visit [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser.

## Running Automated Tests

```bash
python manage.py test
```

Covers authentication & profile updates, flight/hotel/package search and price sorting, booking creation/cost calculation/cancellation & atomic seat/room restoration, itinerary planner CRUD & ownership isolation, role-based admin access protection, and the chatbot JSON endpoint.

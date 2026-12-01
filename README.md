# Eventora

Eventora is a free-event registration and QR check-in app built for the Intern Activity. This project implements **Level 1 (Core)** using Django 5.2, SQLite, Django templates, React with plain CSS, and the Python qrcode library.

## Run locally

Use Python 3.10 or later and Node.js with npm. From the repository root, run these PowerShell commands.

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
npm.cmd ci
npm.cmd run build
```

Set a unique `DJANGO_SECRET_KEY` in `.env`. Keep `.env` out of Git. Then run:

```powershell
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/. The seed command creates two published events on the current Cebu date. Cebu Dev Meetup 2026 has 30 spots. Cebu Web Workshop already has both spots filled. The command preserves existing demo events and their registrations. To demo again on another date, point `EVENTORA_DB_PATH` in `.env` to a fresh SQLite file and rerun migrate and seed, or update the event dates in Django admin.

The demo staff username is `demo-staff`. The password is `Eventora-demo-2026!` when using the example settings. Django hashes it when creating the account. Staff can open **Staff events** for attendee lists and check-in or use **Create an event** to open the staff event form. Use **Add photo** to attach up to five optional event photos one at a time. From the staff events table, authorized staff can **Edit** an event and remove its photos, **Hide** or **Publish** it, or **Delete** it after confirming. Attendees can swipe through them in event details and on the registration screen. Local uploads are stored in the ignored media/ folder.

## Connect Supabase PostgreSQL

In your Supabase project, open **Connect**, choose **Session pooler**, and copy the connection URI on port 5432. Set **DATABASE_URL** in your local .env to the complete URI with your database password. Percent-encode reserved characters in the password. Leave DATABASE_URL blank to keep using local SQLite.

Eventora connects through Django. For a project dedicated to Eventora, disable the Supabase Data API before creating Django tables so the app database is accessed only through the backend. Django continues to handle accounts and sessions. Event photos remain in local media storage.

From the project directory, install the PostgreSQL driver and set up the database.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_demo
```

Use seed_demo for a demo database. Set a unique DJANGO_SECRET_KEY and demo password before sharing a running instance. Restart Django after setting DATABASE_URL. Migrations create the schema in the selected database. Existing SQLite accounts, events, and tickets stay in the SQLite file unless transferred separately.

See [Supabase connection options](https://supabase.com/docs/guides/database/connecting-to-postgres).

## React screens

Sign in at /staff/login/, register for an event from its details page, or open the staff dashboard at /staff/. The React screens use Django sessions, CSRF-protected forms, and current database records. The dashboard searches the 12 most recent registrations. Use an event's Attendees link to search its full guest list.

Run npm.cmd run dev to rebuild React and CSS while editing the frontend.

| Folder | Files |
| --- | --- |
| frontend/attendee and frontend/staff | React screens for each audience |
| frontend/shared and frontend/css | Shared components and the attendee, staff, and shared stylesheets |
| events/views and events/forms | Django views and forms grouped by audience |
| events/templates/events | Attendee, staff, and shared Django templates |
| events/static/events | Attendee assets and the stylesheet for server-rendered attendee pages |

## Attendee feed

Sign in and scroll through upcoming events. **Bookmark** saves a post to the Bookmarks filter. **Interested** is a reaction that adds one to the event's count. Open the event title or **View details** to see the event description, then choose **Register** to claim a spot.

**My Events** lists registrations made while signed in, with a link to each QR ticket. For an earlier registration made while signed out, sign in and find the ticket using its code and registration email to add it to My Events.

Direct registration and ticket lookup links remain available for the original event workflow.

## Data model and rules

| Model | What it stores |
| --- | --- |
| Event | Title, description, venue, start and end, capacity, and publication status |
| Registration | Attendee contact details, unique QR ticket code, registration status and time, and the staff user and time of check-in |
| Django User | Attendee or staff identity, hashed password, staff flag, and permissions |
| EventPreference | Bookmark and interest settings for an attendee and event |

Django stores timezone-aware instants and displays them in Asia/Manila. Registration normalizes email and the database enforces one registration per event and email, regardless of casing. SQLite uses immediate transactions. PostgreSQL locks the event row before checking registration capacity and the registration row before recording a check-in. Check-in is scoped to the selected event and a new check-in can only happen on the event's Cebu date. Ticket lookup requires both the code and the email before the browser session can display the ticket.

## Acceptance checklist

Run the automated checks with `.venv\Scripts\python.exe manage.py test`.

| Level 1 acceptance check | Result |
| --- | --- |
| Register for the meetup on a phone-sized screen and see a QR ticket | Registration and QR rendering pass in Django tests. Phone-sized browser verification pending. |
| Scan the QR with a phone and compare the code | Pending physical phone scan |
| Refresh, then look up the ticket by code and email | Pass |
| Wrong code or email shows “Ticket not found” without attendee details | Pass |
| Duplicate email for one event is blocked | Pass |
| Bad email and 10-digit mobile show field errors | Pass |
| A full event displays “Full” and disables registration | Pass. Automated test covers a full event and the seed command populated the full workshop. |
| Signed-out visitors are redirected to staff sign-in | Pass |
| Valid code shows green “Checked in” with the attendee name | Pass |
| Repeated code shows yellow “Already checked in” with the original time | Pass |
| Unknown and other-event codes show “Invalid ticket” | Pass |
| Attendee list shows correct registration and check-in totals | Pass |

## Live demo walkthrough

1. Open the event list with the browser's phone viewport enabled. Open Cebu Dev Meetup 2026 and register with a fresh email and a mobile such as `09171234567`.
2. Show the ticket and scan the QR with another phone. Compare the decoded text to the displayed ticket code.
3. In a second browser session, sign in as staff. Choose **Check in** for Cebu Dev Meetup 2026. Paste the decoded code and show the green result.
4. Submit the same code again to show the yellow result and original time. Submit `EVT-000001` to show the red result.
5. Open **Attendees** to show the totals and search by name or ticket code. Open Cebu Web Workshop in the public event list to show that registration is disabled.

## Known limitations

The check-in screen accepts typed codes and scanner input that behaves like a keyboard. The app runs locally and uses the Level 1 scope. Waitlists, cancellations, email, and built-in camera scanning are outside this submission.

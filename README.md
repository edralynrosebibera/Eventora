# Eventora

Eventora is a free-event registration and QR check-in app built for the Intern Activity. This project implements **Level 1 (Core) and Level 2 (Intermediate)** using Django 5.2, SQLite or Supabase PostgreSQL, Django templates, React with plain CSS, and the Python qrcode library.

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

## Attendee registration

Open the public event list to see upcoming events and remaining spots. Select an event to open its details, then choose **Register** or **Find ticket**. Registration and ticket lookup are available without an account.

Keep your ticket code and registration email to retrieve the QR ticket from any device. If an event is full, choose **Join waitlist**. The waitlist entry displays a position and reference code. After staff promote it, **Find ticket** shows the confirmed QR ticket. Attendees can cancel a confirmed ticket or waitlist entry after finding it.

## Staff event operations

Use **Create an event** or **Edit** to manage the schedule, capacity, and publication status. **Close event** removes the event from the public list and stops new registrations. In **Attendees**, use **Promote to confirmed** when a spot opens, **Cancel registration** for a guest who has not checked in, or **Undo check-in** to correct a scan. Use **Export CSV** to download all registrations for that event.

The dashboard shows confirmed guests who have not arrived as no-shows only after the start time. The check-in screen updates its arrival count after each scan.

## Data model and rules

| Model | What it stores |
| --- | --- |
| Event | Title, description, venue, start and end, capacity, and publication status |
| Registration | Attendee contact details, unique QR ticket code, registration status and time, and the staff user and time of check-in |
| Django User | Attendee or staff identity, hashed password, staff flag, and permissions |
| CheckInUndo | Registration, staff user, undo time, and previous check-in time |
| EventPreference | Bookmark and interest settings for an attendee and event |

Django stores timezone-aware instants and displays them in Asia/Manila. Registration normalizes email and the database enforces one active registration per event and email, regardless of casing. Confirmed and checked-in registrations count toward capacity. Cancelled registrations release their seat and permit re-registration. SQLite uses immediate transactions. PostgreSQL locks the event row before checking registration capacity and the registration row before recording a check-in. Check-in is scoped to the selected event and a new check-in can only happen on the event's Cebu date. Ticket lookup requires both the code and the email before the browser session can display the ticket.

## Acceptance checklist

Run the automated checks in a fresh PowerShell terminal with SQLite selected for that terminal:

```powershell
$env:DATABASE_URL = ' '
.venv\Scripts\python.exe manage.py test
```

| Level 1 acceptance check | Result |
| --- | --- |
| Register for the meetup on a phone-sized screen and see a QR ticket | Registration and QR rendering pass in Django tests. Phone-sized browser verification pending. |
| Scan the QR with a phone and compare the code | The rendered QR decoded to the displayed code in a software check. Physical phone scan pending. |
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

| Level 2 acceptance check | Result |
| --- | --- |
| Draft events are hidden and appear after publishing | Pass |
| An end time before or equal to the start time is rejected | Pass |
| Capacity cannot drop below the number registered | Pass |
| A full event accepts waitlist entries and shows their position | Pass |
| A waitlisted code reports an unconfirmed entry | Pass |
| Cancelling frees a spot and a scan reports Cancelled | Pass |
| Staff can promote the first person and their ticket checks in | Pass |
| Attendees and staff cannot cancel a checked-in registration | Pass |
| Undo records the staff member and time, and the ticket can check in again | Pass |
| Dashboard totals match the attendee list and the event CSV contains the expected records | Pass in Django tests. Excel app walkthrough pending. |

## Live demo walkthrough

1. Open the event list with the browser's phone viewport enabled. Open Cebu Dev Meetup 2026 and register with a fresh email and a mobile such as `09171234567`.
2. Show the ticket and scan the QR with another phone. Compare the decoded text to the displayed ticket code.
3. In a second browser session, sign in as staff. Choose **Check in** for Cebu Dev Meetup 2026. Paste the decoded code and show the green result.
4. Submit the same code again to show the yellow result and original time. Submit `EVT-000001` to show the red result.
5. Open **Attendees** to show the totals and search by name or ticket code. Open the full Cebu Web Workshop and join its waitlist. In staff **Attendees**, cancel one example registration, then promote the first waitlisted guest. Look up their new QR ticket and try the scan, undo, and re-scan sequence.

## Known limitations

The check-in screen accepts typed codes and scanner input that behaves like a keyboard. Waitlist promotions become visible through ticket lookup. Automated email delivery and built-in camera scanning are Level 3 features. If importing the CSV in Excel, set **Mobile** to the Text column type to retain the leading zero.

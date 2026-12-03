# Eventora

Eventora is a free-event registration and QR check-in web app for Cebu. Attendees browse events, register, and retrieve their tickets without an account. Organizers manage events and registrations. Door staff use a dedicated check-in screen.

**Intern Activity target: Level 3 (Advanced).** The repository implements Levels 1 and 2 and all six Level 3 feature areas. The [acceptance checklist](#acceptance-checklist) records the evidence for each check and identifies the remaining hands-on checks.

| Reviewer resource | Link |
| --- | --- |
| Live attendee site | [Upcoming events on Render](https://eventora-w2u7.onrender.com/) |
| Live staff access | [Staff sign-in](https://eventora-w2u7.onrender.com/staff/login/) |
| Live ticket recovery | [Find your ticket](https://eventora-w2u7.onrender.com/tickets/find/) |
| GitHub source for this submission | [Eventora on the feature/level-3 branch](https://github.com/edralynrosebibera/Eventora/tree/feature/level-3) |

For the live Render demo, sign in as `demo-staff` using the hosted reviewer password provided privately by the project owner. For a fresh local setup, use the username and password listed under [Demo events and logins](#demo-events-and-logins).

## Tech stack

| Layer | Technology |
| --- | --- |
| Application and authentication | Python, Django 5.2, Django ORM, forms, sessions, and built-in password hashing |
| Interface | React 19 with JSX and plain CSS, plus Django templates for ticket, lookup, and selected staff pages |
| Frontend build | Node.js, npm, and esbuild |
| Data | SQLite for local development and Supabase PostgreSQL for the hosted demo |
| QR and media | Python `qrcode` for ticket images, jsQR for camera decoding, and Pillow for photo upload validation |
| Email and hosting | Mailtrap Email Sandbox for test mail, Docker and Gunicorn on Render, with WhiteNoise serving static files |

Times use **Cebu local time (Asia/Manila, UTC+8)** in the interface. Django stores timezone-aware timestamps, and the app formats event and check-in times with AM/PM.

## Run locally

Use Git, Python 3.13, and Node.js 22 with npm to match the Docker environments. The commands below use PowerShell on Windows.

1. Clone the submission branch and install the backend and frontend dependencies.

   ```powershell
   git clone --branch feature/level-3 https://github.com/edralynrosebibera/Eventora.git
   cd Eventora
   py -3.13 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   npm.cmd ci
   ```

2. For a fresh checkout, copy the example environment file. Open `.env` and replace `DJANGO_SECRET_KEY` with a unique local value. Leave `DATABASE_URL` blank to use SQLite.

   ```powershell
   Copy-Item .env.example .env
   ```

   Use the existing `.env` if you already configured this checkout. The example file contains sample values. Keep real credentials in the ignored `.env` file or the host's secret environment.

3. Build the frontend, apply migrations, load the demo data, and start Django.

   ```powershell
   npm.cmd run build
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py seed_demo
   .\.venv\Scripts\python.exe manage.py runserver
   ```

4. Open [the local event feed](http://127.0.0.1:8000/), [local staff sign-in](http://127.0.0.1:8000/staff/login/), or [local ticket lookup](http://127.0.0.1:8000/tickets/find/).

Run `npm.cmd run dev` in a second terminal while editing React or CSS. Django uses the generated files under `events/static/events/react/`.

### Demo events and logins

| Seeded event | Venue | Capacity and initial state |
| --- | --- | --- |
| Cebu Dev Meetup 2026 | Ayala Center Cebu, Function Room 2 | 30 seats, open for registration |
| Cebu Esports Festival 2026 | SM Seaside City Cebu | 2 seats, both filled so reviewers can immediately try the waitlist |

The seed command creates these events on the current Cebu date and keeps existing demo events, accounts, and tickets when rerun. For a fresh walkthrough on a later date, use a new SQLite file by setting `EVENTORA_DB_PATH` in `.env`, then migrate and seed again. An Organizer can also update event dates from **Edit**. Use an event whose start date is today in Cebu when testing check-in.

| Local demo role | Username | Password on a fresh seed using `.env.example` |
| --- | --- | --- |
| Organizer | `demo-staff` | `Eventora-3IgLUBHsHRpyIPmBr1hZLnG862sFm5ReNiM!7a` |
| Door staff | `demo-door` | `Eventoradoordemo2026!` |

The Organizer requires `DEMO_STAFF_PASSWORD` at seed time. The seed command creates the Door staff account when `DEMO_DOOR_PASSWORD` is set. The values in this table are local sample credentials. Use private passwords for the hosted reviewer accounts.

## Completed features

### Level 1 · Core

- **Event discovery.** Upcoming published events display their title, schedule, venue, and remaining capacity. **View details** opens the event preview with its description, photos if present, and registration action. Full events show **Full** and disable **Register**. Past events are filtered out.
- **Registration.** The server requires a name, valid email address, and an 11-digit Philippine mobile number beginning with `09`. The form shows field errors. Django checks capacity and active duplicate email addresses when saving a registration.
- **Tickets.** A confirmed ticket displays the event, schedule, venue, attendee name, ticket code, and QR image. The code can be copied. **Find ticket** requires the ticket code and registration email. A failed match displays **Ticket not found**.
- **Staff sign-in and check-in.** Staff sign in with a username and password. The server protects staff routes. After choosing an event, staff can type or paste a ticket code. Each result includes text and a color. A successful check-in records the first arrival time and staff member.
- **Attendee list.** Organizers can see names, emails, mobile numbers, codes, registration times, and check-in statuses for an event. The list shows registered versus capacity and checked in versus registered. It supports search by name or ticket code.

### Level 2 · Intermediate

- **Event management.** Organizers create, edit, publish, hide, and close events. The event form requires an end after the start and a capacity of at least one. The server also rejects a capacity below the confirmed and checked-in headcount.
- **Waitlist.** A full event offers **Join waitlist**. The ticket page displays the guest's queue position and reference code. When capacity becomes available, an Organizer can promote the first entry. The same code then retrieves a confirmed QR ticket.
- **Cancellation.** An attendee uses **Find ticket** and confirms **Cancel registration** in a popup. An Organizer can also cancel from the guest list. A confirmed cancellation frees a spot. Checked-in registrations are protected from cancellation.
- **Dashboard and export.** The Organizer dashboard shows capacity, confirmed, waitlisted, cancelled, and checked-in counts. The no-show count represents confirmed guests who have yet to check in and appears once the event starts. The check-in counter updates after each scan. **Attendees → Export CSV** exports the selected event.
- **Undo check-in.** In **Attendees**, an Organizer selects **Undo check-in** for a checked-in guest. The registration returns to Confirmed, and the same code can check in again. Eventora records who undid the check-in, when, and the original check-in time.

### Level 3 · Advanced

| Assignment area | Implementation |
| --- | --- |
| 12 Camera QR scanning | **Open camera** decodes the ticket in the browser. The result is shown for about two seconds, then the scanner resumes. The ticket code field remains available for manual entry or a scanner that types the code. |
| 13 Concurrent operations | Booking and check-in use database transactions. Only one request wins the last available spot or the first check-in for a ticket. A concurrent second scan sees the original check-in time. |
| 14 Secure ticket codes | QR codes contain an `EVT-` prefix and 24 random hexadecimal characters, giving 96 bits of randomness. The code is unique in the database. Lookup and check-in are rate-limited. |
| 15 Email confirmation | With sandbox SMTP enabled, registration and waitlist promotion send the ticket details, lookup link, and PNG QR attachment. A waitlist notification contains the reference code. |
| 16 Roles and audit log | The Organizer manages events and staff. Door staff choose events and check in tickets. The audit log records who acted, what happened, and when. |
| 17 HTTPS deployment | The live demo runs on Render with Supabase PostgreSQL. The public feed and staff sign-in are available over HTTPS for reviewer testing. |

**Additional workflows.** The Organizer's **Preview public events** shows the published attendee feed with a return link to the staff dashboard. The **Door check-in** card offers **Previous event** and **Next event** when multiple published or closed events have yet to end. It starts with today's events in Cebu when available. Attendees register and join waitlists through the public feed. Organizers can add up to five optional photos per event and remove uploaded photos from the event editor. Attendees can swipe through the photos in event details and on the registration form.

## Booking, security, and scan results

Confirmed and Checked in registrations count toward capacity. Waitlisted and Cancelled entries are outside the capacity count. An event supports one active registration per email address, ignoring casing. A cancelled registration allows that email to book again.

When booking on PostgreSQL, Django locks the event row before counting the occupied seats and saving the registration. The second concurrent request sees the committed count and either sees **Full** or follows the explicit waitlist flow. A conditional unique constraint on the event and lowercase email protects against competing active registrations. During check-in, the transaction locks the selected event and matching registration row before updating the ticket and saving its audit entry. After the first transaction commits, the second sees the Checked in status. SQLite uses immediate transactions to serialize writes for these local tests.

The scanner checks the submitted code against the selected event and then examines ticket status. A first check-in requires a confirmed ticket and the event's start date in Cebu.

| Ticket state or code | Counts toward capacity | Result on the staff check-in screen |
| --- | --- | --- |
| Confirmed, on the event day | Yes | Green **Checked in**, with the attendee name |
| Checked in | Yes | Yellow **Already checked in**, with the first timestamp |
| Waitlisted | No | Red **On waitlist — not confirmed** |
| Cancelled | No | Red **Cancelled** |
| Unknown or belongs to another event | — | Red **Invalid ticket** |

Django uses ORM queries and CSRF-protected forms. Passwords are stored as Django hashes. Ticket lookup verifies both the code and the email before granting ticket access in the browser session. It allows 12 attempts per IP in five minutes, and check-in allows 120 attempts per staff account per minute. The limits are stored in the database so they apply across workers. Limited requests return HTTP 429 and a `Retry-After` header.

## Data model

The models live in [events/models.py](events/models.py). The [Django migrations](events/migrations/) define the schema, including the partial unique constraint. The local [seed command](events/management/commands/seed_demo.py) creates reviewer data.

| Django model or table | Key fields | Purpose |
| --- | --- | --- |
| `Event` (`events_event`) | `id`, `title`, `description`, `venue`, `starts_at`, `ends_at`, `capacity`, `status` | Stores the event schedule, limit, and Draft, Published, or Closed state. |
| `Registration` (`events_registration`) | `event_id`, `full_name`, `email`, `mobile`, unique `ticket_code`, `status`, `registered_at`, `checked_in_at`, `checked_in_by_id` | Stores each booking or waitlist entry and its check-in state. |
| Django `User` and `Group` | Username, name, password hash, staff flag, group membership, permissions | Represent staff identity and the Organizer and Door staff roles. Public registration uses contact details. |
| `AuditEntry` (`events_auditentry`) | `event_id`, `event_title`, `actor_id`, `actor_label`, `action`, `details`, `created_at` | Records event changes, cancellation, promotion, check-in, and undo. |
| `CheckInUndo` (`events_checkinundo`) | `registration_id`, `undone_by_id`, `undone_at`, `original_checked_in_at` | Preserves the staff member and timestamps for each undo. |
| `RequestThrottle` (`events_requestthrottle`) | HMAC-derived `key`, `window_start`, `attempts` | Stores per-requester rate-limit counters. |
| `EventPhoto` (`events_eventphoto`) | `event_id`, `image` | Stores references to image files attached to an event. |
| `EventPreference` (`events_eventpreference`) | `attendee_id`, `event_id`, `bookmarked`, `interested` | Retains data from earlier project versions. |

## Deployment and configuration

### Supabase PostgreSQL

Use **Supabase → Connect → Session pooler** and copy the PostgreSQL URI on port 5432. Set `DATABASE_URL` in the local `.env` or Render environment. Percent-encode reserved characters in the password. For a dedicated Eventora project, turn off the Supabase Data API so attendee and staff data are accessed through Django. [Supabase connection options](https://supabase.com/docs/guides/database/connecting-to-postgres)

Run `manage.py migrate --noinput` against the selected database before serving traffic. Use `manage.py seed_demo` to populate a fresh demo database. Existing SQLite records remain in their SQLite file when switching the connection. Moving those rows to PostgreSQL is a separate data migration.

### Render

Create a Render **Docker Web Service** from `feature/level-3`. The [Dockerfile](Dockerfile) builds the React assets, collects Django static files, and starts Gunicorn. Set the service environment as follows. [Render Docker deploy guide](https://render.com/docs/docker)

| Setting | Hosted demo value |
| --- | --- |
| `DJANGO_SECRET_KEY` | A newly generated secret stored in Render |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_ALLOWED_HOSTS` | `eventora-w2u7.onrender.com`, or the assigned hostname for another service |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://eventora-w2u7.onrender.com`, or the exact HTTPS origin |
| `DATABASE_URL` | The private Supabase PostgreSQL connection string |
| `EVENTORA_ENFORCE_HTTPS` | `1` |
| `EVENTORA_TRUST_HTTPS_PROXY` | `1` behind the trusted Render proxy that sets the forwarded protocol |
| `EVENTORA_CLIENT_IP_HEADER` | Optional Django request metadata name for a trusted proxy header containing a single verified client IP. Ticket lookup uses `REMOTE_ADDR` by default. |
| `EVENTORA_MEDIA_ROOT` | Optional writable location for an attached persistent volume |

For code updates, push to the linked branch. If auto-deploy is off, use **Manual Deploy → Deploy latest commit**. The **Deploys** page shows which commit is live. [Render deployment guide](https://render.com/docs/deploys)

After deploying, use `https://eventora-w2u7.onrender.com/health/` for external uptime monitoring. It returns HTTP `200` and `OK` when Django is responding, without querying Supabase. Render Free spins down after 15 minutes without inbound traffic. An external HTTPS monitor that requests the endpoint every 5 minutes can help avoid idle spin-down while the monitor is running. [Render Free service limits](https://render.com/docs/free) [External monitoring guide](https://render.com/docs/uptime-best-practices#set-up-an-external-monitoring-probe)

### Persistent event photos

In Supabase, open **Storage**, create a private bucket named `eventora-photos`, then open **Storage → S3** and enable S3 access if prompted. Generate an S3 access key pair and copy the endpoint and region shown there. Set all five variables together in **Render → Eventora → Environment**. Copy the secret directly into Render's environment settings. [Supabase S3 setup](https://supabase.com/docs/guides/storage/s3/authentication)

| Environment variable | Value |
| --- | --- |
| `SUPABASE_STORAGE_BUCKET` | `eventora-photos` |
| `SUPABASE_STORAGE_S3_ENDPOINT` | The Supabase S3 HTTPS endpoint ending in `/storage/v1/s3` |
| `SUPABASE_STORAGE_S3_REGION` | The region shown in the S3 settings |
| `SUPABASE_STORAGE_S3_ACCESS_KEY_ID` | The generated S3 access key ID |
| `SUPABASE_STORAGE_S3_SECRET_ACCESS_KEY` | The generated S3 secret access key |

With the variables set, Django saves new event photos to Supabase Storage and serves them through the existing event photo URLs. Local development uses `media/` when the variables are blank. To preserve existing files that you still have, copy each file to the bucket with its existing `event-photos/<filename>` path. For files lost on Render, remove the missing photo entries in **Staff → Events → Edit** and upload your originals again.

### Mailtrap Email Sandbox

Open your sandbox's **Integration → SMTP** tab. Put the values below into the local `.env` for local testing or the Render **Environment** tab for the hosted demo. The sandbox inbox is where the reviewer can inspect both test messages and attachments. [Mailtrap setup](https://docs.mailtrap.io/email-sandbox/setup/sandbox-smtp-integration)

| Setting | Sandbox value |
| --- | --- |
| `EVENTORA_TICKET_EMAIL_ENABLED` | `1` |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | `sandbox.smtp.mailtrap.io` |
| `EMAIL_PORT` | `2525` |
| `EMAIL_USE_TLS` | `1` |
| `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` | Private SMTP credentials from the Mailtrap sandbox |
| `DEFAULT_FROM_EMAIL` | `tickets@eventora.example` or a sandbox test sender |

Mailtrap supports port `2525`, which the hosted demo uses because Render Free restricts common SMTP ports. [Render Free service limits](https://render.com/docs/free) [Mailtrap SMTP settings](https://docs.mailtrap.io/email-sandbox/setup)

## Acceptance checklist

**Pass** records a verified result and names the evidence. **Pending** identifies a hands-on check still needed before the assignment can be recorded as fully passed.

### Level 1 · Core

| Check | Result | Evidence |
| --- | --- | --- |
| Register for Cebu Dev Meetup 2026 on a phone-sized screen and get a QR ticket. | Pass | A phone-sized Chrome test completed registration and rendered the QR ticket. Django tests also verify the saved code and details. |
| Scan the QR with a phone QR app and compare the code. | Pass | The phone camera displayed the decoded ticket number. A decoder check confirmed the QR payload matches the printed code. |
| Refresh, then find the ticket again by code and email. | Pass | Django tests reopen the ticket and retrieve it by code and email using another session. |
| Use a wrong code or wrong email and see **Ticket not found** without details. | Pass | Both mismatched combinations were rejected in Django tests. |
| Register the same email twice for one event. | Pass | The second active booking was blocked, including an email with different casing. |
| Submit a bad email and a 10-digit mobile number. | Pass | Both fields showed validation errors. |
| Open the seeded full event and see **Full** with Register disabled. | Pass | Chrome verified **Full**, disabled **Register**, and **Join waitlist** on the seeded workshop. Django tests verify capacity and rejection of extra bookings. |
| Open a staff page while signed out. | Pass | Django tests and the live Render smoke check verified the redirect to staff sign-in. |
| Check in a valid ticket and see green **Checked in** with the guest name. | Pass | Tests assert success text, styling, attendee name, and saved staff and time. |
| Repeat the scan and see yellow **Already checked in** with the first time. | Pass | Tests verify that a second attempt preserves the original timestamp. |
| Enter a made-up code and a code for another event. | Pass | Both returned red **Invalid ticket**. |
| Compare attendee registration and check-in totals. | Pass | Django tests compare the displayed totals with stored records. |

### Level 2 · Intermediate

| Check | Result | Evidence |
| --- | --- | --- |
| Create a Draft event, then publish it and check the public feed. | Pass | Tests cover the draft, published, and closed states. |
| Save an event whose end is before its start. | Pass | Django tests confirm the time validation and blocked save. |
| Lower capacity below the registered headcount. | Pass | The server rejects the edit and displays an error. |
| Fill an event, join the waitlist, and see the queue position. | Pass | Tests fill a one-seat event, check positions, and verify the confirmed-ticket QR is reserved for eligible registrations. |
| Scan a waitlisted code. | Pass | The result is **On waitlist — not confirmed**. |
| Cancel a confirmed registration and scan its code. | Pass | Tests verify that one spot becomes available and the scan reads **Cancelled**. |
| Promote the first waitlisted attendee and check them in. | Pass | Tests verify queue order, the promoted QR ticket, and successful check-in. |
| Try cancelling a checked-in registration. | Pass | Both the attendee and Organizer endpoints reject it. |
| Undo a check-in, check in again, and verify the undo record. | Pass | Tests verify the Organizer, undo time, original check-in time, audit action, and successful rescan. |
| Compare dashboard totals and open the exported attendee CSV in Excel. | Pass | Automated tests verified totals, CSV headers, and attendee rows.|

### Level 3 · Advanced

| Check | Result | Evidence |
| --- | --- | --- |
| Scan a QR from another phone with the staff camera and confirm it becomes ready again. | Pass | Simulated video in Chrome exercised the live scanner and its reset. A separate valid QR test verified the counter update.|
| Attempt two bookings for the last seat at the same time. | Pass | Parallel requests against Supabase PostgreSQL and file-backed SQLite confirmed exactly one attendee. |
| Scan the same valid code from two devices at the same time. | Pass | Parallel test clients against both databases got exactly one **Checked in** and one **Already checked in**. |
| Submit sequential or edited codes. | Pass | Check-in tests rejected both. Separate assertions verified lookup and check-in rate limits. |
| Receive registration and waitlist-promotion emails with a QR or link. | Pass | Both messages arrived in Mailtrap from Render. The confirmation showed a ticket lookup link and one attachment. Automated tests verified the QR PNG format for both. |
| Try creating and editing events as Door staff and as Organizer. | Pass | Role tests verify that Door staff can check in, that create and edit URLs return HTTP 403, and that an Organizer can use the management forms. |
| Open the deployed link on a phone over HTTPS and use the camera. | Pass | The live attendee and staff pages were verified over HTTPS.|

### Run the automated checks

Use a separate PowerShell terminal to select a temporary local SQLite database. The file-backed test database allows the concurrent-write tests to run.

```powershell
$env:DATABASE_URL = ' '
$env:EVENTORA_TEST_DB_PATH = Join-Path $env:TEMP ('eventora-tests-' + [guid]::NewGuid() + '.sqlite3')
.\.venv\Scripts\python.exe manage.py test --noinput
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
npm.cmd run build
```

The suite covers 23 tests. See [Level 1 tests](events/tests.py), [Level 2 tests](events/test_level_two.py), and [Level 3 tests](events/test_level_three.py).

## Reviewer walkthrough

1. **Register on a phone.** Open Cebu Dev Meetup 2026 from the public feed, choose **Register**, and submit a fresh test email with a number such as `09171234567`. Show the QR, its printed code, and the ticket lookup form. Pick an event dated today in Cebu for the check-in part.
2. **Check in at the door.** Sign in as staff in a second browser session and choose the same event. For the Level 3 phone check, display a fresh QR on one phone. On the staff phone, choose **Open camera**, allow access, and scan it. Show the green result with the attendee name, then wait about two seconds for **Ready for the next ticket**. Remove the QR from the frame briefly and scan it again for the yellow result with the first timestamp. Paste a made-up code for **Invalid ticket**.
3. **Show capacity and waitlist.** Select a full upcoming event in the feed and join its waitlist with a fresh email. Show the queue position and paste its code into check-in to see the waitlist result. If the seeded workshop has ended, use a disposable one-seat event and book its first spot.
4. **Free a spot and promote.** In the Organizer's **Attendees** page, cancel a confirmed ticket that has yet to check in. Promote the first waitlisted guest. Use the same ticket code and email in **Find ticket** to retrieve the new confirmed QR.
5. **Show staff controls.** Display the attendee totals, CSV export, and audit log. Use **Undo check-in** on a test ticket, then check it in again. Open the Door staff account in a separate session and verify that check-in is available and direct create and edit URLs return HTTP 403.

For the assignment's 3–5-minute video or live walkthrough, prioritize registration on a phone, the QR ticket, the three core check-in results, a full event, the waitlist, and a promotion.

## Project layout

| Path | Contents |
| --- | --- |
| [config/](config/) | Django settings, URL routes, and deployment entry points |
| [events/models.py](events/models.py) and [events/migrations/](events/migrations/) | Database models and migration history |
| [events/views/](events/views/) and [events/forms/](events/forms/) | Attendee and staff workflows and form validation |
| [events/templates/](events/templates/) and [events/static/](events/static/) | Django pages, static images, and supporting scripts |
| [frontend/attendee/](frontend/attendee/) and [frontend/staff/](frontend/staff/) | React screens and camera code |
| [frontend/css/](frontend/css/) | Attendee, staff, and shared styles |
| [.env.example](.env.example) | Sample configuration and demo account settings |

## Known limitations

- Camera scanning requires HTTPS or localhost and browser permission. If the camera is unavailable, staff can type or paste the code.
- Render Free can take time to wake after inactivity. Configure Supabase Storage to retain event photo uploads through restarts and deployments. [Render Free service limits](https://render.com/docs/free)
- Mailtrap Email Sandbox captures emails for testing. A live mail provider and sender setup would be required to deliver messages to recipients' actual inboxes.
- To retain the leading zero in Philippine mobile numbers in Excel, import the CSV with **Data → From Text/CSV** and set **Mobile** to the Text data type.

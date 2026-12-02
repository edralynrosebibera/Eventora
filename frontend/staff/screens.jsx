import React, { useState } from "react";
import { Activity, CalendarDays, CheckCircle2, ChevronLeft, ChevronRight, Clock3, Eye, LayoutDashboard, LogOut, ScanLine, Search, ShieldCheck, Ticket, UsersRound } from "lucide-react";
import { urls, localDate, localTime } from "../shared/runtime";
import { AuthLayout, Brand, Confetti, Csrf, Errors, EventDetails, Field, FormTitle, schedule, Submit, Tag } from "../shared/ui";

export function Login({ featured, errors, username, next }) {
  return <AuthLayout featured={featured} login>
    <FormTitle icon={ShieldCheck} label="STAFF WORKSPACE" title="Welcome back"
      description="Sign in to manage your events and check guests in." />
    <form method="post" action={urls.login} className="auth-form">
      <Csrf />
      <input type="hidden" name="next" value={next} />
      <Field errors={errors} name="username" label="Username" autoComplete="username"
        defaultValue={username} placeholder="Your staff username" />
      <Field errors={errors} name="password" label="Password" type="password"
        autoComplete="current-password" placeholder="Enter your password" />
      <Errors errors={errors} field="__all__" />
      <Submit>Sign in</Submit>
    </form>
    <p className="form-foot">Staff access is reserved for your event team.</p>
  </AuthLayout>;
}

const navigation = [
  ["Overview", "#overview", LayoutDashboard], ["Events", "#events", CalendarDays],
  ["Check-in", "#check-in", ScanLine], ["Attendees", "#attendees", UsersRound],
];

function Metric({ label, value, note, icon: Icon }) {
  return <article className="panel metric">
    <div className="spread"><div><p className="muted">{label}</p><strong>{value}</strong></div><span className="symbol"><Icon /></span></div>
    <small>{note}</small>
  </article>;
}

export function Dashboard({ events, recent, arrivals, staffName, createUrl, teamUrl, auditUrl, previewUrl }) {
  const [query, setQuery] = useState("");
  const [doorIndex, setDoorIndex] = useState(0);
  const term = query.trim().toLowerCase();
  const matching = recent.filter((row) => [row.name, row.code].some((value) => value.toLowerCase().includes(term)));
  const doorEvents = events.filter((event) => event.doorAvailable)
    .sort((first, second) => Number(second.doorToday) - Number(first.doorToday));
  const door = doorEvents[doorIndex];
  const totals = events.reduce((sum, event) => ({
    registered: sum.registered + event.registered, arrivals: sum.arrivals + event.checkedIn,
    spots: sum.spots + (event.status === "Published" && new Date(event.endsAt) > new Date() ? event.spots : 0),
  }), { registered: 0, arrivals: 0, spots: 0 });
  const percent = door?.registered ? Math.round(door.checkedIn / door.registered * 100) : 0;
  const initials = staffName.split(/[\s-]+/).slice(0, 2).map((name) => name[0]).join("").toUpperCase();
  return <div className="dashboard">
    <aside className="sidebar">
      <Brand href={urls.dashboard} />
      <nav aria-label="Staff workspace">{navigation.map(([label, href, Icon]) =>
        <a key={href} href={href}><Icon aria-hidden="true" />{label}</a>)}
        {teamUrl && <a href={teamUrl}><UsersRound aria-hidden="true" />Staff team</a>}
        {auditUrl && <a href={auditUrl}><Activity aria-hidden="true" />Audit log</a>}
      </nav>
      <div className="profile"><span className="avatar">{initials}</span><div>{staffName}<small>Staff</small></div>
        <form method="post" action={urls.logout}><Csrf /><button className="icon-button" aria-label="Sign out" title="Sign out"><LogOut /></button></form>
      </div>
    </aside>
    <div className="workspace">
      <header className="dashboard-bar">
        <span><Activity /> Cebu local time · Asia/Manila (UTC+8)</span>
        <a className="button outline" href={previewUrl}><Eye aria-hidden="true" /> Preview public events</a>
      </header>
      <main id="overview">
        <div className="spread overview"><Confetti /><div><p className="eyebrow accent">CEBU, PH</p><h1>Event overview</h1><p className="muted">Track registrations and check-ins across your events.</p></div>
          {createUrl && <a className="button outline" href={createUrl}>Create an event</a>}
        </div>
        <section className="metrics" aria-label="Event totals">
          <Metric label="Registered" value={totals.registered} note="Across all events" icon={UsersRound} />
          <Metric label="Checked in" value={totals.arrivals} note="Guests who arrived" icon={CheckCircle2} />
          <Metric label="Open places" value={totals.spots} note="Published events still accepting registrations" icon={Ticket} />
          <Metric label="Events" value={events.length} note="In your workspace" icon={CalendarDays} />
        </section>
        <section className="door-grid" id="check-in" aria-label="Door check-in">
          <article className="panel padded">
            <div className="spread"><div><p className="eyebrow accent">DOOR CHECK-IN</p><h2 aria-live="polite">{door?.title || "No events available for check-in"}</h2></div>
              {door && <a className="button outline" href={door.checkInUrl}><ScanLine aria-hidden="true" /> Check in</a>}
            </div>
            {door && <><EventDetails event={door} /><div className="arrivals"><div className="spread"><div><p className="muted">Guest arrivals</p><strong>{door.checkedIn}</strong> / {door.registered} registered</div><span className="accent">{percent}% checked in</span></div>
              <progress value={percent} max="100" aria-label="Percentage of registered guests checked in" />
            </div></>}
            {doorEvents.length > 1 && <nav className="spread door-event-navigation" aria-label="Browse check-in events">
              <span className="muted">Event {doorIndex + 1} of {doorEvents.length}</span>
              <div className="actions">
                <button className="button outline" type="button" disabled={doorIndex === 0} onClick={() => setDoorIndex(doorIndex - 1)}>
                  <ChevronLeft aria-hidden="true" /> Previous event
                </button>
                <button className="button outline" type="button" disabled={doorIndex === doorEvents.length - 1} onClick={() => setDoorIndex(doorIndex + 1)}>
                  Next event <ChevronRight aria-hidden="true" />
                </button>
              </div>
            </nav>}
          </article>
          <article className="panel padded">
            <div className="spread"><h2>Latest check-ins</h2><span className="symbol"><Activity /></span></div>
            {arrivals.length ? <ul className="activity-list">{arrivals.map((row) => <li key={row.code}><div>{row.name}<br /><code>{row.code}</code></div><time>{localTime.format(new Date(row.checkedInAt))}</time></li>)}</ul>
              : <p className="muted">No guests have checked in yet.</p>}
          </article>
        </section>
        <section className="panel" id="events">
          <div className="padded"><h2>Events</h2></div>
          <div className="table-scroll" role="region" aria-label="Events table" tabIndex="0"><table>
            <thead><tr><th>Event</th><th>Status</th><th>Registered / capacity</th><th>Confirmed</th><th>Waitlisted</th><th>Cancelled</th><th>Checked in</th><th>No-shows</th><th>Actions</th></tr></thead>
            <tbody>{events.map((event) => <tr key={event.id}>
              <th scope="row">{event.title}<small>{schedule(event)}<br />{event.venue}</small></th>
              <td><Tag status={event.status === "Published" && !event.spots ? "Full" : event.status} /></td>
              <td>{event.registered} / {event.capacity}</td>
              <td>{event.confirmed ?? 0}</td><td>{event.waitlisted ?? 0}</td><td>{event.cancelled ?? 0}</td>
              <td>{event.checkedIn} / {event.registered}</td><td>{event.noShows ?? <span aria-label="Available after the event starts">{"\u2014"}</span>}</td>
              <td><div className="staff-event-actions">
                <a href={event.attendeesUrl}>Attendees</a>
                <a href={event.checkInUrl}>Check in</a>
                {event.editUrl && <a className="button outline" href={event.editUrl}>Edit</a>}
                {event.hideUrl && ["published", "draft"].includes(event.visibility) && <form method="post" action={event.hideUrl}>
                  <Csrf />
                  <input type="hidden" name="status" value={event.visibility === "published" ? "draft" : "published"} />
                  <button className="button outline">{event.visibility === "published" ? "Hide" : "Publish"}</button>
                </form>}
                {event.hideUrl && event.visibility !== "closed" && <form method="post" action={event.hideUrl}>
                  <Csrf />
                  <input type="hidden" name="status" value="closed" />
                  <button className="button outline">Close event</button>
                </form>}
                {event.deleteUrl && <a className="button outline staff-danger-outline" href={event.deleteUrl}>Delete</a>}
              </div></td>
            </tr>)}{!events.length && <tr><td colSpan="9">No events yet.</td></tr>}</tbody>
          </table></div>
        </section>
        <section className="panel" id="attendees">
          <div className="padded spread"><h2>Recent registrations</h2><label className="search"><Search /><input aria-label="Search by attendee or ticket code" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search name or ticket code" /></label></div>
          <div className="table-scroll" role="region" aria-label="Recent registrations table" tabIndex="0"><table>
            <thead><tr><th>Attendee</th><th>Event</th><th>Ticket code</th><th>Registered</th><th>Status</th></tr></thead>
            <tbody>{matching.map((row) => <tr key={row.code}><th scope="row">{row.name}</th><td>{row.event}</td><td><code>{row.code}</code></td><td>{localDate.format(new Date(row.registeredAt))} · {localTime.format(new Date(row.registeredAt))}</td><td><Tag status={row.status} /></td></tr>)}
              {!matching.length && <tr><td colSpan="5">{term ? "No matching attendees." : "No recent registrations."}</td></tr>}</tbody>
          </table></div>
          <footer className="table-footer"><span>{matching.length} of {recent.length} recent registrations</span><span><Clock3 /> Cebu time</span></footer>
        </section>
      </main>
    </div>
  </div>;
}

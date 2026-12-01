import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity, ArrowRight, Bookmark, CalendarDays, CheckCircle2, Clock3, LayoutDashboard, Star,
  LogOut, MapPin, ScanLine, Search, ShieldCheck, Ticket, TicketCheck,
  UserPlus, UsersRound, X,
} from "lucide-react";
import "./style.css";

const root = document.getElementById("eventora-app");
const urls = root.dataset;
const props = JSON.parse(document.getElementById("eventora-props").textContent);
const localDate = new Intl.DateTimeFormat("en-PH", {
  timeZone: "Asia/Manila", dateStyle: "long",
});
const localTime = new Intl.DateTimeFormat("en-PH", {
  timeZone: "Asia/Manila", hour: "numeric", minute: "2-digit", hour12: true,
});

function schedule(event) {
  const start = new Date(event.startsAt);
  const end = new Date(event.endsAt);
  const date = localDate.format(start);
  const endDate = localDate.format(end);
  return [date, localTime.format(start) + " – " + (date === endDate ? "" : endDate + " · ") + localTime.format(end)].join(" · ");
}

function Brand({ href = urls.home }) {
  return <a className="brand" href={href}>
    <span className="brand-icon"><TicketCheck aria-hidden="true" /></span>
    <span>Eventora <small>EVENT OPERATIONS</small></span>
  </a>;
}

function EventDetails({ event }) {
  return <div className="event-details">
    <p><CalendarDays aria-hidden="true" />{schedule(event)}</p>
    <p><MapPin aria-hidden="true" />{event.venue}</p>
  </div>;
}

function AuthLayout({ children, featured, login, topAction, previewEvent }) {
  return <div className="auth-layout">
    <aside className="auth-side">
      <Brand />
      <div className="auth-story"> {previewEvent ? <EventPreview event={previewEvent} /> : <>
        <p className="eyebrow"><Activity /> Event operations</p>
        <h2>A smoother welcome starts at the door.</h2>
        <p>Keep the guest list, tickets, and check-in team in sync with Eventora.</p>
        {featured && <div className="featured">
          <div className="spread"><span className="eyebrow">FEATURED EVENT</span><span className="tag">{featured.capacity} seats</span></div>
          <h2>{featured.title}</h2>
          <EventDetails event={featured} />
        </div>}
          </>}
      </div>
      <footer>Free events · Cebu time</footer>
    </aside>
    <main className="auth-main">
      <header className="mobile-brand"><Brand /></header>
      <div className="auth-body">
        <div className="auth-link">
          {topAction ?? <>{login ? "Attending an event? " : "Staff member? "}
          <a href={login ? urls.register : urls.login}>{login ? "Register" : "Sign in"}</a></>}
        </div>
        <div className="form-content">{children}</div>
        <footer>Eventora · Cebu local time (UTC+8)</footer>
      </div>
    </main>
  </div>;
}

function Errors({ errors, field }) {
  return errors[field]?.length ? <ul className="errors" id={field + "-errors"}>
    {errors[field].map((message) => <li key={message}>{message}</li>)}
  </ul> : null;
}

function Field({ errors, name, label, help, ...input }) {
  const invalid = Boolean(errors[name]?.length);
  return <div className="field">
    <label htmlFor={name}>{label}</label>
    <input {...input} id={name} name={name} required aria-invalid={invalid || undefined}
      aria-describedby={[invalid && name + "-errors", help && name + "-help"].filter(Boolean).join(" ") || undefined} />
    {help && <small id={name + "-help"}>{help}</small>}
    <Errors errors={errors} field={name} />
  </div>;
}

function Csrf() {
  return <input type="hidden" name="csrfmiddlewaretoken" value={urls.csrf} />;
}

function FormTitle({ icon: Icon, label, title, description }) {
  return <>
    <span className="symbol"><Icon aria-hidden="true" /></span>
    <p className="eyebrow accent">{label}</p>
    <h1>{title}</h1>
    {description && <p className="muted">{description}</p>}
  </>;
}

function Submit({ children, disabled }) {
  return <button className="button submit" disabled={disabled}>{children}<ArrowRight aria-hidden="true" /></button>;
}

function Login({ featured, errors, username, next }) {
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

function Register({ event: selectedEvent, detailsUrl, errors, values, events, selectedId }) {
  const event = selectedEvent ?? events?.find((item) => item.id === selectedId);
  return <AuthLayout previewEvent={event} topAction={<a href={detailsUrl || urls.home}>{detailsUrl ? "Back to event details" : "Back to event feed"}</a>}>
    <FormTitle icon={Ticket} label="FREE EVENT REGISTRATION" title="Save your seat"
      description="Add your details to join the guest list." />
    {event ? <>
      <section className="panel event-summary">
        <div className="spread"><div><span className="eyebrow muted">SELECTED EVENT</span><h3>{event.title}</h3></div>
          <Tag status={event.spots ? event.spots + " spots left" : "Full"} tone={event.spots ? "green" : "amber"} />
        </div>
        <EventDetails event={event} />
        <div className="mobile-event-preview registration-gallery"><EventPreview event={event} /></div>
      </section>
      <form method="post" action={urls.register} className="auth-form" noValidate>
        <Csrf />
        <input type="hidden" name="event" value={event.id} />
        <Field errors={errors} name="full_name" label="Full name" autoComplete="name" defaultValue={values.full_name} placeholder="Enter your full name" />
        <Field errors={errors} name="email" label="Email address" type="email" autoComplete="email" defaultValue={values.email} placeholder="you@example.com" />
        <Field errors={errors} name="mobile" label="Mobile number" type="tel" inputMode="numeric"
          autoComplete="tel" defaultValue={values.mobile} placeholder="09XXXXXXXXX" help="Use 11 digits starting with 09." />
        <Errors errors={errors} field="__all__" />
        <Submit disabled={!event.spots}>Register for free</Submit>
      </form>
    </> : <p className="post-description">Choose an available event from the <a href={urls.home}>event feed</a> to register.</p>}
    <p className="form-foot">Already registered? <a href={urls.lookup}>Find your ticket</a></p>
  </AuthLayout>;
}


const navigation = [
  ["Overview", "#overview", LayoutDashboard], ["Events", "#events", CalendarDays],
  ["Check-in", "#check-in", ScanLine], ["Attendees", "#attendees", UsersRound],
];

function Tag({ status, tone }) {
  return <span className={"tag " + (tone || (status === "Checked in" ? "green" : status === "Full" ? "amber" : ""))}>{status}</span>;
}

function Metric({ label, value, note, icon: Icon }) {
  return <article className="panel metric">
    <div className="spread"><div><p className="muted">{label}</p><strong>{value}</strong></div><span className="symbol"><Icon /></span></div>
    <small>{note}</small>
  </article>;
}

const confettiColors = ["#198754", "#edaa3c", "#4c83cf", "#bd68a0", "#5ebda0"];

function Confetti({ continuous = false, paused = false }) {
  return <div className={continuous ? "dashboard-confetti feed-confetti" : "dashboard-confetti"} data-paused={paused} aria-hidden="true">
    {Array.from({ length: 24 }, (_, index) => <span key={index} style={{
      "--left": ((index * 37 + 3) % 98) + "%",
      "--delay": (continuous ? -index * .41 : ((index * 17) % 23) / 10) + "s",
      "--duration": (continuous ? 7 + (index % 7) * .65 : 2.7 + (index % 7) * .2) + "s",
      "--drift": ((index % 7) - 3) * 9 + "px",
      "--color": confettiColors[index % confettiColors.length],
    }} />)}
  </div>;
}

function Dashboard({ events, recent, arrivals, staffName, createUrl }) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase();
  const matching = recent.filter((row) => [row.name, row.code].some((value) => value.toLowerCase().includes(term)));
  const door = events.find((event) => event.doorToday && event.status === "Published");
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
        <a key={href} href={href}><Icon aria-hidden="true" />{label}</a>)}</nav>
      <div className="profile"><span className="avatar">{initials}</span><div>{staffName}<small>Staff</small></div>
        <form method="post" action={urls.logout}><Csrf /><button className="icon-button" aria-label="Sign out" title="Sign out"><LogOut /></button></form>
      </div>
    </aside>
    <div className="workspace">
      <header className="dashboard-bar">
        <span><Activity /> Cebu local time · Asia/Manila (UTC+8)</span>
        <div className="actions"><a href={urls.home}>Public events</a><a className="button" href={urls.register}><UserPlus /> Register attendee</a></div>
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
            <div className="spread"><div><p className="eyebrow accent">DOOR CHECK-IN</p><h2>{door?.title || "No published event today"}</h2></div>
              {door && <a className="button outline" href={door.checkInUrl}><ScanLine /> Check in</a>}
            </div>
            {door && <><EventDetails event={door} /><div className="arrivals"><div className="spread"><div><p className="muted">Guest arrivals</p><strong>{door.checkedIn}</strong> / {door.registered} registered</div><span className="accent">{percent}% checked in</span></div>
              <progress value={percent} max="100" aria-label="Percentage of registered guests checked in" />
            </div></>}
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
            <thead><tr><th>Event</th><th>Status</th><th>Registered / capacity</th><th>Checked in</th><th>Actions</th></tr></thead>
            <tbody>{events.map((event) => <tr key={event.id}>
              <th scope="row">{event.title}<small>{schedule(event)}<br />{event.venue}</small></th>
              <td><Tag status={event.status === "Published" && !event.spots ? "Full" : event.status} /></td>
              <td>{event.registered} / {event.capacity}</td><td>{event.checkedIn} / {event.registered}</td>
              <td><div className="actions"><a href={event.attendeesUrl}>Attendees</a><a href={event.checkInUrl}>Check in</a></div></td>
            </tr>)}{!events.length && <tr><td colSpan="5">No events yet.</td></tr>}</tbody>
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

function AttendeeAccount({ signup = false, username, errors, next }) {
  return <AuthLayout topAction={signup
    ? <>Already have an account? <a href={urls.attendeeLogin}>Sign in</a></>
    : <>New to Eventora? <a href={urls.attendeeSignup}>Create an account</a></>}>
    <FormTitle icon={CalendarDays} label="ATTENDEE ACCOUNT" title={signup ? "Create your account" : "Find your next event"}
      description={signup ? "Join Eventora to browse and save Cebu events." : "Sign in to see your event feed and saved events."} />
    <form method="post" className="auth-form">
      <Csrf />
      {!signup && <input type="hidden" name="next" value={next} />}
      <Field errors={errors} name="username" label="Username" autoComplete="username"
        defaultValue={username} placeholder="Your username" />
      <Field errors={errors} name={signup ? "password1" : "password"} label="Password" type="password"
        autoComplete={signup ? "new-password" : "current-password"}
        help={signup ? "Use at least 8 characters and avoid common or entirely numeric passwords." : undefined} />
      {signup && <Field errors={errors} name="password2" label="Confirm password" type="password" autoComplete="new-password" />}
      <Errors errors={errors} field="__all__" />
      <Submit>{signup ? "Create account" : "Sign in"}</Submit>
    </form>
    <p className="form-foot"><a href={urls.lookup}>Find a ticket</a> · <a href={urls.login}>Staff sign-in</a></p>
  </AuthLayout>;
}

function EventPost({ post, update, openDetails }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [celebrateInterest, setCelebrateInterest] = useState(false);

  async function changePreference(field) {
    setPending(true);
    setError("");
    try {
      const response = await fetch(post.preferenceUrl, {
        method: "POST",
        headers: { "X-CSRFToken": urls.csrf },
        body: new URLSearchParams({ field, value: String(!post[field]) }),
      });
      if (response.redirected) {
        window.location.assign(urls.home);
        return;
      }
      if (!response.ok) throw new Error("Could not update preference");
      const preferences = await response.json();
      if (field === "interested") setCelebrateInterest(preferences.interested);
      update(post.id, preferences);
    } catch {
      setError("Couldn’t save your change. Please try again.");
    } finally {
      setPending(false);
    }
  }

  function showDetails(event) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    openDetails(post);
  }

  return <article className="panel event-post">
    <div className="post-banner">
      <span className="post-calendar"><CalendarDays aria-hidden="true" /></span>
      <Tag status={post.spots ? "Free event" : "Full"} tone={post.spots ? "green" : "amber"} />
    </div>
    <div className="post-body">
      <h2><a href={post.detailsUrl} onClick={showDetails} aria-haspopup="dialog">{post.title}</a></h2>
      <EventDetails event={post} />
      {post.description && <p className="post-description">{post.description}</p>}
      <div className="post-actions">
        <div className="actions" aria-label="Event preferences">
          <button className="preference" type="button" aria-pressed={post.bookmarked} disabled={pending}
            onClick={() => changePreference("bookmarked")}><Bookmark aria-hidden="true" /> Bookmark</button>
          <button className="preference" type="button" aria-pressed={post.interested} disabled={pending}
            onClick={() => changePreference("interested")}>
            <span className={celebrateInterest && post.interested ? "interest-star star-celebration" : "interest-star"} aria-hidden="true">
              <Star onAnimationEnd={() => setCelebrateInterest(false)} />
              <span className="star-sparks" />
            </span>
            Interested <span className="reaction-count">{post.interestedCount}</span>
          </button>
        </div>
        <a className="button outline" href={post.detailsUrl} onClick={showDetails} aria-haspopup="dialog">View details <ArrowRight aria-hidden="true" /></a>
      </div>
      {error && <p className="post-error" role="alert">{error}</p>}
    </div>
  </article>;
}

const feedFilters = [
  { key: "all", label: "All events", icon: CalendarDays, empty: "No upcoming events yet." },
  { key: "bookmarked", label: "Bookmarks", icon: Bookmark, empty: "Bookmark an event to find it here." },
  { key: "registered", label: "My Events", icon: Ticket, empty: "Your registered events will appear here." },
];

function Feed({ posts, myEvents, attendeeName, isStaff }) {
  const [events, setEvents] = useState(posts);
  const [filter, setFilter] = useState("all");
  const [confettiPaused, setConfettiPaused] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const visible = filter === "registered" ? myEvents : events.filter((event) => filter === "all" || event.bookmarked);

  function update(id, preferences) {
    setEvents((current) => current.map((event) => event.id === id ? { ...event, ...preferences } : event));
  }

  return <div className="feed">
    <Confetti continuous paused={confettiPaused} />
    <header className="feed-header">
      <div className="feed-header-inner">
        <Brand />
        <div className="actions">
          <a href={urls.lookup}>Find ticket</a>
          {isStaff && <a href={urls.dashboard}>Staff dashboard</a>}
          <form method="post" action={urls.logout}><Csrf /><button className="button outline"><LogOut aria-hidden="true" /> Sign out</button></form>
        </div>
      </div>
    </header>
    <main className="feed-main">
      <div className="feed-heading">
        <p className="eyebrow accent">CEBU, PH</p>
        <h1>Event feed</h1>
        <p className="muted">Hi, {attendeeName}. Explore upcoming events and save the ones you want to come back to.</p>
      </div>
      <div className="feed-toolbar">
      <nav className="feed-filters" aria-label="Filter events">
        {feedFilters.map(({ key, label, icon: Icon }) => <button className="preference" type="button" key={key}
          aria-pressed={filter === key} onClick={() => setFilter(key)}><Icon aria-hidden="true" /> {label}</button>)}
      </nav>
        <button className="confetti-toggle" type="button" onClick={() => setConfettiPaused((paused) => !paused)}>
          {confettiPaused ? "Resume confetti" : "Pause confetti"}
        </button>
      </div>
      <section className="feed-posts" aria-label="Upcoming event posts">
        {filter === "registered" ? visible.map((event) => <article key={event.id} className="panel post-body">
          <div className="spread"><h2>{event.title}</h2><Tag status={event.status} /></div>
          <EventDetails event={event} />
          <div className="post-actions"><a className="button" href={event.ticketUrl}>View ticket</a></div>
        </article>) : visible.map((post) => <EventPost key={post.id} post={post} update={update} openDetails={setSelectedEvent} />)}
        {!visible.length && <p className="panel feed-empty">{feedFilters.find(({ key }) => key === filter).empty}</p>}
      </section>
    </main>
    {selectedEvent && <EventDetailsDialog event={selectedEvent} onClose={() => setSelectedEvent(null)} />}
  </div>;
}

function AttendeeSignup(props) {
  return <AttendeeAccount {...props} signup />;
}

function EventGallery({ event }) {
  const photos = event.photoUrls?.length ? event.photoUrls : [urls.eventImage];
  const track = useRef(null);
  const [index, setIndex] = useState(0);

  function moveTo(nextIndex) {
    const element = track.current;
    element.scrollTo({
      left: nextIndex * element.clientWidth,
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
    });
  }

  return <div className="event-gallery" role="group" aria-label={event.title + " photos"}>
    <div className="gallery-track" ref={track} onScroll={(scroll) => {
      const element = scroll.currentTarget;
      if (element.clientWidth) setIndex(Math.round(element.scrollLeft / element.clientWidth));
    }}>
      {photos.map((photo, position) => <img key={photo} src={photo} alt={event.photoUrls?.length
        ? event.title + " photo " + (position + 1) : ""} width="1200" height="800" loading={position ? "lazy" : undefined} />)}
    </div>
    {photos.length > 1 && <div className="gallery-controls">
      <button className="button outline" type="button" aria-label="Previous photo" disabled={index <= 0}
        onClick={() => moveTo(index - 1)}>←</button>
      <span aria-live="polite">{index + 1} / {photos.length}</span>
      <button className="button outline" type="button" aria-label="Next photo" disabled={index >= photos.length - 1}
        onClick={() => moveTo(index + 1)}>→</button>
    </div>}
  </div>;
}

function EventPreview({ event }) {
  return <div className="event-preview">
    <EventGallery key={event.id} event={event} />
    {event.description && <p>{event.description}</p>}
  </div>;
}


function EventDetailContent({ event, registerUrl }) {
  return <>
    <EventGallery key={event.id} event={event} />
    <div className="detail-content">
      <h1 id="event-detail-title">{event.title}</h1>
      {event.description && <p className="post-description">{event.description}</p>}
      <EventDetails event={event} />
      <div className="detail-actions">
        <Tag status={event.spots ? event.spots + " spots left" : "Full"} tone={event.spots ? "green" : "amber"} />
        {event.spots ? <a className="button" href={registerUrl}>Register <ArrowRight aria-hidden="true" /></a>
          : <button type="button" className="button outline" disabled>Register</button>}
      </div>
    </div>
  </>;
}

function EventDetailsDialog({ event, onClose }) {
  const dialog = useRef(null);

  useEffect(() => {
    const node = dialog.current;
    if (!node.open) node.showModal();
  }, []);

  return <dialog className="event-dialog panel" ref={dialog} aria-labelledby="event-detail-title" onClose={onClose}
    onClick={(event) => {
      if (event.target === event.currentTarget) event.currentTarget.close();
    }}>
    <div className="event-dialog-card">
      <form method="dialog" className="dialog-close">
        <button className="button outline" aria-label="Close event details" autoFocus><X aria-hidden="true" /></button>
      </form>
      <EventDetailContent event={event} registerUrl={urls.register + "?event=" + encodeURIComponent(event.id)} />
    </div>
  </dialog>;
}

function EventDetail({ event, registerUrl }) {
  return <main className="standalone-details">
    <a href={urls.home}>Back to event feed</a>
    <article className="panel event-dialog-card">
      <EventDetailContent event={event} registerUrl={registerUrl} />
    </article>
  </main>;
}

const Screen = {
  eventDetail: EventDetail,
  login: Login, register: Register, dashboard: Dashboard,
  attendeeLogin: AttendeeAccount, attendeeSignup: AttendeeSignup, feed: Feed,
}[urls.screen];
createRoot(root).render(<Screen {...props} />);

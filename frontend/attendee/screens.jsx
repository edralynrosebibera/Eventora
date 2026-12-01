import React, { useEffect, useRef, useState } from "react";
import { ArrowRight, Bookmark, CalendarDays, LogOut, Star, Ticket, X } from "lucide-react";
import { urls } from "../shared/runtime";
import { AuthLayout, Brand, Confetti, Csrf, Errors, EventDetails, Field, FormTitle, Submit, Tag } from "../shared/ui";
import { EventGallery, EventPreview } from "./gallery";

export function Register({ event: selectedEvent, detailsUrl, errors, values, events, selectedId }) {
  const event = selectedEvent ?? events?.find((item) => item.id === selectedId);
  return <AuthLayout preview={event ? <EventPreview event={event} /> : undefined} topAction={<a href={detailsUrl || urls.home}>{detailsUrl ? "Back to event details" : "Back to event feed"}</a>}>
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

export function AttendeeAccount({ signup = false, username, errors, next }) {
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

export function Feed({ posts, myEvents, attendeeName, isStaff, interestCountsUrl }) {
  const [events, setEvents] = useState(posts);
  const [filter, setFilter] = useState("all");
  const [confettiPaused, setConfettiPaused] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const reactionVersion = useRef(0);
  const visible = filter === "registered" ? myEvents : events.filter((event) => filter === "all" || event.bookmarked);

  useEffect(() => {
    if (!interestCountsUrl || !posts.length) return;
    const controller = new AbortController();
    let refreshing = false;

    async function refreshCounts() {
      if (document.hidden || refreshing) return;
      refreshing = true;
      const version = reactionVersion.current;
      try {
        const response = await fetch(interestCountsUrl, { signal: controller.signal });
        if (!response.ok || response.redirected) return;
        const { counts } = await response.json();
        if (controller.signal.aborted || version !== reactionVersion.current) return;
        setEvents((current) => current.map((event) => {
          const count = counts[event.id];
          return Number.isInteger(count) && count !== event.interestedCount
            ? { ...event, interestedCount: count } : event;
        }));
      } catch {
        // Leave the last known counts visible and retry on the next refresh.
      } finally {
        refreshing = false;
      }
    }

    refreshCounts();
    const timer = window.setInterval(refreshCounts, 5000);
    document.addEventListener("visibilitychange", refreshCounts);
    window.addEventListener("focus", refreshCounts);
    return () => {
      controller.abort();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", refreshCounts);
      window.removeEventListener("focus", refreshCounts);
    };
  }, [interestCountsUrl, posts.length]);

  function update(id, preferences) {
    reactionVersion.current += 1;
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

export function AttendeeSignup(props) {
  return <AttendeeAccount {...props} signup />;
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

export function EventDetail({ event, registerUrl }) {
  return <main className="standalone-details">
    <a href={urls.home}>Back to event feed</a>
    <article className="panel event-dialog-card">
      <EventDetailContent event={event} registerUrl={registerUrl} />
    </article>
  </main>;
}

import React, { useEffect, useRef, useState } from "react";
import { ArrowRight, Ticket, X } from "lucide-react";
import { urls } from "../shared/runtime";
import { AuthLayout, Brand, Confetti, Csrf, Errors, EventDetails, Field, FormTitle, Submit, Tag } from "../shared/ui";
import { EventGallery, EventPreview } from "./gallery";

function StaffDashboardLink() {
  return urls.staffSession ? <a className="button outline" href={urls.dashboard}>Back to staff dashboard</a> : null;
}

export function Register({ event: selectedEvent, errors, values, events, selectedId }) {
  const event = selectedEvent ?? events?.find((item) => item.id === selectedId);
  const full = event?.spots === 0;
  return <AuthLayout preview={event ? <EventPreview event={event} /> : undefined} topAction={<div className="actions registration-nav">
    <a href={urls.home}>Back to events</a>
    <StaffDashboardLink />
  </div>}>
    <FormTitle icon={Ticket} label="FREE EVENT REGISTRATION" title={full ? "Join the waitlist" : "Save your seat"}
      description={full ? "Enter your details to get a place in line." : "Add your details to join the guest list."} />
    {event ? <>
      <section className="panel event-summary">
        <div className="spread"><div><span className="eyebrow muted">SELECTED EVENT</span><h3>{event.title}</h3></div>
          <Availability event={event} />
        </div>
        <EventDetails event={event} showTimezone />
        <div className="mobile-event-preview registration-gallery"><EventPreview event={event} /></div>
      </section>
      <form method="post" action={urls.register} className="auth-form" noValidate>
        <Csrf />
        <input type="hidden" name="event" value={event.id} />
        <input type="hidden" name="intent" value={full ? "waitlist" : "register"} />
        <Field errors={errors} name="full_name" label="Full name" autoComplete="name" defaultValue={values.full_name} placeholder="Enter your full name" />
        <Field errors={errors} name="email" label="Email address" type="email" autoComplete="email" defaultValue={values.email} placeholder="you@example.com" />
        <Field errors={errors} name="mobile" label="Mobile number" type="tel" inputMode="numeric"
          autoComplete="tel" defaultValue={values.mobile} placeholder="09XXXXXXXXX" help="Use 11 digits starting with 09." />
        <Errors errors={errors} field="__all__" />
        <Submit>{full ? "Join waitlist" : "Register for free"}</Submit>
      </form>
    </> : <p className="post-description">Choose an available event from the <a href={urls.home}>event feed</a> to register.</p>}
    <p className="form-foot">Already registered? <a href={urls.lookup}>Find your ticket</a></p>
  </AuthLayout>;
}

function Availability({ event }) {
  return <Tag status={event.spots ? event.spots + " of " + event.capacity + " spots left" : "Full"}
    tone={event.spots ? "green" : "amber"} />;
}

function EventCard({ event, onOpen, expanded, preview }) {
  const cardId = "event-" + event.id;
  const detailsUrl = preview ? "#" + cardId : event.detailsUrl;

  function openDetails(click) {
    if (click.metaKey || click.ctrlKey || click.shiftKey || click.altKey) return;
    click.preventDefault();
    onOpen(event);
  }

  return <article className="panel event-post" id={cardId}>
    <div className="post-body">
      <div className="spread">
        <h2><a href={detailsUrl} onClick={openDetails} aria-haspopup="dialog">{event.title}</a></h2>
        <Availability event={event} />
      </div>
      <EventDetails event={event} showTimezone />
      <div className="post-actions">
        <a className="button outline event-details-button" href={detailsUrl} onClick={openDetails}
          aria-haspopup="dialog" aria-expanded={expanded}>View details <ArrowRight aria-hidden="true" /></a>
      </div>
    </div>
  </article>;
}

export function Feed({ posts, preview = false }) {
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [confettiPaused, setConfettiPaused] = useState(false);
  return <div className="feed">
    <Confetti continuous paused={confettiPaused} />
    <header className="feed-header">
      <div className="feed-header-inner">
        <Brand href={preview ? "#" : undefined} />
        <nav className="actions" aria-label="Event feed">
          <StaffDashboardLink />
          {!preview && <a className="button outline" href={urls.lookup}><Ticket aria-hidden="true" /> Find ticket</a>}
        </nav>
      </div>
    </header>
    <main className="feed-main">
      <div className="feed-heading">
        <p className="eyebrow accent">CEBU, PH</p>
        <h1>{preview ? "Public events preview" : "Upcoming events"}</h1>
        <p className="muted">{preview ? "These published events appear on the attendee feed." : "Browse events in Cebu and register for a free QR ticket."}</p>
      </div>
      <div className="feed-toolbar">
        <button className="confetti-toggle" type="button" onClick={() => setConfettiPaused((paused) => !paused)}>
          {confettiPaused ? "Resume confetti" : "Pause confetti"}
        </button>
      </div>
      <section className="feed-posts" aria-label="Upcoming events">
        {posts.length ? posts.map((event) => <EventCard key={event.id} event={event} onOpen={setSelectedEvent}
          expanded={selectedEvent?.id === event.id} preview={preview} />)
          : <p className="panel feed-empty">No upcoming events yet.</p>}
      </section>
    </main>
    {selectedEvent && <EventDetailsDialog event={selectedEvent} preview={preview} onClose={() => setSelectedEvent(null)} />}
  </div>;
}

const registerConfetti = [
  [-26, -34, "#edaa3c"], [-12, -42, "#77d8a6"], [4, -42, "#5e96e5"],
  [20, -32, "#e488b4"], [35, -16, "#edaa3c"], [-34, -13, "#73cfc4"],
];

function RegisterLink({ href }) {
  const [celebrating, setCelebrating] = useState(false);
  const navigation = useRef(null);
  useEffect(() => () => window.clearTimeout(navigation.current), []);

  function celebrate(click) {
    if (click.button !== 0 || click.metaKey || click.ctrlKey || click.shiftKey || click.altKey
        || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    click.preventDefault();
    if (navigation.current !== null) return;
    setCelebrating(true);
    navigation.current = window.setTimeout(() => window.location.assign(href), 300);
  }

  return <a className="button register-link" href={href} onClick={celebrate}>
    Register <ArrowRight aria-hidden="true" />
    {celebrating && <span className="register-sparks" aria-hidden="true">
      {registerConfetti.map(([x, y, color]) => <i key={x} style={{ "--spark-x": x + "px", "--spark-y": y + "px", "--spark-color": color }} />)}
    </span>}
  </a>;
}

function EventDetailContent({ event, registerUrl }) {
  return <>
      <EventGallery key={event.id} event={event} />
      <div className="detail-content">
        <h1 id="event-detail-title">{event.title}</h1>
        {event.description && <p className="post-description">{event.description}</p>}
        <EventDetails event={event} showTimezone />
        <div className="detail-actions">
          <Availability event={event} />
          {registerUrl && <>
            {event.spots ? <RegisterLink href={registerUrl} />
              : <>
                <button type="button" className="button outline" disabled>Register</button>
                <a className="button" href={registerUrl}>Join waitlist</a>
              </>}
            <a className="button outline" href={urls.lookup}><Ticket aria-hidden="true" /> Find ticket</a>
          </>}
        </div>
      </div>
  </>;
}

function EventDetailsDialog({ event, onClose, preview }) {
  const dialog = useRef(null);
  useEffect(() => {
    const element = dialog.current;
    if (!element.open) element.showModal();
  }, []);

  return <dialog ref={dialog} className="panel event-dialog" aria-labelledby="event-detail-title" onClose={onClose}
    onClick={(click) => { if (click.target === click.currentTarget) click.currentTarget.close(); }}>
    <div className="event-detail-card">
      <form method="dialog" className="dialog-close">
        <button className="button outline" aria-label="Close event details" autoFocus><X aria-hidden="true" /></button>
      </form>
      <EventDetailContent event={event} registerUrl={preview ? undefined : urls.register + "?event=" + encodeURIComponent(event.id)} />
    </div>
  </dialog>;
}

export function EventDetail({ event, registerUrl }) {
  return <main className="standalone-details">
    <div className="actions">
      <a href={urls.home}>Back to events</a>
      <StaffDashboardLink />
    </div>
    <article className="panel event-detail-card">
      <EventDetailContent event={event} registerUrl={registerUrl} />
    </article>
  </main>;
}

import React, { useState } from "react";
import { Activity, CalendarDays, MapPin, TicketCheck, ArrowRight, Eye, EyeOff } from "lucide-react";
import { urls, localDate, localTime } from "./runtime";

export function schedule(event) {
  const start = new Date(event.startsAt);
  const end = new Date(event.endsAt);
  const date = localDate.format(start);
  const endDate = localDate.format(end);
  return [date, localTime.format(start) + " – " + (date === endDate ? "" : endDate + " · ") + localTime.format(end)].join(" · ");
}

export function Brand({ href = urls.home }) {
  return <a className="brand" href={href}>
    <span className="brand-icon"><TicketCheck aria-hidden="true" /></span>
    <span>Eventora <small>EVENT OPERATIONS</small></span>
  </a>;
}

export function EventDetails({ event, showTimezone = false }) {
  return <div className="event-details">
    <p><CalendarDays aria-hidden="true" />{schedule(event)}{showTimezone && " (Cebu time)"}</p>
    <p><MapPin aria-hidden="true" />{event.venue}</p>
  </div>;
}

export function AuthLayout({ children, featured, login, topAction, preview }) {
  return <div className="auth-layout">
    <aside className="auth-side">
      <Brand />
      <div className="auth-story"> {preview ?? <>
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

export function Errors({ errors, field }) {
  return errors[field]?.length ? <ul className="errors" id={field + "-errors"}>
    {errors[field].map((message) => <li key={message}>{message}</li>)}
  </ul> : null;
}

export function Field({ errors, name, label, help, type, ...input }) {
  const [passwordVisible, setPasswordVisible] = useState(false);
  const password = type === "password";
  const invalid = Boolean(errors[name]?.length);
  const descriptionIds = [invalid && name + "-errors", help && name + "-help"].filter(Boolean).join(" ");
  const control = <input {...input} type={password && passwordVisible ? "text" : type} id={name} name={name}
    required aria-invalid={invalid || undefined} aria-describedby={descriptionIds || undefined} />;
  return <div className="field">
    <label htmlFor={name}>{label}</label>
    {password ? <div className="password-control">
      {control}
      <button className="password-toggle" type="button" aria-controls={name}
        aria-label={(passwordVisible ? "Hide " : "Show ") + label.toLowerCase()}
        onClick={() => setPasswordVisible((visible) => !visible)}>
        {passwordVisible ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
      </button>
    </div> : control}
    {help && <small id={name + "-help"}>{help}</small>}
    <Errors errors={errors} field={name} />
  </div>;
}

export function Csrf() {
  return <input type="hidden" name="csrfmiddlewaretoken" value={urls.csrf} />;
}

export function FormTitle({ icon: Icon, label, title, description }) {
  return <>
    <span className="symbol"><Icon aria-hidden="true" /></span>
    <p className="eyebrow accent">{label}</p>
    <h1>{title}</h1>
    {description && <p className="muted">{description}</p>}
  </>;
}

export function Submit({ children, disabled }) {
  return <button className="button submit" disabled={disabled}>{children}<ArrowRight aria-hidden="true" /></button>;
}

export function Tag({ status, tone }) {
  return <span className={"tag " + (tone || (status === "Checked in" ? "green" : status === "Full" ? "amber" : ""))}>{status}</span>;
}

const confettiColors = ["#198754", "#edaa3c", "#4c83cf", "#bd68a0", "#5ebda0"];

export function Confetti({ continuous = false, paused = false }) {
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

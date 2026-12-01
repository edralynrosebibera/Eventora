import React from "react";
import { createRoot } from "react-dom/client";
import { AttendeeAccount, AttendeeSignup, EventDetail, Feed, Register } from "./attendee/screens";
import { Dashboard, Login } from "./staff/screens";
import { root, urls } from "./shared/runtime";
import "./css/shared.css";
import "./css/staff.css";
import "./css/attendee.css";

const props = JSON.parse(document.getElementById("eventora-props").textContent);
const Screen = {
  eventDetail: EventDetail,
  login: Login, register: Register, dashboard: Dashboard,
  attendeeLogin: AttendeeAccount, attendeeSignup: AttendeeSignup, feed: Feed,
}[urls.screen];
createRoot(root).render(<Screen {...props} />);

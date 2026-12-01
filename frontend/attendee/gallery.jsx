import React, { useRef, useState } from "react";
import { urls } from "../shared/runtime";

export function EventGallery({ event }) {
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

export function EventPreview({ event }) {
  return <div className="event-preview">
    <EventGallery key={event.id} event={event} />
    {event.description && <p>{event.description}</p>}
  </div>;
}

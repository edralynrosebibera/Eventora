import React, { useRef, useState } from "react";
import { CalendarDays } from "lucide-react";
import { urls } from "../shared/runtime";

function GalleryPhoto({ photo, alt, eager }) {
  const [source, setSource] = useState(photo);
  if (!source) return <div className="gallery-placeholder"><CalendarDays aria-hidden="true" /><span>Photo unavailable</span></div>;
  return <img src={source} alt={source === urls.eventImage ? "" : alt} width="1200" height="800"
    loading={eager ? undefined : "lazy"} onError={() => setSource(source === urls.eventImage ? null : urls.eventImage)} />;
}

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
      {photos.map((photo, position) => <GalleryPhoto key={photo} photo={photo}
        alt={event.title + " photo " + (position + 1)} eager={position === 0} />)}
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

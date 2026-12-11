# Downtown page — booking UX benchmark (25 Nov 2026)

Sources reviewed (public summaries; Baymard detail is paywalled):
- Baymard — Travel accommodations UX research: https://baymard.com/research/travel-accommodations · booking search: https://baymard.com/research-articles/travel-accommodations-booking-search · date-picker examples (Booking.com, Hyatt, Best Western): https://baymard.com/ecommerce-design-examples/date-picker
- Inviqa — hotel website pain points: https://inviqa.com/blog/common-hotel-website-pain-points-and-how-fix-them
- RMS Cloud — hotel website examples (calendar speed, sticky mobile CTA): https://www.rmscloud.com/blog/hotel-website-examples
- Airbnb flexible dates (500M+ flexible searches): https://www.hospitalitynet.org/news/4105817.html · https://skift.com/2021/02/24/airbnb-follows-hotel-model-to-search-rate-changes-for-different-dates/
- Guesty / Cloudbeds aparthotel pages (ops context): https://www.guesty.com/solutions/business-type/aparthotel/

| Pattern seen on the platforms | Applied on the DHB Downtown page |
|---|---|
| Dates first: search form (dates → guests) is the entry point (Baymard, Booking.com) | Sticky booking bar under the hero: dates + guests + "Show units" |
| The calendar must show what is bookable, or users go check elsewhere (Baymard date-picker study) | Each night in the calendar shows an availability dot (many / few / full) for the guest count and type filter |
| Availability + price per room type in one view (Inviqa) | Each unit-type card shows "X free of N" for the chosen nights, a bar, and the unit list with free/booked state; price slot "from" ready for phase 3 |
| Flexible / nearby dates (Airbnb flexible search, Google-Flights style date shifts) | When a type is full, the card suggests the closest shift (±1–3 days, same length) that has a free unit |
| Simple rate naming, no confusing rate variants (Baymard, Sohotel example) | One "from" price per type, no rate plans on this page |
| Sticky Book CTA on mobile (RMS Cloud) | Bottom sheet bar on phones: nights · guests · free count · Request |
| Fast calendar (<2 s) or guests go back to OTAs (RMS Cloud) | No booking-widget plugin; vanilla JS calendar, availability fetched once per page (phase 2 endpoint) |
| Shareable searches | Dates, guests and type are kept in the URL (?in=&out=&g=&t=) |
| Unit choice (Airbnb listing-level, hotel room-type level) | Type-level by default; optional exact unit via chips or the building map |

Libraries used: GSAP 3.12.5 (core, ScrollTrigger, Flip), Lenis 1.1.13 (smooth scroll, same as /menu/), Intl.DateTimeFormat for EN/AR dates. Local copies in `Website/_lib/`.

# Events App (Campania)

A mobile-first product for discovering local music events in Campania, Italy. Consumers browse events on a map; Venue Managers publish events through a web portal; an ingestion pipeline imports events from external sources.

## Language

**Consumer**:
A person who uses the product to discover music **Events** in Campania. A Consumer can browse without an account and must register to save **Events**.
_Avoid_: user, customer, visitor

**Venue Manager**:
A person authorized to manage a **Venue** profile and submit or publish **Events** for that **Venue**. A Venue Manager signs up in the web portal and must be approved by an admin before publishing for a **Venue**.
_Avoid_: promoter, owner, organizer

**Venue**:
A physical place in Campania where music **Events** happen (e.g. club, bar, theatre, arena, outdoor space). A Venue has a reusable canonical profile that **Events** and **Source Listings** can be linked to.
_Avoid_: location, place

**Event**:
A music happening at a **Venue** at a specific date and time, such as a concert, DJ set, live band, or acoustic bar gig. An Event has a lifecycle status (e.g. scheduled, cancelled, postponed, sold out, ended).
_Avoid_: show, gig (use only informally), listing

**Source Listing**:
A source-specific record of an **Event** received from a **Venue Manager** submission, a manual admin entry, or an external platform import (e.g. TicketOne, Eventbrite).
_Avoid_: scraped event, raw event, import

**Canonical Event**:
The single **Event** shown to **Consumers** after one or more matching **Source Listings** are merged.
_Avoid_: master event, deduped event

**Ticket Link**:
An outbound link from a **Canonical Event** to an external site where a Consumer can buy tickets or view official event information.
_Avoid_: affiliate link, booking link

**Saved Event**:
A **Canonical Event** bookmarked by a registered **Consumer**.
_Avoid_: favorite, like, wishlist

**Followed Venue**:
A **Venue** that a registered **Consumer** chooses to follow in order to keep track of its future **Events**.
_Avoid_: favorite venue, subscribed venue

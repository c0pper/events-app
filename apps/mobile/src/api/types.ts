/** JSON payloads returned by the public events API. */

export interface TicketLinkDTO {
  id: string;
  url: string;
  label: string | null;
  source: string | null;
  is_primary: boolean;
}

export interface VenueDTO {
  id: string;
  name: string;
  address: string | null;
  city: string | null;
  province: string | null;
  region: string;
  country: string;
  verification: string;
  latitude: number | null;
  longitude: number | null;
}

export interface EventDTO {
  id: string;
  venue_id: string;
  venue: VenueDTO | null;
  title: string;
  description: string | null;
  category: string;
  starts_at: string;
  ends_at: string | null;
  lineup_text: string | null;
  price_type: 'free' | 'paid';
  price_min: string | number | null;
  price_max: string | number | null;
  price_note: string | null;
  image_url: string | null;
  status: string;
  ticket_links: TicketLinkDTO[];
}

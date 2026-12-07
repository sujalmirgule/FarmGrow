# FarmGrow — Farmer-Side MVP Specification

## 1. Product purpose

FarmGrow helps fruit and vegetable farmers reduce post-harvest loss by giving them three practical paths after harvest:

1. publish available produce so verified traders can discover it;
2. find and negotiate against verified trader requirements; and
3. find and request nearby cold storage before produce perishes.

This document defines the **farmer experience only**. Trader, cold-storage-manager, and admin capabilities exist only where they are required to make the farmer workflow work.

## 2. Strict MVP boundaries

### In scope

- Role selection at sign-up/onboarding: Farmer, Trader, or Cold Storage Manager.
- Farmer dashboard, profile, notifications, harvest listings, buyer requirements, offers/deals, cold-storage discovery and booking requests.
- Verified trader requirements and verified cold-storage facilities.
- An in-app, farmer-only AI assistant with suggested questions and optional voice input.
- English plus the selected local language where available.

### Explicitly out of scope — remove or do not build

- Market-price pages, price feeds, price forecasts, or price recommendations.
- Sell-vs-store calculator or any other calculator.
- Farmer groups, collaboration, collective orders, pools, shared bids, or multi-farmer applications for one trade.
- Payments, escrow, delivery tracking, logistics booking, and dispute resolution.
- Open public contact details before a deal is accepted.

## 3. User roles and access rules

| Role | Needed for the farmer MVP | Cannot do |
| --- | --- | --- |
| Farmer | Create own produce listings; browse requirements; make, accept, reject, or counter offers; find/request storage; see own deals and notifications; use farmer AI | See another farmer's private details or contact a trader before a deal |
| Trader | Publish purchase requirements; receive/respond to farmer offers; see accepted deals | Publish on behalf of a farmer; see farmer contact details before a deal |
| Cold Storage Manager | Maintain facility, chambers/capacity, crop suitability, price/rate, location, and approve/reject booking requests | Access farmer deals or private negotiation details |
| Admin | Verify/suspend traders and storage facilities; moderate listings if required | Change deal terms or impersonate a user |

Only active, verified traders may publish requirements. Only approved storage facilities appear in farmer search. A farmer may browse with an active account; profile completion is required before publishing a listing, making an offer, or requesting storage.

## 4. End-to-end farmer journeys

### A. Entry, authentication, and onboarding

1. The landing page explains the value proposition: sell produce to more buyers, respond to real demand, and locate nearby cold storage.
2. It has clear **Log in** and **Sign up** actions.
3. After authentication, present role cards: **Farmer**, **Trader**, **Cold Storage Manager**. This may happen at sign-up, or immediately after first log-in if no role has been chosen.
4. A farmer completes a concise profile: name, mobile number, village, district, pincode/location, preferred language, and main crops (optional). Do not request Aadhaar or unnecessary sensitive information.
5. Send the farmer to the farmer dashboard.

### B. Publish harvest / produce listing

The farmer can use **Post produce** from the dashboard and My Produce page.

Required listing fields:

- crop/vegetable or fruit;
- variety (optional);
- grade/quality;
- quantity and unit (store canonically in kg; display kg/quintal consistently);
- available-from and available-until dates;
- farm pickup village/location and district;
- asking price per quintal, or “price negotiable”;
- optional notes; three distinct photos of the actual produce lot (overall view, another angle showing the stack/quantity, and a close view of condition); and one separate selfie showing the farmer with the goods.

Behaviour:

- The farmer can save a draft, publish, edit an active listing, pause it, or mark it sold/withdrawn.
- Published listings are visible to verified traders using FarmGrow.
- Preview/replace uploads before publishing. Produce photos appear to authenticated verified traders; the selfie is visible only to the farmer and authorized admin reviewers unless the farmer opts to share it. Drafts may lack photos, but cannot publish or receive new offers until complete. A material change to the lot or quantity requires refreshed photos. Validate image type/size, scan uploads, remove location metadata, and restrict private image URLs. Photos do not verify claimed quantity or quality.
- Show a clear status: Draft, Active, Partially committed, Sold, Paused, Expired.
- Never allow accepted quantities to exceed the remaining available quantity.

### C. Browse trader demand and send an offer

The **Buyer Requirements** page shows only open requirements from verified traders. It supports filters for crop, district/distance, quantity, and required date window.

Each requirement card shows crop, grade, requested quantity, target price or negotiable label, delivery/pickup location, required date, and time remaining. It must not disclose the trader's phone number before a deal.

When a farmer chooses **Make offer**:

1. Show a prefilled offer form linked to the selected requirement and one of the farmer's active listings of the same crop.
2. The farmer enters offered quantity, price, delivery/pickup date, and a short message/terms.
3. Validate that the offer quantity is no more than the uncommitted quantity of that listing.
4. Submit the offer to the trader and create an in-app notification for both parties.
5. If the farmer has no compatible active listing, offer a direct **Create a [crop] listing** path before returning to the offer form.

### D. Offer and negotiation policy

An offer is a private negotiation between exactly one farmer and one trader, linked to one listing and optionally one trader requirement. There are no collective or multi-farmer negotiations.

Offer rules:

- Revision 1 is the original offer.
- Only the party who did **not** make the latest proposal can respond.
- The other party may accept, reject, or counter the latest terms.
- Allow at most **three counter-offers total** after the original offer (therefore a maximum of four revisions). The UI must show `Counter-offers remaining: 3/2/1/0`.
- When no counters remain, the recipient can only accept or reject the latest terms.
- A counter extends the expiry period; an expired, rejected, withdrawn, or accepted offer cannot be changed.
- Preserve an immutable, timestamped history of all revisions: proposer, quantity, price, date, message, and revision number.
- A user may withdraw only the latest proposal they submitted while it is still open.
- A farmer cannot offer more quantity than is available on the linked listing; re-check this transactionally at acceptance.

### E. Acceptance, deals, and contact sharing

When either party accepts the latest proposal:

1. Atomically create a Deal and reserve the accepted quantity on the listing.
2. Mark the offer Accepted; prevent further responses.
3. Create notifications for both farmer and trader saying that the deal was accepted.
4. Reveal each party's agreed contact details only inside the accepted Deal detail and the associated acceptance notification. Before acceptance, show no direct phone/email contact.
5. Display the deal in **My Deals** with crop, quantity, agreed price, expected date, counterpart name, contact number, and deal status. Provide a simple deal-specific message thread after acceptance, visible only to the farmer and trader in that deal.

FarmGrow records an agreement only. It does not guarantee quality, delivery, payment, or fulfilment. Show this concise disclaimer on offer confirmation and deal pages.

After a produce deal or storage booking is completed, the farmer can rate the trader or operator once per transaction, within 30 days; the counterparty can rate the farmer. Show an average out of five stars and review count on profiles and cards, or “New — no ratings yet.” A written comment is optional. No rating is allowed for an open, rejected, or cancelled transaction. Reviews can be reported to admin; hidden reviews are excluded from the server-calculated average. Do not show reviewer contacts or private deal terms.

### F. Cold-storage discovery and request

The **Cold Storage Near Me** page is farmer-first:

- Default results use the farmer's saved location/district; permit a district, pincode, distance-radius, crop, and availability-date filter.
- Display map and list views. If precise coordinates are unavailable, use a district/location list rather than pretending the distance is exact.
- Every facility card shows name, verified badge, address/distance, storage type, supported crops, temperature range, available capacity, capacity unit, estimated price/rate and billing unit, contact policy, and next available date.
- Do not show unapproved facilities.

The booking-request form collects facility/chamber, crop, quantity, desired start and end dates, and optional handling notes. The farmer may also post an open Storage Need with crop, quantity, preferred location and dates, so approved operators can propose a facility and terms. A direct request at advertised terms is confirmed by operator approval; a revised or open-need proposal requires the farmer's explicit acceptance. Show Request sent, Proposed, Confirmed, Rejected, Cancelled, Active, and Completed states. Capacity is reserved only upon confirmation, and contact details are shared only within that confirmed booking.

### G. Dashboard, notifications, and profile

The farmer dashboard contains:

- short greeting and the most important next action;
- counts for Active Produce Listings, Open Offers, Accepted Deals, and Storage Requests;
- recent offers requiring a response;
- recent notifications;
- quick actions: Post Produce, Browse Buyer Requirements, Find Cold Storage.

Notifications are in-app and may be emailed after user consent. Required types: offer received, counter received, offer accepted/rejected/expired, storage request approved/rejected, and relevant listing expiry reminder. A notification deep-links to the relevant item and supports mark-read/mark-all-read.

Profile settings let the farmer edit display name, phone, location, preferred language, crops, and notification preferences. Validate phone numbers and require an explicit save confirmation.

### H. Farmer AI assistant and voice input

Place a floating circular AI avatar in the lower-right corner on farmer pages. It opens a small chat panel; a full Assistant page is optional, but the floating entry point is required.

The assistant must be **farmer-scoped**. It may answer:

- how to publish produce, make an offer, reply to an offer, find storage, manage a booking, read notifications, and edit a profile;
- read-only questions about the farmer's own listings, offers, deals, and booking requests;
- general, clearly-labelled post-harvest handling and storage-practice guidance when backed by curated content.

It must not:

- provide price predictions, market-price advice, financial, legal, medical, or pesticide-dosage advice;
- reveal data belonging to another user or use data outside the farmer's authorized records;
- submit listings, offers, acceptances, or storage requests without an explicit user confirmation in the normal UI.

Show suggested prompts such as “How do I post my tomatoes?”, “Which buyer requests match my produce?”, “Explain my pending offer”, and “Find storage near me.” Voice input is an optional transcription convenience: show recording state, allow the farmer to review/edit the transcript, and require the same explicit Send action. Do not retain raw audio by default.

## 5. Minimum data model

| Entity | Essential fields |
| --- | --- |
| User/Profile | id, role, name, phone, district, location/pincode, language, active status |
| ProduceListing | farmer_id, crop, variety, grade, total_qty_kg, committed_qty_kg, asking_price, negotiable, availability dates, pickup location, status |
| BuyerRequirement | trader_id, crop, grade, required_qty_kg, target_price/negotiable, location, date window, status, verified-trader constraint |
| Offer | listing_id, requirement_id nullable, farmer_id, trader_id, status, current_revision_no, counter_count (0–3), last_actor_id, expires_at |
| OfferRevision | offer_id, revision_no, proposed_by, qty_kg, price, date, message, created_at; immutable |
| Deal | accepted offer, farmer_id, trader_id, crop, qty, price, agreed date, status, accepted_at |
| StorageFacility/Chamber | manager_id, verification status, coordinates/address, crop support, capacity, available capacity, rate, unit |
| StorageRequest | farmer_id, facility/chamber, crop, quantity, dates, status, manager decision note |
| Notification | user_id, type, deep link, data payload, read_at, created_at |

## 6. Non-negotiable business and security rules

- Enforce role checks and ownership checks on every API, not only in the frontend.
- Use server-side transactions/locking for offer acceptance and storage capacity changes.
- Never trust client-calculated remaining quantity, counter count, permissions, verification, or contact visibility.
- Store money as decimal INR and quantity canonically in kg; format for display without changing meaning.
- Keep contact details private until a Deal exists and authorize Deal detail access only to its two parties.
- Rate-limit authentication, offer actions, booking requests, and AI requests; record audit events for acceptance, rejection, counter, and facility/trader verification.
- Provide accessible labels, keyboard support, useful empty/error states, mobile-first layouts, and localized user-facing copy.
- Use HTTPS, secure session/auth handling, input validation, authorization tests, and structured error messages. Do not log raw audio or unnecessary personal data.

## 7. Acceptance criteria

1. A new user can choose Farmer, complete profile setup, and reach a farmer dashboard.
2. A farmer can publish a produce listing and a verified trader can see it; an unverified trader cannot post a requirement or make an offer.
3. A farmer can filter open buyer requirements, create a compatible listing if necessary, and send an offer.
4. The two parties can negotiate with no more than three counters after the original offer; a fourth counter is rejected by the API and unavailable in the UI.
5. Accepting the latest offer creates one Deal, reduces only that listing's remaining quantity, notifies both parties, and reveals their contact details only in their Deal views.
6. A farmer can find only verified cold-storage facilities, filter them, submit a booking request, and receive the manager's decision as a notification.
7. The floating farmer AI assistant supports suggested prompts and reviewed voice transcription while respecting the stated scope and confirmation rule.
8. No navigation, route, API, database model, copy, or test exposes Market Prices, any calculator, collective pools, or farmer collaboration.
9. An active produce listing requires the three produce views and selfie; only completed transactions enable one review per counterparty.

## 8. Implementation prompt for Emergent

> Build FarmGrow as a production-quality, mobile-first marketplace for fruit and vegetable farmers. Prioritize the farmer-side MVP defined in `docs/FARMER_SIDE_MVP_SPEC.md`. The farmer must be able to sign up, choose the Farmer role, complete a profile, publish produce listings, browse verified trader purchase requirements, send/accept/reject/counter private offers, see accepted deals and contact details, find verified nearby cold storage, request a booking, manage notifications and profile settings, and use a farmer-only floating AI assistant with suggested prompts and reviewable voice transcription.
>
> Keep the role model: Farmer, Trader, Cold Storage Manager, Admin. Implement the minimum trader, storage-manager, and admin paths necessary to support the farmer flow; enforce role/ownership/verification on the server. Counter-offers are private and capped at exactly three counters after the original offer. Acceptance must be transactional: create a Deal, reserve listing quantity, notify both parties, and reveal contact details only to the two accepted counterparties.
>
> Explicitly remove or omit Market Prices, all calculators including Sell-vs-Store, collective supply/pools, farmer collaboration, and multi-farmer bids. Do not build payment, escrow, or logistics. Add responsive, accessible UX; useful empty/loading/error states; notification deep-links; API validation; authorization tests; and end-to-end coverage for the acceptance criteria in this specification.

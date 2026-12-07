# FarmGrow — Trader-Side MVP Specification

## Purpose and boundary

The trader finds current and upcoming fruit and vegetable supply, publishes buying requirements, negotiates directly with one farmer at a time, records accepted deals, and can request cold storage. This is the trader experience; the storage operator workflow will be specified separately.

Keep the shared MVP exclusions: market prices and forecasts, calculators, collective orders, farmer collaboration, payments, escrow, and logistics tracking. A posted target or offered price is a user's own proposed deal term, not a FarmGrow market-price feed.

## 1. Entry and business verification

After sign-up or first login, the user selects **Trader / Buyer** and completes a business profile: contact person and phone, business/trade name, GSTIN, business address, district/pincode, crops traded, and preferred language. Show the verification state clearly: **Pending review**, **Verified**, or **Rejected (with reason and correction path)**. The trader can view their own dashboard and browse supply while pending, but cannot publish a requirement or send an offer until verified. Do not imply that a syntactically valid GSTIN proves that this user owns the business.

For the MVP, require the GSTIN as requested and validate its structure on entry. An admin manually checks the GST portal's taxpayer record for GSTIN, legal/trade name, and active status, and records reviewer, timestamp, outcome, and reason. A corrected GSTIN or business name returns the account to Pending review. If FarmGrow later serves traders who are not GST registered, that mandatory-field policy will need an explicit product decision.

## 2. Trader dashboard

Show open buying requirements, offers awaiting the trader's response, accepted deals, upcoming supply of interest, and storage requests. Quick actions: **Post requirement**, **Find supply**, **View offers**, **Find cold storage**. Recent notifications link to the relevant requirement, offer, deal, or storage request. Empty states explain the next useful action.

## 3. Post and manage buying requirements

The trader creates a requirement with crop, optional variety, grade/quality, quantity, target price per quintal or negotiable flag, delivery or pickup district/location, required date window, expiry, and optional notes. A preview confirms exactly what farmers will see before publishing. Statuses: Draft, Open, Partially fulfilled, Fulfilled, Closed, Expired. The trader can edit a draft, close a requirement, or edit open terms without silently changing already sent offers or accepted deals. Farmers see only published, open requirements from verified traders. One requirement may receive separate offers from several farmers, but each offer and resulting deal remains a separate one-to-one negotiation; there is no pooled bid or collective commitment.

## 4. Find farmer supply

Use two clearly labelled tabs:

- **Available now:** active farmer produce listings, showing crop, variety, grade, remaining quantity, farmer's approximate location/district, asking price or negotiable label, availability window, required multi-angle produce photos, and farmer rating/count. The selfie with goods is private by default. Filter by crop, district, quantity, grade, and date. A verified trader can initiate an offer on an active listing.
- **Upcoming harvests:** farmer-declared future supply that the farmer explicitly made visible, showing crop, estimated quantity, district, and expected harvest window. Label all quantities/dates as farmer estimates. The trader may use this information to plan or publish a matching requirement; a binding offer must be linked to an active listing once produce is available. Do not expose private farm or contact details.

When the trader initiates an offer from an active listing, show a form with offered quantity, price per quintal, proposed pickup/delivery date, and message. The quantity cannot exceed remaining availability. The farmer receives a notification.

## 5. Offers and negotiation

The **Offers** inbox has **Needs my response**, **Waiting for farmer**, and **Closed** views. Each item shows crop, linked listing/requirement, latest quantity and price, expiry, status, and the number of counters remaining. Open a detail view to see the complete immutable revision history.

The shared rule in the farmer specification applies to both parties: the original proposal is revision 1; at most **three counter-offers total** may follow it; only the recipient of the latest proposal may accept, reject, or counter. A trader cannot counter their own latest proposal. After three counters, the recipient can accept or reject. Accepted, rejected, withdrawn, and expired offers are closed. The API must enforce these limits, including concurrent requests.

When a farmer sends or counters an offer, notify the trader. If the trader accepts the latest terms, create exactly one deal and reserve the listing quantity atomically. If the farmer accepts a trader proposal, the same result follows. Never reveal contact details in an open offer.

## 6. Orders & Deals

Use **Orders & Deals** as the trader-facing name for accepted agreements. A deal card shows crop, quantity, agreed price, pickup/delivery date, counterpart, status, and a link to its originating offer and revision history. The deal detail displays both parties' contact numbers after acceptance. Provide a simple deal-specific message thread for coordination after acceptance, with sender, timestamp, and unread state; this is communication between the two accepted counterparties only. Contact sharing and messages must be restricted to those two parties by the server. The parties may mark a deal In progress, Completed, or Cancelled with an auditable reason, without altering the original agreed terms. A deal records an agreement; FarmGrow does not process payment or guarantee fulfilment.

## 7. Cold storage for traders

The trader can use the same verified facility directory as the farmer: filter by district/pincode, crop suitability, dates, and capacity; inspect available capacity, rate and billing unit, location, storage type, and facility status; submit a direct storage request with crop, quantity, dates, and notes. The trader may also post an open Storage Need for approved operators to answer with facility-specific proposals. The operator may approve/reject a direct request or suggest revised terms; the trader explicitly accepts any revised or open-need proposal. Show request/proposal history and notifications. Availability and mutual contact sharing begin only after confirmation. The operator's facility-management screens are specified separately.

## 8. Trader AI and voice

A floating circular assistant opens a trader-specific chat panel. Suggested questions include “How do I post a requirement?”, “Show offers that need my reply”, “What supply is expected next week?”, and “How do I request cold storage?” It may explain trader features and read the trader's own requirements, offers, deals, and storage requests through authorized read-only tools. It must not expose another user's private information, invent market prices, or accept/send offers or requests without explicit UI confirmation. Voice input transcribes speech into editable text; the trader reviews it and presses Send. Show recording/error states and do not retain raw audio by default.

## 9. Business profile and notifications

The business profile lets the trader edit contact name, phone, address, district, traded crops, preferred language, and notification preferences. GSTIN or legal-name changes require another verification review. Show the verified state and last review date. Notifications cover new farmer offers, counters, accepted/rejected/expired offers, new deals/messages, requirement expiry, storage decisions, and verification outcomes. Support unread count, mark read, and deep links; optional email requires user preference.

Show the trader's average rating out of five and review count on their business profile and requirement cards, or “New — no ratings yet.” After a completed produce deal or storage booking, the trader may rate the farmer or operator once per transaction within 30 days, with an optional comment; the counterparty may rate the trader. Pending, rejected, and cancelled transactions are ineligible. Reviews may be reported to admin. Calculate the displayed average from visible eligible reviews on the server without exposing contact details or deal terms.

## 10. Core rules and acceptance checks

1. A new trader can register, enter GSTIN and business details, and see Pending review. An admin can verify against the official GST taxpayer search; only Verified unlocks requirement publishing and offers.
2. A verified trader can publish and close requirements; farmers can see only open verified requirements.
3. The trader can browse current active listings and separately view farmer-approved upcoming declarations. Upcoming estimates cannot be treated as confirmed stock.
4. Either side can start an offer from a compatible active listing, and the trader can accept, reject, or counter a farmer's latest proposal. A fourth counter fails at the server and is unavailable in the UI.
5. Acceptance creates one deal, reserves the correct quantity, notifies both parties, and reveals contact details and the deal message thread only to those parties.
6. A trader can find approved cold storage, request space, and view the operator's decision.
7. Trader AI and reviewed voice transcription operate only within the trader's authorized scope.
8. Verified traders can see the required produce-angle photos on active farmer listings, but cannot fetch the farmer's private selfie by default; ratings are restricted to completed transactions.

## GST automation decision

**Recommended MVP:** manual GST portal lookup by an admin, with local format validation and an auditable verification status. The official public taxpayer search shows legal/trade name and registration status, but its pre-login flow includes CAPTCHA. Do not automate that browser flow or treat a regex/checksum alone as business verification. If automated lookup becomes essential, evaluate a contracted GST Suvidha Provider or other authorized data provider, including API coverage, commercial terms, reliability, and permitted use. Even an active GST record does not by itself prove that the registering FarmGrow user represents that business.

## Emergent implementation prompt

> Implement the Trader side of FarmGrow according to `docs/TRADER_SIDE_MVP_SPEC.md` and keep it consistent with `docs/FARMER_SIDE_MVP_SPEC.md`. Include trader onboarding and GSTIN collection with manual admin verification, dashboard, buying requirements, current and upcoming farmer supply, private one-to-one offers with a total maximum of three counters, accepted Orders & Deals with contact sharing and a deal-specific message thread, verified cold-storage discovery and requests, notifications, business profile, and a trader-scoped floating AI assistant with editable voice transcription. Enforce verification, ownership, counter limits, quantities, and contact visibility in the backend. Keep market-price feeds, calculators, collective supply, payments, and logistics out of scope. Test the acceptance checks above.

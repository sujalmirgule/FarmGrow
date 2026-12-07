# FarmGrow — Cold Storage Operator MVP Specification

## Purpose and scope

Cold storage operators publish their facilities, capacity, supported produce, and rates; review storage requests from farmers and traders; and confirm storage agreements. Every role also has a dashboard, notifications, and a profile. This document defines only the operator experience and the minimum requester actions needed for it.

Use **Cold Storage Operator** as the user-facing role name (the existing code calls it `storage_manager`). Keep the shared exclusions: market-price feeds, calculators, collective trading, payments, escrow, and logistics tracking. A storage rate is the operator's own advertised price, not a produce market price.

## 1. Sign-up, profile, and facility approval

After authentication, the user chooses **Cold Storage Operator**. Onboarding collects operator/contact name, business name, phone, email, address, district/pincode, and preferred language. The operator can create a facility while the account is pending, but it is visible in farmer/trader search and able to confirm bookings only after admin approval. Show Pending, Approved, Rejected with reason, or Suspended. Material changes to facility identity, address, or ownership return the facility to review; ordinary capacity and rate updates do not silently alter accepted bookings.

The profile page lets the operator edit contact details, business details, language, and notification preferences and see the verification status. Account and facility status are distinct: one operator may manage more than one facility.

Show the operator's average rating out of five and review count on their profile and facility cards, or “New — no ratings yet.” After a completed storage booking, the operator and requester may rate each other once per booking within 30 days, with an optional comment. Pending, rejected, and cancelled bookings are ineligible. Reviews may be reported to admin. Calculate the displayed average from visible eligible reviews on the server without exposing private contacts or booking terms.

## 2. My Facilities and Pricing

Each facility has a management page with:

- facility name, full address, district/pincode, optional map pin, contact phone, and operating hours;
- facility type, supported fruits/vegetables, and storage conditions where known;
- one or more chambers/units with total capacity, available capacity, supported crops, and active/inactive state;
- transparent rate and billing unit (for example ₹ per tonne per month), minimum booking quantity/duration, and any clearly stated handling charges;
- photos and notes as optional fields;
- verification and publication status.

The operator can add, edit, pause, or unpublish a facility/chamber. Capacity visible to users must account for confirmed reservations for the requested dates and stock already received; it must not be a manually typed number that can silently overbook. Show the last capacity/rate update time. Save the rate and terms shown at request or confirmation as a snapshot on that booking so later edits do not change an agreed deal.

## 3. Two ways to receive demand

### A. Direct booking request against a facility

A farmer or trader selects a verified facility and submits crop, quantity, desired start/end dates, and optional handling notes. The operator's **Booking Requests** inbox shows requester type, crop, quantity, dates, facility/chamber, estimated cost based on the published rate, and request time. Operator actions: **Approve at displayed terms**, **Reject with reason**, or **Propose revised terms** (capacity/date/rate) if the original request cannot be met. The requester must explicitly accept a revised proposal before it becomes confirmed. A direct approval confirms a request made against the advertised terms.

### B. Open storage need posted by a farmer or trader

A farmer/trader can alternatively post a **Storage Need** without selecting a facility: crop, quantity, preferred district, earliest start, expected end or duration, required storage conditions if known, and optional budget/notes. Approved operators with suitable facilities can browse or receive matches and send a proposal tied to a specific facility/chamber, quantity, dates, rate, billing unit, and any charges. The requester accepts or declines a proposal. Other operators' proposals are private; one need may receive several independent proposals, but only the accepted quantity/dates can be reserved. A requester can close or expire the post.

This open need board is an explicit new MVP requirement. It should not be confused with trader buying requirements, which concern purchasing produce.

## 4. Confirmation, contact, and storage deal

Before confirmation, the operator and requester can exchange messages inside the particular request/proposal thread to clarify storage details, without exposing phone/email. When the operator directly approves a request at the published terms, or the requester accepts a revised/open-need proposal:

1. Recheck facility approval, crop suitability, dates, and capacity on the server.
2. Atomically reserve capacity for that date range and create one **Storage Deal / Confirmed Booking** with a snapshot of quantity, rate, unit, dates, facility, and charges.
3. Notify both parties and reveal their contact details only within that confirmed booking and its confirmation notification.
4. Allow deal-specific messages and display Requested/Proposed, Confirmed, Active, Completed, Cancelled, or Rejected as appropriate.

Only the booking parties and the owning operator can view its private thread/contact information. A cancellation records actor, time, and reason and frees future reserved capacity according to the booking state. Do not promise payment, transport, or produce preservation as a platform guarantee.

## 5. Operator dashboard, notifications, and profile

The dashboard shows number of approved facilities, available capacity for the selected dates, requests awaiting action, proposals awaiting requester decision, and confirmed/active bookings. Quick actions: **Manage Facilities**, **View Booking Requests**, **Browse Storage Needs**, **Update Pricing**. Recent activity links to the underlying item.

Notifications include new direct requests, matching open storage needs, requester messages, proposal acceptance/decline, booking confirmation/cancellation, facility approval/rejection, and upcoming booking start/end. Provide unread count, mark read, and deep links. Optional email respects preferences. The business profile and settings remain reachable from every operator page.

## 6. Minimum data and server rules

| Record | Essential fields |
| --- | --- |
| Operator profile | user id, business/contact name, phone, address, district, language, status |
| Facility | operator id, name, address/location, type, supported crops, verification/publication status |
| Chamber | facility id, total capacity kg, crop suitability, conditions, status |
| Rate | facility/chamber id, amount INR, unit, minimums, extra charges, effective time |
| Direct booking request | requester id/role, facility/chamber, crop, quantity kg, dates, notes, rate snapshot, status |
| Open storage need | requester id/role, crop, quantity kg, location, date window, conditions, status/expiry |
| Storage proposal | need/request id, operator/facility/chamber, quantity, dates, rate/charges snapshot, message, status/expiry |
| Confirmed storage deal | accepted request/proposal, both parties, capacity reservation, terms snapshot, status, timestamps |
| Thread/notification | booking or proposal id, sender/recipient, content/event, timestamp, read state |

Enforce facility ownership, role checks, approval status, message access, and contact visibility in the API. Capacity checks and reservation must be transactional across overlapping dates, including simultaneous approvals. Use canonical kg for capacity/quantity and clearly display tonne conversions and rate units. An operator cannot approve more capacity than remains available. No user can confirm their own revised proposal on behalf of the other party.

## 7. Acceptance criteria

1. An operator can register, complete a profile, create a facility and rate, and see its pending status; the facility becomes searchable only after admin approval.
2. Farmers and traders can see an approved facility's capacity and rate for chosen dates and submit a direct request.
3. The operator can approve or reject a direct request, or propose revised terms requiring requester acceptance.
4. Farmers and traders can publish an open storage need; an approved operator can respond with a facility-specific proposal; the requester can accept or decline.
5. Confirmation creates exactly one booking, reserves capacity atomically, snapshots the agreed rate/terms, and shares contact details only with its parties.
6. The operator can see booking status, messages, notifications, and profile settings. A concurrent overbooking attempt fails cleanly.
7. A completed booking allows one rating per side; facility cards display the operator's average and review count or an unrated state.

## Emergent implementation prompt

> Implement the Cold Storage Operator side of FarmGrow according to `docs/COLD_STORAGE_OPERATOR_MVP_SPEC.md`, aligned with the farmer and trader specifications. Include onboarding/profile, admin-approved facilities and chambers, crop suitability, date-aware available capacity, transparent pricing, direct booking requests, open storage-need posts from farmers/traders, operator proposals, confirmations, booking-specific messages, contact release on confirmation, dashboard, and notifications. Approval at advertised terms confirms a direct request; revised terms and proposals on open needs require explicit requester acceptance. Enforce ownership, approval, privacy, and atomic capacity reservation in the backend. Do not add market-price feeds, calculators, collective trading, payment, or logistics tracking. Test every acceptance criterion.

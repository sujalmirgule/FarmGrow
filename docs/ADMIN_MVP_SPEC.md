# FarmGrow — Admin MVP Specification

## Purpose

The admin runs and monitors FarmGrow across farmers, traders, and cold storage operators. The admin can verify businesses and facilities, track activity and failures, review reports, and take recorded corrective action. This is an operational role, not a marketplace participant. Every admin page must be accessible only to authorized admin accounts.

The shared MVP exclusions still apply: no market-price feed or editor, calculator, collective trading, payment management, escrow, or logistics dispatch.

## 1. Admin access and layout

The admin page is reached directly by URL at `/admin` (with child pages under `/admin/*`). It is not an option in the public Farmer / Trader / Cold Storage Operator role selection. An authorized admin who opens the URL sees the admin dashboard; an unauthenticated visitor is sent to sign-in and then back to the requested admin URL; a signed-in non-admin sees Access denied and cannot load admin data. The URL being known is not permission to enter.

Admins are assigned by a secure bootstrap or another authorized admin. Require strong authentication and a separate admin authorization check on every API. Use an admin shell with Overview, Verification Queue, Users, Produce & Buying Requirements, Offers & Deals, Storage, Reports, Audit Log, Notifications, and Profile. Show the current environment if demo data exists, so test records are never confused with live records.

## 2. Overview dashboard

Show actionable counts for pending trader reviews, pending facility reviews, reports awaiting review, active farmers/traders/operators, active produce listings and buyer requirements, open offers, accepted produce deals, pending storage requests/proposals, confirmed storage bookings, and failed jobs or notification delivery. Show trends over a selected date range and recent activity. Each count must link to a filtered list. Separate aggregate activity from action queues; a metric alone is not a substitute for reviewing the underlying record.

## 3. Verification queue

### Trader review

Display submitted business name, GSTIN, contact details, address, submission date, current state, and prior decisions. The reviewer checks the official GST taxpayer record for GSTIN, legal/trade name, and status, then records **Verify** or **Reject / Request correction** with reviewer, timestamp, and reason. A format-valid GSTIN alone must not mark the trader verified. A changed GSTIN or legal business name returns the trader to review. Only verified traders may publish buying requirements or send offers.

### Cold storage facility review

Display operator identity, facility address/map point, supported crops, capacity/chambers, published rate/unit, photos if provided, and prior decisions. The admin can Approve, Reject with reason, or Suspend an approved facility. Pending/rejected/suspended facilities must not appear as bookable search results; existing confirmed bookings remain visible to their parties and flagged for operational follow-up. A material change to facility identity, location, or ownership triggers review again. Notify the operator of each decision.

## 4. User management

Search/filter users by role, district, account status, verification status, and creation date. View relevant profile and activity summary. The admin can suspend/reactivate accounts with a reason and audit record. Suspending stops new listings, offers, proposals, and booking actions, but does not erase existing deals or bookings. Role changes require an explicit confirmation and audit entry; changing a user into an admin should require a higher privilege or a separately protected action. No admin may impersonate users or view passwords, auth tokens, or raw voice recordings.

## 5. Marketplace oversight

Provide read-only filtered tables and detail pages for farmer produce listings and future harvest declarations, trader buying requirements, offers with revision counts/status, and accepted produce deals. Show owner, crop, quantity, dates, status, creation/update time, and links between related records. Admin actions are limited to hiding or restoring an unsafe or fraudulent public listing/requirement, closing an invalid open item, or restricting an account after review, each with a reason and notification. The admin must not edit price, quantity, or terms of a private offer or accepted deal, and must not accept an offer for either party.

For dispute or abuse reports, allow an admin to review the specific reported record and relevant thread only when needed, recording who accessed it and why. Routine dashboards should use statuses and aggregate counts rather than exposing all private messages and contact details.

## 6. Cold storage oversight

Show all facilities with approval state, operator, location, capacity, published rate, and last update. Show direct booking requests, open Storage Needs, operator proposals, and confirmed bookings with date window, quantity, facility, and status. Highlight overbooking conflicts, stale availability, rejected requests, cancellations, and suspended facilities with active bookings. Admins may suspend a facility or account and flag affected parties; they cannot approve a booking or accept a proposal on behalf of an operator or requester. Preserve agreed rate and terms snapshots.

## 7. Reports and operational health

Provide an in-app **Report a problem** action on relevant listing, offer/deal, facility, booking, and message screens. The report includes category, related record, description, reporter, created time, and state: New, Reviewing, Resolved, or Dismissed. The admin can assign/review, record notes, take an allowed moderation action, and close the report. Notify the reporter when resolved, without disclosing another user's private information.

Include reported ratings and misleading listing photos in this queue. Admin may inspect a listing's private farmer selfie for authenticity review and hide abusive reviews or misleading listings with a recorded reason; admin cannot invent or edit a user's rating. Hidden reviews are excluded from the displayed average.

Track backend errors, failed scheduled jobs, failed email/notification deliveries, and unusual repeated actions through an operational health panel or connected logs. Show the last successful run and failure reason. Retrying a failed notification or job must be controlled and idempotent so it cannot duplicate deals, bookings, or messages.

## 8. Audit log, notifications, and admin profile

The append-only audit log records actor, action, target type/id, timestamp, reason, and before/after status for verification, suspension, moderation, role changes, offer acceptance, and booking confirmation/cancellation. Search by actor, target, event, and date. Admins cannot edit or delete audit entries through the UI. Avoid storing unnecessary sensitive content in the log.

Admin notifications cover pending verification, new high-priority reports, suspended facilities with active bookings, capacity conflicts, and important system failures. Support unread count and deep links. Admin profile supports name, preferred language, notification preferences, and account security settings; admin role changes are not self-service.

## 9. Rules and acceptance criteria

1. An authorized admin can open `/admin` directly and see the dashboard without choosing an admin role on the public site. An unauthenticated user is redirected to sign-in; a signed-in non-admin gets Access denied and cannot access admin APIs, even by entering the URL directly.
2. An admin can review a trader's GSTIN/business details, record a decision and reason, and the resulting trader permissions update immediately.
3. An admin can approve/reject/suspend a facility, and only approved facilities are available for new booking requests or proposals.
4. The overview counts link to accurate filtered records across all three user roles and their produce/storage workflows.
5. An admin can search users and suspend an account without deleting its prior agreements, and cannot silently alter accepted deal terms.
6. A user can report a problem; an admin can review and resolve it with a recorded action.
7. Verification, moderation, role/status changes, offer acceptance, and storage confirmation appear in the audit log with actor and timestamp.
8. Private conversations and contact details are not broadly exposed in dashboards; access for a specific report is attributable to the reviewing admin.

## Emergent implementation prompt

> Implement the Admin side of FarmGrow according to `docs/ADMIN_MVP_SPEC.md`, aligned with the Farmer, Trader, and Cold Storage Operator specifications. Make the admin dashboard directly reachable at `/admin` for authorized admins, without an Admin card in public role selection; redirect unauthenticated visitors to sign-in and deny signed-in non-admins. Include a linked operational dashboard, manual trader GSTIN verification, facility approval, user management, searchable oversight of listings/requirements/offers/deals/storage needs/proposals/bookings, report handling, audit log, notifications, and profile. Enforce all admin permissions on the server. Record reasons and actor/timestamps for decisions. Do not let admins impersonate marketplace users or alter agreed deal terms. Keep the shared MVP exclusions in place and test the listed acceptance criteria.

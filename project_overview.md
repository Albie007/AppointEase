# Project Overview

## Project Purpose

This project is a multi-role Django web application for online appointment booking between end users and verified service providers.

Based on the code, the main problem it solves is:

- letting users discover providers by category
- letting providers define recurring working schedules and offer bookable services
- letting users book specific time slots
- letting providers and admins manage appointment status and provider verification

The branding in templates and setup script identifies the product as **AppointEase**.

The application is not limited to one domain. The seed data includes categories such as medical consultation, dental care, legal advisory, fitness and wellness, beauty and salon, and home services.

## Stakeholders / User Roles

The custom user model defines three roles in [`accounts/models.py`](e:\Appointment booking system\accounts\models.py):

- `ADMIN`
- `PROVIDER`
- `USER`

### 1. Regular User

Regular users are customers who browse providers and book appointments.

### 2. Service Provider

Providers register separately, submit a profile and verification document, wait for admin approval, define schedules, publish services, and manage incoming appointments.

### 3. Admin

Admins oversee the whole platform through a custom admin dashboard. They manage users, providers, categories, and appointments. They also approve or reject provider verification.

## Features By Role

### Public / Unauthenticated Visitors

- View the public home page
- See featured active service categories
- See featured approved providers
- Browse active service categories
- View providers inside a category
- Register as a regular user
- Register as a provider
- Log in as user/admin
- Log in through a dedicated provider login page

### Regular User Features

- User registration with username, email, phone, and password
- Login with username or email
- User dashboard with appointment statistics
- Edit profile including profile picture
- Browse approved providers
- Filter providers by category
- Search providers by username
- Open provider detail pages
- Pick a date to view available generated slots
- View a provider's services
- Book an appointment for a specific slot and service
- Add optional booking notes
- View all personal appointments with status filtering
- Cancel future pending/approved appointments before the appointment start time

### Service Provider Features

- Provider registration with professional details, service category, optional profile image, and verification document
- Provider pending page while awaiting approval
- Provider profile setup/editing
- Provider dashboard with stats for appointments, services, and availability
- Create and maintain recurring weekly schedule
- Choose working days, start time, end time, slot duration, maximum appointments per day, and schedule active state
- See a preview of generated slots for the next 7 days
- Manage services offered
- Create, edit, and delete provider services
- View appointment requests with status filtering
- Update appointment status to `APPROVED`, `REJECTED`, `COMPLETED`, or `CANCELLED`

Note: the old CRUD-style availability routes still exist, but they simply redirect to the newer schedule-management page. The actual active scheduling model is recurring schedule plus generated `AppointmentSlot` rows.

### Admin Features

- Custom admin dashboard instead of the stock `/admin/` flow
- Dashboard statistics for users, providers, categories, appointments, pending providers, suspended accounts, etc.
- View recent appointments
- View latest users
- View top categories by provider and appointment usage
- Browse all users with search, role filter, status filter, and pagination
- View user details and related appointments
- Suspend or unsuspend non-superuser accounts
- Browse provider profiles with search, category filter, verification filter, and pagination
- View provider detail with appointments and slot statistics
- Approve or reject provider verification
- Manage service categories
- Create, edit, delete categories
- View all appointments with search and filters
- View appointment detail
- Update appointment status manually when needed

## Complete Working Flow

## 1. Entry and Authentication Flow

- Root URL `/` goes to `core.views.home`
- If the visitor is not authenticated, the public landing page is shown
- If authenticated, the user is redirected by role:
  - admin -> admin dashboard
  - approved provider -> provider dashboard
  - pending/rejected provider -> provider pending page
  - provider without profile -> provider profile setup
  - regular user -> user dashboard

Authentication details from the code:

- custom user model is `accounts.CustomUser`
- login accepts username or email through `EmailOrUsernameModelBackend`
- providers must use a separate provider login page
- suspended accounts are blocked after login attempt or protected view access

## 2. Provider Onboarding Flow

1. Provider uses `/accounts/register/provider/`
2. `ProviderRegistrationForm` creates:
   - a `CustomUser` with role `PROVIDER`
   - a linked `ServiceProviderProfile` with `verification_status='PENDING'`
3. Provider is logged in immediately
4. Provider is redirected to `/accounts/provider/pending/`
5. Admin reviews the provider in the custom admin dashboard
6. Admin approves or rejects the provider
7. If approved, provider can access provider-only pages

Important enforcement:

- `provider_required` decorator blocks unapproved providers from dashboards and provider tools
- approved status is checked from `ServiceProviderProfile.verification_status`

## 3. Service Setup Flow

After approval, a provider can:

1. open `/services/provider/manage/`
2. create one or more `Service` records tied to their account
3. each service belongs to a `ServiceCategory`

These services are what a user actually books during appointment creation.

## 4. Availability / Scheduling Flow

The current scheduling logic is in the `appointments` app:

1. Provider opens `/appointments/availability/`
2. The system gets or creates a `ProviderSchedule`
3. Provider defines:
   - weekly working days
   - start and end time
   - slot duration
   - max appointments per day
   - active/inactive state
4. On save, `reset_future_open_slots()` deletes future unbooked slots so schedule changes take effect
5. When a user later views a provider for a given date, `generate_slots_for_date()` creates slots for that date if needed
6. Generated slots are stored in `AppointmentSlot`
7. Available slots are filtered to only unbooked slots, and for the current day only future times are shown

This is a key architectural detail: slots are **generated lazily on demand** rather than all being pre-created forever.

## 5. User Discovery and Booking Flow

1. User browses providers at `/appointments/providers/`
2. User can filter by service category and search by provider username
3. User opens a provider detail page at `/appointments/providers/<provider_id>/`
4. The system loads:
   - provider profile
   - provider schedule
   - provider services
   - generated slots for selected date
5. User selects a service and slot
6. User opens `/appointments/book/<slot_id>/`
7. On POST, `book_slot_for_user()` runs inside a database transaction
8. The helper validates:
   - provider still works that day
   - slot is not already booked
   - slot is not in the past
   - provider has not exceeded max daily appointments
   - selected service belongs to that provider
9. System creates an `Appointment` with:
   - user
   - provider
   - service
   - service category
   - date
   - human-readable time slot string
   - optional notes
   - initial status `PENDING`
10. The corresponding `AppointmentSlot.is_booked` becomes `True`
11. User is redirected to personal appointments page

## 6. Provider Appointment Handling Flow

1. Provider opens `/appointments/provider/appointments/`
2. Provider sees appointment list and may filter by status
3. Provider updates status through `/appointments/provider/appointments/<appointment_id>/status/`
4. Valid provider-set statuses are:
   - `APPROVED`
   - `REJECTED`
   - `COMPLETED`
   - `CANCELLED`
5. If status becomes `REJECTED` or `CANCELLED`, `release_slot_if_needed()` marks the slot free again

## 7. User Cancellation Flow

1. User opens `/appointments/my/`
2. If appointment is still cancellable, user can open `/appointments/cancel/<appointment_id>/`
3. `Appointment.can_cancel` only returns true when:
   - current status is `PENDING` or `APPROVED`
   - current time is still before the appointment start time
4. On cancellation, appointment status becomes `CANCELLED`
5. Linked slot is released back to availability

## 8. Admin Oversight Flow

Admin uses custom pages under `/accounts/admin-*` and `/accounts/admin/...` to:

- review all users and providers
- approve/reject providers
- suspend accounts
- manage categories
- inspect and override appointment statuses

There is also a special route interception:

- `/django-admin/...` is redirected into the custom admin flow
- Django’s stock admin is mounted at `/django-superuser/`

## Models / Database

The database is configured as SQLite in [`appointment_system/settings.py`](e:\Appointment booking system\appointment_system\settings.py).

Main runtime models are spread across three apps.

### 1. `accounts.CustomUser`

File: [`accounts/models.py`](e:\Appointment booking system\accounts\models.py)

Extends `AbstractUser` and adds:

- `role`
- `phone`
- `is_verified`
- `is_suspended`
- `profile_picture`

Relationships:

- one provider user can have one `ServiceProviderProfile`
- one provider can have many `Service`
- one provider can have one `ProviderSchedule`
- one provider can have many `AppointmentSlot`
- one regular user can have many booked `Appointment`
- one provider can receive many `Appointment`

### 2. `accounts.ServiceProviderProfile`

File: [`accounts/models.py`](e:\Appointment booking system\accounts\models.py)

Fields:

- `user` -> one-to-one with `CustomUser`
- `phone`
- `address`
- `qualification`
- `experience`
- `about`
- `verification_status`
- `service_category` -> FK to `services.ServiceCategory`
- `profile_image`
- `verification_document`
- timestamps

Purpose:

- stores provider-specific professional metadata
- stores admin verification state
- stores category specialization

### 3. `services.ServiceCategory`

File: [`services/models.py`](e:\Appointment booking system\services\models.py)

Fields:

- `name`
- `description`
- `icon`
- `is_active`
- timestamps

Relationships:

- one category can have many provider profiles
- one category can have many services
- one category can be referenced by many appointments

### 4. `services.Service`

File: [`services/models.py`](e:\Appointment booking system\services\models.py)

Fields:

- `provider` -> FK to provider `CustomUser`
- `service_name`
- `category` -> FK to `ServiceCategory`
- `description`
- `price`
- timestamps

Constraints:

- unique service name per provider (`provider + service_name`)

Purpose:

- represents a concrete service offering that a provider can be booked for

### 5. `appointments.Availability`

File: [`appointments/models.py`](e:\Appointment booking system\appointments\models.py)

This is marked in the code as a **legacy manual availability model kept for compatibility with old data**.

Fields:

- `provider`
- `date`
- `start_time`
- `end_time`
- `is_booked`
- `created_at`

Relationship:

- may be linked one-to-one from `Appointment.availability`

Current status:

- still present in the schema
- not the main active scheduling path anymore

### 6. `appointments.ProviderSchedule`

File: [`appointments/models.py`](e:\Appointment booking system\appointments\models.py)

Fields:

- `provider` -> one-to-one with provider user
- `working_days` as JSON list of weekday integers
- `start_time`
- `end_time`
- `slot_duration`
- `max_appointments_per_day`
- `is_active`
- timestamps

Purpose:

- defines recurring weekly availability rules

Important business rules in `clean()`:

- end time must be after start time
- work window cannot exceed 12 hours
- slot duration must divide the work window evenly
- slot duration must be between 10 and 60 minutes
- at least one working day must be selected
- weekday values must be valid

### 7. `appointments.AppointmentSlot`

File: [`appointments/models.py`](e:\Appointment booking system\appointments\models.py)

Fields:

- `provider`
- `date`
- `start_time`
- `end_time`
- `is_booked`
- `created_at`

Constraint:

- unique slot start per provider/date

Purpose:

- stores actual generated bookable time slots

### 8. `appointments.Appointment`

File: [`appointments/models.py`](e:\Appointment booking system\appointments\models.py)

Fields:

- `user` -> FK to booking user
- `provider` -> FK to provider
- `service` -> FK to `services.Service`
- `service_category` -> FK to `services.ServiceCategory`
- `availability` -> optional one-to-one to legacy `Availability`
- `slot` -> optional FK to `AppointmentSlot`
- `date`
- `time_slot`
- `status`
- `notes`
- timestamps

Status values:

- `PENDING`
- `APPROVED`
- `REJECTED`
- `COMPLETED`
- `CANCELLED`

Purpose:

- central business record linking the customer, provider, service, category, and booked time

## Model Relationship Summary

- `CustomUser (PROVIDER)` 1 -> 1 `ServiceProviderProfile`
- `CustomUser (PROVIDER)` 1 -> 1 `ProviderSchedule`
- `CustomUser (PROVIDER)` 1 -> many `Service`
- `CustomUser (PROVIDER)` 1 -> many `AppointmentSlot`
- `CustomUser (USER)` 1 -> many `Appointment`
- `CustomUser (PROVIDER)` 1 -> many `Appointment` as provider
- `ServiceCategory` 1 -> many `ServiceProviderProfile`
- `ServiceCategory` 1 -> many `Service`
- `ServiceCategory` 1 -> many `Appointment`
- `Service` 1 -> many `Appointment`
- `AppointmentSlot` 1 -> many `Appointment` references in the current schema, though normal active flow appears to create one active appointment per slot because booking marks the slot as booked

## URL Routes / Main Endpoints

### Project-level routes

File: [`appointment_system/urls.py`](e:\Appointment booking system\appointment_system\urls.py)

- `/` -> core routes
- `/accounts/` -> account, dashboard, and admin-management routes
- `/appointments/` -> provider schedule and booking routes
- `/services/` -> category browsing and provider service management
- `/django-admin/...` -> redirected to custom admin flow
- `/django-superuser/` -> stock Django admin

### Core routes

File: [`core/urls.py`](e:\Appointment booking system\core\urls.py)

- `/` -> home page

### Accounts routes

File: [`accounts/urls.py`](e:\Appointment booking system\accounts\urls.py)

Authentication:

- `/accounts/register/`
- `/accounts/register/provider/`
- `/accounts/login/`
- `/accounts/login/provider/`
- `/accounts/logout/`

Provider:

- `/accounts/provider/pending/`
- `/accounts/provider/setup/`
- `/accounts/provider/dashboard/`
- `/accounts/provider/profile/edit/`

User:

- `/accounts/dashboard/`
- `/accounts/profile/edit/`

Admin:

- `/accounts/admin-dashboard/`
- `/accounts/admin/users/`
- `/accounts/admin/users/<user_id>/`
- `/accounts/admin/users/<user_id>/suspend/`
- `/accounts/admin/providers/`
- `/accounts/admin/providers/<provider_id>/`
- `/accounts/admin/providers/<provider_id>/verify/`
- `/accounts/admin/categories/`
- `/accounts/admin/categories/create/`
- `/accounts/admin/categories/<category_id>/edit/`
- `/accounts/admin/categories/<category_id>/delete/`
- `/accounts/admin/appointments/`
- `/accounts/admin/appointments/<appointment_id>/`
- `/accounts/admin/appointments/<appointment_id>/update/`

### Appointment routes

File: [`appointments/urls.py`](e:\Appointment booking system\appointments\urls.py)

Provider:

- `/appointments/availability/`
- `/appointments/availability/add/`
- `/appointments/availability/<slot_id>/edit/`
- `/appointments/availability/<slot_id>/delete/`
- `/appointments/provider/appointments/`
- `/appointments/provider/appointments/<appointment_id>/status/`

User:

- `/appointments/providers/`
- `/appointments/providers/<provider_id>/`
- `/appointments/book/<slot_id>/`
- `/appointments/my/`
- `/appointments/cancel/<appointment_id>/`

### Service routes

File: [`services/urls.py`](e:\Appointment booking system\services\urls.py)

- `/services/`
- `/services/provider/manage/`
- `/services/provider/create/`
- `/services/provider/<service_id>/edit/`
- `/services/provider/<service_id>/delete/`
- `/services/<category_id>/`

## AI Or Special Modules

There is **no AI or machine learning module** in the current codebase.

The notable special logic modules are:

### 1. Custom authentication backend

File: [`accounts/backends.py`](e:\Appointment booking system\accounts\backends.py)

- allows login by username or email

### 2. Role-based access decorators

File: [`accounts/decorators.py`](e:\Appointment booking system\accounts\decorators.py)

- `admin_required`
- `provider_required`
- `user_required`
- `authenticated_required`
- `not_suspended`

These enforce role gating, suspension checks, and provider approval checks.

### 3. Schedule and booking utility layer

File: [`appointments/utils.py`](e:\Appointment booking system\appointments\utils.py)

Important behaviors:

- lazy slot generation by date
- cache keying for generated-slot state
- future open-slot reset when schedule changes
- available-slot filtering
- transactional slot booking with `select_for_update()`
- release of slots when appointments are cancelled/rejected

This is the main business-logic engine of the app.

### 4. Custom middleware

File: [`appointment_system/middleware.py`](e:\Appointment booking system\appointment_system\middleware.py)

- disables caching for authenticated responses by setting cache-control headers

### 5. Setup / helper scripts in workspace root

Files:

- [`setup_initial_data.py`](e:\Appointment booking system\setup_initial_data.py)
- [`fix_templates2.py`](e:\Appointment booking system\fix_templates2.py)
- [`fix_detail.py`](e:\Appointment booking system\fix_detail.py)
- [`fix_all_templates.py`](e:\Appointment booking system\fix_all_templates.py)

From the code actually inspected, `setup_initial_data.py` seeds:

- an admin user
- sample service categories

The `fix_*.py` scripts appear to be local maintenance helpers by filename, but they are not part of the Django runtime flow covered above.

## Technology Stack

Based on the actual source files:

### Backend

- Python
- Django
- Django auth system with custom user model
- SQLite database

### Frontend

- Django Templates
- Bootstrap 5.3.3 via CDN
- Font Awesome 6.5.0 via CDN
- Custom CSS in `static/css/style.css`
- Custom JavaScript in `static/js/validation.js`
- Google Fonts (`Inter`) via CDN

### Media / Static Handling

- local media uploads for profile pictures, provider pictures, and provider documents
- Django static files config with `static/` and `staticfiles/`

### Data / Utility Features

- `JSONField` for working days in provider schedules
- Django cache API used for slot-generation caching
- database transactions for safe booking
- paginator usage across admin, provider, and user listing pages

## Architectural Notes

- The app uses a custom role system inside one user table instead of separate auth models.
- Provider approval is a first-class workflow.
- Scheduling is based on recurring weekly rules plus generated slots, not only manually entered availability.
- Appointments keep both `service` and `service_category`, so category is denormalized onto the booking record.
- There is evidence of an older availability model still being preserved for compatibility.
- The project includes custom dashboards/templates for all three roles rather than relying mainly on Django admin.

## What Is Not Present

Based on the source code reviewed:

- no REST API
- no Django REST Framework usage
- no Celery or background jobs
- no payment integration
- no email/SMS notification workflow
- no AI recommendation or scheduling optimizer
- no websocket/realtime layer

## Verification Notes

This overview was based on the actual code in:

- models
- views
- forms
- urls
- middleware
- admin registrations
- templates/static structure
- setup script

I also ran Django system validation successfully with:

- `manage.py check`

and it returned:

- `System check identified no issues (0 silenced).`

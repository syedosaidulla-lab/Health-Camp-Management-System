# HealthConnect --- Smart Community Health Camp Management System

A web-based system for planning and managing community medical camps.
HealthConnect helps administrators manage camps and registrations,
patients register for suitable camps, and doctors handle consultations
and medical records.

> **Project status:** Core Flask backend and major workflows have been
> implemented. The frontend is currently being refined, so screenshots
> and final UI details can be added after the design work is complete.

## Table of Contents

-   [Project Overview](#project-overview)
-   [Problem Statement](#problem-statement)
-   [Objectives](#objectives)
-   [Technology Stack](#technology-stack)
-   [User Roles and Modules](#user-roles-and-modules)
-   [Key Features](#key-features)
-   [Typical Workflow](#typical-workflow)
-   [Database Overview](#database-overview)
-   [Project Structure](#project-structure)
-   [Setup and Installation](#setup-and-installation)
-   [Running the Application](#running-the-application)
-   [Current Development Status](#current-development-status)
-   [Future Enhancements](#future-enhancements)

## Project Overview

HealthConnect is a Smart Community Health Camp Management System
designed to support the organization and operation of community medical
camps. It provides a central application for managing camp details,
patient registrations, walk-in registrations, queue tokens, doctor
consultations, and medical records.

The system is intended to make camp administration more organized and to
provide a clearer registration and consultation process for patients and
healthcare staff.

## Problem Statement

Community medical camps may rely on manual registration, paper-based
patient records, and disconnected processes for managing camp details
and patient queues. These methods can make it difficult to track
registrations, coordinate consultations, and maintain accessible
records.

HealthConnect aims to bring these activities into one web-based system.

## Objectives

-   Provide a centralized platform to manage medical camps.
-   Allow patients to register for eligible camps online.
-   Support walk-in registration by administrative staff.
-   Generate token numbers for a shared camp queue.
-   Allow doctors to begin consultations and record diagnoses and notes.
-   Maintain patient medical records linked to the relevant camp.
-   Store camp location coordinates and provide map-based location
    access.

## Technology Stack

  Area                      Technology
  ------------------------- -------------------------------------------------
  Backend                   Python, Flask
  Database                  SQLite
  Frontend                  HTML, CSS, JavaScript
  Mapping                   Leaflet and OpenStreetMap-based location search
  Version control           Git and GitHub
  Development environment   Visual Studio Code / Antigravity IDE

## User Roles and Modules

### 1. Administrator

The administrator manages the system and camp operations.

-   View dashboard statistics.
-   Manage patient and doctor details.
-   Create, edit, and delete medical camps.
-   Configure camp registration mode, capacity, and available tests.
-   View camp registrations.
-   Register walk-in patients.
-   Update permitted registration statuses.

### 2. Patient

Patients can use the system to access camp registration and their own
information.

-   Register and log in.
-   View available camps.
-   Register online for camps that accept pre-booking.
-   View camp details, available tests, and location.
-   Open the camp location in Google Maps.
-   View their registrations and token numbers.
-   View medical records saved after consultations.

### 3. Doctor

Doctors handle patient consultations.

-   Log in to the doctor dashboard.
-   View the camp registration queue.
-   Start an available patient consultation.
-   Record a diagnosis and consultation notes.
-   Complete a consultation by saving the medical record.

A doctor is associated with a patient at the consultation stage rather
than being selected by the patient during camp registration.

## Key Features

### Medical camp management

Administrators can create and maintain camps with details such as name,
location, date, time, description, available tests, registration mode,
and maximum patient capacity.

### Multiple registration modes

Camps can be configured for:

-   **Pre-booking:** Patients register online before attending.
-   **Walk-in:** Patients are registered by staff at the camp.
-   **Hybrid:** Both online pre-booking and walk-in registration are
    accepted.

### Token and queue management

The system generates a token number for each registration within a camp.
Online and walk-in registrations use the same camp queue. Cancelled
registrations are excluded from capacity checks.

### Consultation and medical records

Doctors can start consultations for pending registrations. During an
active consultation, the doctor can save the patient's diagnosis and
notes. Saving the medical record completes the consultation.

### Camp location and maps

Camp locations can be selected using a Leaflet map. The selected
latitude and longitude are stored with the camp. Patients can open the
saved camp coordinates in Google Maps.

### Dashboard statistics

The administrator dashboard provides counts for key records and
registration statuses, including pending, under-consultation, completed,
and referred registrations.

## Typical Workflow

1.  The administrator creates a medical camp and enters its schedule,
    location, capacity, registration mode, and available tests.
2.  A patient registers online if the camp accepts pre-booking, or staff
    registers the patient as a walk-in at the camp.
3.  The system assigns a token number in the camp's shared queue.
4.  A doctor selects an available pending registration and starts the
    consultation.
5.  The doctor enters the diagnosis and consultation notes.
6.  The medical record is saved and the consultation is marked as
    completed.
7.  The patient can view the saved medical record.

## Registration Statuses

The application uses the following registration and consultation
statuses:

-   **Pending:** The patient is registered and waiting.
-   **Under Consultation:** A doctor has started the consultation.
-   **Completed:** The consultation has been completed and the medical
    record saved.
-   **Referred:** The patient has been marked for referral.
-   **Cancelled:** The registration has been cancelled.

## Database Overview

The application uses SQLite. Its main tables include:

  -----------------------------------------------------------------------
  Table                               Purpose
  ----------------------------------- -----------------------------------
  `users`                             Stores user accounts and roles.

  `doctors`                           Stores doctor-specific details
                                      linked to user accounts.

  `camps`                             Stores camp details, location
                                      coordinates, registration settings,
                                      capacity, and tests.

  `appointments`                      Stores patient registrations, camp
                                      references, token numbers,
                                      registration types, doctor
                                      assignment during consultation, and
                                      status.

  `medical_records`                   Stores consultation diagnoses,
                                      notes, and related patient, doctor,
                                      and camp references.
  -----------------------------------------------------------------------

The database is created and initialized by `database.py`.

## Project Structure

The main project files and folders are organized as follows:

``` text
Health-Camp-Management-System/
├── static/                  # Static assets such as CSS, JavaScript, and images
├── templates/               # Flask HTML templates
├── app.py                   # Flask application and routes
├── database.py              # SQLite database setup and connection helpers
├── healthcamp.db            # Local SQLite database (created during setup)
├── .gitignore
└── README.md
```

The `.venv/` or `venv/` virtual-environment folder is created locally
and should not be committed to GitHub.

## Setup and Installation

### Prerequisites

-   Python 3 installed.
-   Git installed (if cloning the repository).
-   Internet access for installing Flask and loading map resources.

### 1. Clone the repository

``` bash
git clone https://github.com/syedosaidulla-lab/Health-Camp-Management-System.git
cd Health-Camp-Management-System
```

If the project is already on your computer, open its project folder in
your IDE and open a terminal in that folder.

### 2. Create a virtual environment

On Windows:

``` powershell
python -m venv .venv
```

You can use `venv` instead of `.venv` if that is the folder name you
prefer. They serve the same purpose.

### 3. Activate the virtual environment

In Windows PowerShell:

``` powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, allow activation for the current
terminal session:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then run the activation command again.

### 4. Install Flask

``` powershell
python -m pip install flask
```

## Running the Application

Initialize the database:

``` powershell
python database.py
```

Then start the Flask application:

``` powershell
python app.py
```

Open the local address printed in the terminal, normally:

``` text
http://127.0.0.1:5000
```

Keep the terminal running while using the application. Press `Ctrl+C` in
the terminal to stop the Flask development server.

## Current Development Status

-   Core Flask application and database integration: implemented.
-   Administrator, patient, and doctor workflows: implemented.
-   Camp creation and management: implemented.
-   Pre-booking, walk-in, and hybrid registration logic: implemented.
-   Shared token queue and capacity checks: implemented.
-   Consultation and medical-record workflow: implemented.
-   Camp map selection and patient-facing map link: implemented.
-   Frontend visual refinement: in progress.
-   Final screenshots and presentation material: to be added after the
    UI is finalized.

## Future Enhancements

Potential future improvements include:

-   Complete responsive UI refinement across all pages.
-   Add automated tests for registration, capacity, queue, and
    consultation workflows.
-   Add patient notifications and appointment reminders.
-   Add reporting and export features for camp attendance and outcomes.
-   Improve deployment configuration and production security.
-   Add a documented backup and recovery process for the database.

## Repository

GitHub:
https://github.com/syedosaidulla-lab/Health-Camp-Management-System

## Note

This project is intended as an academic software project and
demonstration. Before deploying it for real-world use, additional
security, privacy, validation, testing, and operational safeguards would
be required.

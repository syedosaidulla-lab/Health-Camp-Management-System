
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection

app = Flask(__name__)
app.secret_key = "healthcamp_project_secret_key"


@app.route("/")
def home():
    return render_template("index.html")


# Patient registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, hashed_password, "patient")
            )
            conn.commit()
            flash("Registration successful! Please login.")

            return redirect(url_for("login"))

        except Exception:
            flash("This email is already registered.")

        finally:
            conn.close()

    return render_template("register.html")


# User login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))

            elif user["role"] == "doctor":
                return redirect(url_for("doctor_dashboard"))

            else:
                return redirect(url_for("patient_dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# Patient dashboard
@app.route("/patient-dashboard")
def patient_dashboard():

    if "user_id" not in session or session.get("role") != "patient":
        return redirect(url_for("login"))

    return render_template("dashboard.html")


# Patient Appointment Booking




@app.route("/book-appointment", methods=["GET", "POST"])
def book_appointment():

    import json

    if "user_id" not in session or session.get("role") != "patient":
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":

        camp_id = request.form["camp_id"]
        patient_id = session["user_id"]

        camp = conn.execute(
            "SELECT * FROM camps WHERE id = ?",
            (camp_id,)
        ).fetchone()

        if camp is None:
            conn.close()
            flash("Selected camp not found.")
            return redirect(url_for("book_appointment"))

        if camp["appointment_mode"] == "Walk-in":
            conn.close()
            flash("This camp accepts walk-in registrations only.")
            return redirect(url_for("book_appointment"))

        current_count = conn.execute("""
            SELECT COUNT(*) FROM appointments
            WHERE camp_id = ? AND status != 'Cancelled'
        """, (camp_id,)).fetchone()[0]

        if current_count >= (camp["max_patients"] or 100):
            conn.close()
            flash("Sorry, this camp has reached its registration capacity.")
            return redirect(url_for("book_appointment"))

        existing = conn.execute("""
            SELECT id FROM appointments
            WHERE patient_id = ?
            AND camp_id = ?
            AND status != 'Cancelled'
        """, (patient_id, camp_id)).fetchone()

        if existing:
            conn.close()
            flash("You have already registered for this medical camp!")
            return redirect(url_for("book_appointment"))

        token = conn.execute("""
            SELECT COALESCE(MAX(token_number), 0) + 1
            FROM appointments
            WHERE camp_id = ?
        """, (camp_id,)).fetchone()[0]

        conn.execute("""
            INSERT INTO appointments
            (patient_id, camp_id, registration_type,
             token_number, status)
            VALUES (?, ?, 'Pre-booking', ?, 'Pending')
        """, (patient_id, camp_id, token))

        conn.commit()
        conn.close()

        flash("Camp registration successful! Your token number is: " + str(token))
        return redirect(url_for("patient_dashboard"))

    camps = conn.execute("""
        SELECT * FROM camps
        WHERE appointment_mode IN ('Pre-booking', 'Hybrid')
        ORDER BY date DESC
    """).fetchall()

    # Convert saved JSON tests into Python lists for the booking page
    camps = [dict(camp) for camp in camps]

    for camp in camps:
        try:
            camp["tests"] = json.loads(camp["tests"] or "[]")
        except (ValueError, TypeError):
            camp["tests"] = []

    conn.close()

    return render_template(
        "book_appointment.html",
        camps=camps
    )



# Patient My Appointments

@app.route("/my-appointments")
def my_appointments():

    if "user_id" not in session or session.get("role") != "patient":
        return redirect(url_for("login"))

    conn = get_db_connection()

    appointments = conn.execute("""
        SELECT
            appointments.id,
            camps.name AS camp_name,
            camps.date AS camp_date,
            camps.time AS camp_time,
            appointments.status,
            appointments.registration_type,
            appointments.token_number
        FROM appointments
        JOIN camps
            ON appointments.camp_id = camps.id
        WHERE appointments.patient_id = ?
        ORDER BY appointments.id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "my_appointments.html",
        appointments=appointments
    )

# Patient Medical Records
@app.route("/my-medical-records")
def my_medical_records():

    if "user_id" not in session or session.get("role") != "patient":
        return redirect(url_for("login"))

    conn = get_db_connection()

    records = conn.execute("""
        SELECT
            medical_records.id,
            doctors_users.name AS doctor_name,
            camps.name AS camp_name,
            medical_records.diagnosis,
            medical_records.notes,
            medical_records.created_at
        FROM medical_records
        JOIN doctors
            ON medical_records.doctor_id = doctors.id
        JOIN users AS doctors_users
            ON doctors.user_id = doctors_users.id
        JOIN camps
            ON medical_records.camp_id = camps.id
        WHERE medical_records.patient_id = ?
        ORDER BY medical_records.id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "my_medical_records.html",
        records=records
    )


# Doctor Appointment Management


@app.route("/doctor-appointments")
def doctor_appointments():

    if "user_id" not in session or session.get("role") != "doctor":
        return redirect(url_for("login"))

    conn = get_db_connection()

    appointments = conn.execute("""
        SELECT
            appointments.id,
            patients.name AS patient_name,
            patients.email AS patient_email,
            camps.name AS camp_name,
            camps.date AS camp_date,
            camps.time AS camp_time,
            appointments.status,
            appointments.registration_type,
            appointments.token_number,
            appointments.doctor_id,
            doctors.user_id AS assigned_doctor_user_id
        FROM appointments
        JOIN users AS patients
            ON appointments.patient_id = patients.id
        JOIN camps
            ON appointments.camp_id = camps.id
        LEFT JOIN doctors
            ON appointments.doctor_id = doctors.id
        WHERE appointments.status != 'Cancelled'
        ORDER BY
            CASE
                WHEN appointments.status = 'Pending' THEN 1
                WHEN appointments.status = 'Under Consultation' THEN 2
                ELSE 3
            END,
            camps.date ASC,
            appointments.token_number ASC
    """).fetchall()

    conn.close()

    return render_template(
        "doctor_appointments.html",
        appointments=appointments,
        current_user_id=session["user_id"]
    )

# Add Medical Record


@app.route("/add-medical-record/<int:appointment_id>", methods=["GET", "POST"])
def add_medical_record(appointment_id):

    if "user_id" not in session or session.get("role") != "doctor":
        return redirect(url_for("login"))

    conn = get_db_connection()

    # Only the doctor assigned to this consultation can access it.
    appointment = conn.execute("""
        SELECT
            appointments.id,
            appointments.patient_id,
            appointments.camp_id,
            patients.name AS patient_name,
            camps.name AS camp_name,
            doctors.id AS doctor_id
        FROM appointments
        JOIN users AS patients
            ON appointments.patient_id = patients.id
        JOIN camps
            ON appointments.camp_id = camps.id
        JOIN doctors
            ON doctors.user_id = ?
            AND doctors.id = appointments.doctor_id
        WHERE appointments.id = ?
        AND appointments.status = 'Under Consultation'
    """, (session["user_id"], appointment_id)).fetchone()

    if appointment is None:
        conn.close()
        flash("This consultation is not assigned to you or is no longer active.")
        return redirect(url_for("doctor_appointments"))

    if request.method == "POST":

        diagnosis = request.form["diagnosis"]
        notes = request.form["notes"]

        conn.execute("""
            INSERT INTO medical_records
            (patient_id, doctor_id, camp_id, diagnosis, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (
            appointment["patient_id"],
            appointment["doctor_id"],
            appointment["camp_id"],
            diagnosis,
            notes
        ))

        # Mark the consultation as completed after saving the record.
        conn.execute("""
            UPDATE appointments
            SET status = 'Completed'
            WHERE id = ?
            AND doctor_id = ?
            AND status = 'Under Consultation'
        """, (appointment_id, appointment["doctor_id"]))

        conn.commit()
        conn.close()

        flash("Medical record saved and consultation completed!")
        return redirect(url_for("doctor_appointments"))

    conn.close()

    return render_template(
        "add_medical_record.html",
        appointment=appointment
    )



# Admin dashboard placeholder

@app.route("/admin-dashboard")
def admin_dashboard():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    total_patients = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'patient'"
    ).fetchone()[0]

    total_doctors = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'doctor'"
    ).fetchone()[0]

    total_camps = conn.execute(
        "SELECT COUNT(*) FROM camps"
    ).fetchone()[0]

    total_appointments = conn.execute(
        "SELECT COUNT(*) FROM appointments"
    ).fetchone()[0]

    pending_appointments = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE status = 'Pending'"
    ).fetchone()[0]

    completed_appointments = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE status = 'Completed'"
    ).fetchone()[0]

    under_consultation = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE status = 'Under Consultation'"
    ).fetchone()[0]

    referred_appointments = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE status = 'Referred'"
    ).fetchone()[0]


    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_camps=total_camps,
        total_appointments=total_appointments,
        pending_appointments=pending_appointments,
                completed_appointments=completed_appointments,
        under_consultation=under_consultation,
        referred_appointments=referred_appointments
    )



# Patient Management

# Patient Management
@app.route("/patients")
def patients():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    search_query = request.args.get("q", "").strip()

    conn = get_db_connection()

    if search_query:
        patients = conn.execute(
            """SELECT id, name, email FROM users
               WHERE role = 'patient'
               AND (name LIKE ? OR email LIKE ?)""",
            ('%' + search_query + '%', '%' + search_query + '%')
        ).fetchall()
    else:
        patients = conn.execute(
            "SELECT id, name, email FROM users WHERE role = 'patient'"
        ).fetchall()

    conn.close()

    return render_template(
        "patients.html",
        patients=patients,
        search_query=search_query
    )


# Add Patient
@app.route("/add-patient", methods=["GET", "POST"])
def add_patient():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                """INSERT INTO users (name, email, password, role)
                   VALUES (?, ?, ?, ?)""",
                (name, email, hashed_password, "patient")
            )
            conn.commit()
            flash("Patient added successfully!")

        except Exception:
            flash("This email is already registered.")

        finally:
            conn.close()

        return redirect(url_for("patients"))

    return render_template("add_patient.html")


# Edit Patient
@app.route("/edit-patient/<int:patient_id>", methods=["GET", "POST"])
def edit_patient(patient_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    patient = conn.execute(
        "SELECT * FROM users WHERE id = ? AND role = 'patient'",
        (patient_id,)
    ).fetchone()

    if patient is None:
        conn.close()
        flash("Patient not found.")
        return redirect(url_for("patients"))

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]

        try:
            conn.execute(
                "UPDATE users SET name = ?, email = ? WHERE id = ? AND role = 'patient'",
                (name, email, patient_id)
            )
            conn.commit()
            flash("Patient updated successfully!")
            conn.close()
            return redirect(url_for("patients"))

        except Exception:
            flash("Email already exists.")
            conn.close()
            return redirect(url_for("edit_patient", patient_id=patient_id))

    conn.close()

    return render_template("edit_patient.html", patient=patient)


# Delete Patient
@app.route("/delete-patient/<int:patient_id>", methods=["POST"])
def delete_patient(patient_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    patient = conn.execute(
        "SELECT id FROM users WHERE id = ? AND role = 'patient'",
        (patient_id,)
    ).fetchone()

    if patient is None:
        conn.close()
        flash("Patient not found.")
        return redirect(url_for("patients"))

    appointments = conn.execute(
        "SELECT id FROM appointments WHERE patient_id = ?",
        (patient_id,)
    ).fetchone()

    records = conn.execute(
        "SELECT id FROM medical_records WHERE patient_id = ?",
        (patient_id,)
    ).fetchone()

    if appointments or records:
        conn.close()
        flash("Cannot delete this patient because medical records or appointments exist.")
        return redirect(url_for("patients"))

    conn.execute(
        "DELETE FROM users WHERE id = ? AND role = 'patient'",
        (patient_id,)
    )

    conn.commit()
    conn.close()

    flash("Patient deleted successfully!")

    return redirect(url_for("patients"))


# Doctor Management
@app.route("/doctors")
def doctors():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    doctors = conn.execute("""
        SELECT users.id, users.name, users.email,
               doctors.phone, doctors.specialization
        FROM users
        JOIN doctors ON users.id = doctors.user_id
        WHERE users.role = 'doctor'
    """).fetchall()

    conn.close()

    return render_template("doctors.html", doctors=doctors)


# Add Doctor
@app.route("/add-doctor", methods=["GET", "POST"])
def add_doctor():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form["phone"]
        specialization = request.form["specialization"]

        conn = get_db_connection()

        existing_user = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:
            conn.close()
            flash("This email is already registered.")
            return redirect(url_for("add_doctor"))

        hashed_password = generate_password_hash(password)

        cursor = conn.execute(
            """INSERT INTO users (name, email, password, role)
               VALUES (?, ?, ?, 'doctor')""",
            (name, email, hashed_password)
        )

        doctor_id = cursor.lastrowid

        conn.execute(
            """INSERT INTO doctors (user_id, specialization, phone)
               VALUES (?, ?, ?)""",
            (doctor_id, specialization, phone)
        )

        conn.commit()
        conn.close()

        flash("Doctor registered successfully!")

        return redirect(url_for("doctors"))

    return render_template("add_doctor.html")


# Edit Doctor
@app.route("/edit-doctor/<int:doctor_id>", methods=["GET", "POST"])
def edit_doctor(doctor_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    doctor = conn.execute("""
        SELECT users.id, users.name, users.email,
               doctors.phone, doctors.specialization
        FROM users
        JOIN doctors ON users.id = doctors.user_id
        WHERE users.id = ? AND users.role = 'doctor'
    """, (doctor_id,)).fetchone()

    if doctor is None:
        conn.close()
        flash("Doctor not found.")
        return redirect(url_for("doctors"))

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        specialization = request.form["specialization"]

        existing_user = conn.execute(
            "SELECT id FROM users WHERE email = ? AND id != ?",
            (email, doctor_id)
        ).fetchone()

        if existing_user:
            conn.close()
            flash("This email is already registered.")
            return redirect(url_for("edit_doctor", doctor_id=doctor_id))

        conn.execute(
            "UPDATE users SET name = ?, email = ? WHERE id = ?",
            (name, email, doctor_id)
        )

        conn.execute(
            """UPDATE doctors
               SET phone = ?, specialization = ?
               WHERE user_id = ?""",
            (phone, specialization, doctor_id)
        )

        conn.commit()
        conn.close()

        flash("Doctor details updated successfully!")

        return redirect(url_for("doctors"))

    conn.close()

    return render_template("edit_doctor.html", doctor=doctor)


# Delete Doctor
@app.route("/delete-doctor/<int:doctor_id>", methods=["POST"])
def delete_doctor(doctor_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    doctor = conn.execute(
        "SELECT id FROM users WHERE id = ? AND role = 'doctor'",
        (doctor_id,)
    ).fetchone()

    if doctor is None:
        conn.close()
        flash("Doctor not found.")
        return redirect(url_for("doctors"))

    doctor_record = conn.execute(
        "SELECT id FROM doctors WHERE user_id = ?",
        (doctor_id,)
    ).fetchone()

    if doctor_record is None:
        conn.close()
        flash("Doctor record not found.")
        return redirect(url_for("doctors"))

    appointments = conn.execute(
        "SELECT id FROM appointments WHERE doctor_id = ?",
        (doctor_id,)
    ).fetchone()

    records = conn.execute(
        "SELECT id FROM medical_records WHERE doctor_id = ?",
        (doctor_id,)
    ).fetchone()

    if appointments or records:
        conn.close()
        flash("Cannot delete this doctor because appointments or medical records exist.")
        return redirect(url_for("doctors"))

    conn.execute(
        "DELETE FROM doctors WHERE user_id = ?",
        (doctor_id,)
    )

    conn.execute(
        "DELETE FROM users WHERE id = ? AND role = 'doctor'",
        (doctor_id,)
    )

    conn.commit()
    conn.close()

    flash("Doctor deleted successfully!")

    return redirect(url_for("doctors"))


# Medical Camp Management
@app.route("/camps")
def camps():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    camps = conn.execute(
        "SELECT * FROM camps ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template("camps.html", camps=camps)


# Add Medical Camp

@app.route("/search-location")
def search_location():

    import json
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen

    search_query = request.args.get("q", "").strip()

    if not search_query:
        return jsonify({"results": []})

    url = "https://nominatim.openstreetmap.org/search?" + urlencode({
        "q": search_query,
        "format": "jsonv2",
        "limit": 5
    })

    try:
        req = Request(
            url,
            headers={
                "User-Agent": "HealthCampManagementSystem/1.0"
            }
        )

        with urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        results = []

        for place in data:
            results.append({
                "name": place.get("display_name"),
                "latitude": place.get("lat"),
                "longitude": place.get("lon")
            })

        return jsonify({"results": results})

    except Exception:
        return jsonify({
            "results": [],
            "error": "Location search failed. Please try again."
        }), 500





@app.route("/add-camp", methods=["GET", "POST"])
def add_camp():

    import json

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":

        name = request.form["name"]
        location = request.form["location"]
        date = request.form["date"]
        time = request.form["time"]
        description = request.form["description"]

        latitude = request.form["latitude"]
        longitude = request.form["longitude"]

        appointment_mode = request.form["appointment_mode"]
        max_patients = request.form["max_patients"]

        # Collect all selected medical tests
        tests = json.dumps(request.form.getlist("tests"))

        conn = get_db_connection()

        conn.execute(
            """INSERT INTO camps
               (name, location, date, time, description,
                latitude, longitude, appointment_mode,
                max_patients, tests)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name, location, date, time, description,
             latitude, longitude, appointment_mode,
             max_patients, tests)
        )

        conn.commit()
        conn.close()

        flash("Medical camp created successfully!")

        return redirect(url_for("camps"))

    return render_template("add_camp.html")





# Edit Medical Camp



@app.route("/edit-camp/<int:camp_id>", methods=["GET", "POST"])
def edit_camp(camp_id):

    import json

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    camp = conn.execute(
        "SELECT * FROM camps WHERE id = ?",
        (camp_id,)
    ).fetchone()

    if camp is None:
        conn.close()
        flash("Medical camp not found.")
        return redirect(url_for("camps"))

    if request.method == "POST":

        name = request.form["name"]
        location = request.form["location"]
        date = request.form["date"]
        time = request.form["time"]
        description = request.form["description"]

        latitude = request.form["latitude"]
        longitude = request.form["longitude"]

        appointment_mode = request.form["appointment_mode"]
        max_patients = request.form["max_patients"]

        tests = json.dumps(request.form.getlist("tests"))

        conn.execute(
            """UPDATE camps
               SET name = ?, location = ?, date = ?, time = ?,
                   description = ?, latitude = ?, longitude = ?,
                   appointment_mode = ?, max_patients = ?, tests = ?
               WHERE id = ?""",
            (name, location, date, time, description,
             latitude, longitude, appointment_mode,
             max_patients, tests, camp_id)
        )

        conn.commit()
        conn.close()

        flash("Medical camp updated successfully!")

        return redirect(url_for("camps"))

    selected_tests = json.loads(camp["tests"] or "[]")

    conn.close()

    return render_template(
        "edit_camp.html",
        camp=camp,
        selected_tests=selected_tests
    )



# Delete Medical Camp
@app.route("/delete-camp/<int:camp_id>", methods=["POST"])
def delete_camp(camp_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    camp = conn.execute(
        "SELECT id FROM camps WHERE id = ?",
        (camp_id,)
    ).fetchone()

    if camp is None:
        conn.close()
        flash("Medical camp not found.")
        return redirect(url_for("camps"))

    appointments = conn.execute(
        "SELECT id FROM appointments WHERE camp_id = ?",
        (camp_id,)
    ).fetchone()

    records = conn.execute(
        "SELECT id FROM medical_records WHERE camp_id = ?",
        (camp_id,)
    ).fetchone()

    if appointments or records:
        conn.close()
        flash("Cannot delete this camp because appointments or medical records exist.")
        return redirect(url_for("camps"))

    conn.execute(
        "DELETE FROM camps WHERE id = ?",
        (camp_id,)
    )

    conn.commit()
    conn.close()

    flash("Medical camp deleted successfully!")

    return redirect(url_for("camps"))


# Appointment Management


@app.route("/appointments", methods=["GET", "POST"])
def appointments():

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    # Register a walk-in patient
    if request.method == "POST":

        patient_id = request.form["patient_id"]
        camp_id = request.form["camp_id"]

        camp = conn.execute(
            "SELECT * FROM camps WHERE id = ?",
            (camp_id,)
        ).fetchone()

        if camp is None:
            conn.close()
            flash("Selected camp not found.")
            return redirect(url_for("appointments"))

        if camp["appointment_mode"] not in ["Walk-in", "Hybrid"]:
            conn.close()
            flash("This camp does not accept walk-in registrations.")
            return redirect(url_for("appointments"))

        current_count = conn.execute("""
            SELECT COUNT(*) FROM appointments
            WHERE camp_id = ? AND status != 'Cancelled'
        """, (camp_id,)).fetchone()[0]

        if current_count >= (camp["max_patients"] or 100):
            conn.close()
            flash("This camp has reached its maximum patient capacity.")
            return redirect(url_for("appointments"))

        existing = conn.execute("""
            SELECT id FROM appointments
            WHERE patient_id = ?
            AND camp_id = ?
            AND status != 'Cancelled'
        """, (patient_id, camp_id)).fetchone()

        if existing:
            conn.close()
            flash("This patient is already registered for this camp.")
            return redirect(url_for("appointments"))

        # Generate the next token in the camp's common queue
        token = conn.execute("""
            SELECT COALESCE(MAX(token_number), 0) + 1
            FROM appointments
            WHERE camp_id = ?
        """, (camp_id,)).fetchone()[0]

        conn.execute("""
            INSERT INTO appointments
            (patient_id, camp_id, registration_type,
             token_number, status)
            VALUES (?, ?, 'Walk-in', ?, 'Pending')
        """, (patient_id, camp_id, token))

        conn.commit()
        conn.close()

        flash("Walk-in patient registered successfully! Token number: " + str(token))
        return redirect(url_for("appointments"))

    # Fetch all appointments, including those without an assigned doctor
    all_appointments = conn.execute("""
        SELECT
            appointments.id,
            patients.name AS patient_name,
            COALESCE(doctors_users.name, 'Not assigned yet') AS doctor_name,
            camps.name AS camp_name,
            camps.date AS camp_date,
            camps.time AS camp_time,
            appointments.status,
            appointments.registration_type,
            appointments.token_number
        FROM appointments
        JOIN users AS patients
            ON appointments.patient_id = patients.id
        LEFT JOIN doctors
            ON appointments.doctor_id = doctors.id
        LEFT JOIN users AS doctors_users
            ON doctors.user_id = doctors_users.id
        JOIN camps
            ON appointments.camp_id = camps.id
        ORDER BY appointments.id DESC
    """).fetchall()

    # Fetch registered patients
    patients = conn.execute("""
        SELECT id, name, email
        FROM users
        WHERE role = 'patient'
        ORDER BY name
    """).fetchall()

    # Fetch camps accepting walk-in registrations
    camps = conn.execute("""
        SELECT * FROM camps
        WHERE appointment_mode IN ('Walk-in', 'Hybrid')
        ORDER BY date DESC
    """).fetchall()

    conn.close()

    return render_template(
        "appointments.html",
        appointments=all_appointments,
        patients=patients,
        camps=camps
    )















# Doctor dashboard placeholder
@app.route("/doctor-dashboard")
def doctor_dashboard():

    if "user_id" not in session or session.get("role") != "doctor":
        return redirect(url_for("login"))

    return render_template("dashboard.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# Update Appointment Status

@app.route("/update-appointment-status/<int:appointment_id>", methods=["POST"])
def update_appointment_status(appointment_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    new_status = request.form.get("status")

    allowed_statuses = [
        "Pending",
        "Completed",
        "Referred",
        "Cancelled"
    ]

    if new_status not in allowed_statuses:
        flash("Invalid appointment status.")
        return redirect(url_for("appointments"))

    conn = get_db_connection()

    appointment = conn.execute(
        "SELECT id FROM appointments WHERE id = ?",
        (appointment_id,)
    ).fetchone()

    if appointment is None:
        conn.close()
        flash("Appointment not found.")
        return redirect(url_for("appointments"))

    conn.execute(
        "UPDATE appointments SET status = ? WHERE id = ?",
        (new_status, appointment_id)
    )

    conn.commit()
    conn.close()

    flash("Appointment status updated successfully!")

    return redirect(url_for("appointments"))

# Delete Appointment
@app.route("/delete-appointment/<int:appointment_id>", methods=["POST"])
def delete_appointment(appointment_id):

    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    appointment = conn.execute(
        "SELECT id FROM appointments WHERE id = ?",
        (appointment_id,)
    ).fetchone()

    if appointment is None:
        conn.close()
        flash("Appointment not found.")
        return redirect(url_for("appointments"))

    conn.execute(
        "DELETE FROM appointments WHERE id = ?",
        (appointment_id,)
    )

    conn.commit()
    conn.close()

    flash("Appointment deleted successfully!")

    return redirect(url_for("appointments"))

# Start Consultation

# Start Consultation
@app.route("/start-consultation/<int:appointment_id>", methods=["POST"])
def start_consultation(appointment_id):

    if "user_id" not in session or session.get("role") != "doctor":
        return redirect(url_for("login"))

    conn = get_db_connection()

    doctor = conn.execute(
        "SELECT id FROM doctors WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()

    if doctor is None:
        conn.close()
        flash("Doctor profile not found.")
        return redirect(url_for("doctor_appointments"))

    doctor_id = doctor["id"]

    # Assign the patient if unassigned, or if already assigned to this doctor.
    cursor = conn.execute("""
        UPDATE appointments
        SET doctor_id = ?, status = 'Under Consultation'
        WHERE id = ?
        AND status = 'Pending'
        AND (doctor_id IS NULL OR doctor_id = ?)
    """, (doctor_id, appointment_id, doctor_id))

    if cursor.rowcount == 1:
        conn.commit()
        conn.close()

        flash("Consultation started successfully!")

        return redirect(url_for(
            "add_medical_record",
            appointment_id=appointment_id
        ))

    conn.close()

    flash("This patient is unavailable or already assigned to another doctor.")
    return redirect(url_for("doctor_appointments"))

    # Atomically assign the patient to this doctor.
    cursor = conn.execute("""
        UPDATE appointments
        SET doctor_id = ?, status = 'Under Consultation'
        WHERE id = ?
        AND status = 'Pending'
        AND doctor_id IS NULL
    """, (doctor_id, appointment_id))

    if cursor.rowcount == 1:
        conn.commit()
        conn.close()
        flash("Patient assigned to you. Consultation started!")
        return redirect(url_for(
            "add_medical_record",
            appointment_id=appointment_id
        ))

    # Check whether this patient is already assigned to this doctor.
    existing = conn.execute("""
        SELECT id FROM appointments
        WHERE id = ?
        AND doctor_id = ?
        AND status = 'Under Consultation'
    """, (appointment_id, doctor_id)).fetchone()

    conn.close()

    if existing:
        flash("You have already started this consultation.")
        return redirect(url_for(
            "add_medical_record",
            appointment_id=appointment_id
        ))

    flash("This patient is no longer available for consultation.")
    return redirect(url_for("doctor_appointments"))

if __name__ == "__main__":
    app.run(debug=True)


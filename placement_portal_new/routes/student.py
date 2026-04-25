from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_from_directory
from flask_login import login_required, current_user
from functools import wraps
from models import db, Student, PlacementDrive, Application
import os
import re
from datetime import date

student_bp = Blueprint('student', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}


def safe_filename(filename):
    """Sanitize filename without Werkzeug."""
    filename = os.path.basename(filename)
    filename = re.sub(r'[^\w\s\-.]', '', filename)
    filename = filename.strip('. ')
    return filename or 'upload'


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'student':
            flash('Student access required.', 'danger')
            return redirect(url_for('auth.login'))
        student = Student.query.filter_by(user_id=current_user.id).first()
        if not student or student.is_blacklisted:
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_student():
    return Student.query.filter_by(user_id=current_user.id).first()


@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    student = get_student()
    approved_drives = PlacementDrive.query.filter_by(status='approved').filter(
        PlacementDrive.application_deadline >= date.today()
    ).order_by(PlacementDrive.application_deadline).all()

    applied_ids = {a.drive_id for a in Application.query.filter_by(student_id=student.id).all()}
    my_applications = Application.query.filter_by(student_id=student.id).order_by(Application.application_date.desc()).all()

    return render_template('student/dashboard.html',
        student=student,
        approved_drives=approved_drives,
        applied_ids=applied_ids,
        my_applications=my_applications
    )


@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@student_required
def profile():
    student = get_student()
    if request.method == 'POST':
        student.full_name = request.form.get('full_name', student.full_name).strip()
        student.phone = request.form.get('phone', '').strip()
        student.department = request.form.get('department', '').strip()
        batch = request.form.get('batch_year', '').strip()
        student.batch_year = int(batch) if batch else student.batch_year
        cgpa = request.form.get('cgpa', '').strip()
        student.cgpa = float(cgpa) if cgpa else student.cgpa
        student.skills = request.form.get('skills', '').strip()
        student.bio = request.form.get('bio', '').strip()
        student.linkedin_url = request.form.get('linkedin_url', '').strip()
        student.github_url = request.form.get('github_url', '').strip()

        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename and allowed_file(file.filename):
                if student.resume_filename:
                    old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], student.resume_filename)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                filename = safe_filename(f"resume_{student.roll_number}_{file.filename}")
                file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
                student.resume_filename = filename

        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('student.profile'))

    return render_template('student/profile.html', student=student)


@student_bp.route('/drives')
@login_required
@student_required
def drives():
    student = get_student()
    search = request.args.get('search', '').strip()
    job_type = request.args.get('job_type', '').strip()
    query = PlacementDrive.query.filter_by(status='approved').filter(
        PlacementDrive.application_deadline >= date.today()
    )
    if search:
        query = query.filter(
            db.or_(
                PlacementDrive.job_title.ilike(f'%{search}%'),
                PlacementDrive.required_skills.ilike(f'%{search}%')
            )
        )
    if job_type:
        query = query.filter_by(job_type=job_type)
    drives = query.order_by(PlacementDrive.application_deadline).all()
    applied_ids = {a.drive_id for a in Application.query.filter_by(student_id=student.id).all()}
    return render_template('student/drives.html', drives=drives, applied_ids=applied_ids,
                           search=search, job_type=job_type, student=student)


@student_bp.route('/drives/<int:drive_id>')
@login_required
@student_required
def view_drive(drive_id):
    student = get_student()
    drive = PlacementDrive.query.filter_by(id=drive_id, status='approved').first_or_404()
    existing = Application.query.filter_by(student_id=student.id, drive_id=drive_id).first()
    return render_template('student/view_drive.html', drive=drive, existing=existing, student=student)


@student_bp.route('/drives/<int:drive_id>/apply', methods=['POST'])
@login_required
@student_required
def apply(drive_id):
    student = get_student()
    drive = PlacementDrive.query.filter_by(id=drive_id, status='approved').first_or_404()

    if drive.application_deadline < date.today():
        flash('Application deadline has passed.', 'danger')
        return redirect(url_for('student.view_drive', drive_id=drive_id))

    existing = Application.query.filter_by(student_id=student.id, drive_id=drive_id).first()
    if existing:
        flash('You have already applied for this drive.', 'warning')
        return redirect(url_for('student.view_drive', drive_id=drive_id))

    cover_letter = request.form.get('cover_letter', '').strip()
    app = Application(
        student_id=student.id,
        drive_id=drive_id,
        cover_letter=cover_letter,
        status='applied'
    )
    db.session.add(app)
    db.session.commit()
    flash('Application submitted successfully!', 'success')
    return redirect(url_for('student.applications'))


@student_bp.route('/applications')
@login_required
@student_required
def applications():
    student = get_student()
    status_filter = request.args.get('status', '').strip()
    query = Application.query.filter_by(student_id=student.id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    applications = query.order_by(Application.application_date.desc()).all()
    return render_template('student/applications.html', applications=applications,
                           status_filter=status_filter, student=student)


@student_bp.route('/history')
@login_required
@student_required
def history():
    student = get_student()
    applications = Application.query.filter_by(student_id=student.id).order_by(Application.application_date.desc()).all()
    return render_template('student/history.html', applications=applications, student=student)


@student_bp.route('/resume/<filename>')
@login_required
def download_resume(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

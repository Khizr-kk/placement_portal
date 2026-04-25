from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from models import db, Company, PlacementDrive, Application, Student
from datetime import date

company_bp = Blueprint('company', __name__)


def company_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'company':
            flash('Company access required.', 'danger')
            return redirect(url_for('auth.login'))
        company = Company.query.filter_by(user_id=current_user.id).first()
        if not company or company.approval_status != 'approved' or company.is_blacklisted:
            flash('Your company account is not active.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_company():
    return Company.query.filter_by(user_id=current_user.id).first()


@company_bp.route('/dashboard')
@login_required
@company_required
def dashboard():
    company = get_company()
    drives = PlacementDrive.query.filter_by(company_id=company.id).order_by(PlacementDrive.created_at.desc()).all()
    drive_stats = []
    for drive in drives:
        count = Application.query.filter_by(drive_id=drive.id).count()
        drive_stats.append({'drive': drive, 'applicants': count})
    total_applicants = Application.query.join(PlacementDrive).filter(PlacementDrive.company_id == company.id).count()
    selected = Application.query.join(PlacementDrive).filter(
        PlacementDrive.company_id == company.id,
        Application.status == 'selected'
    ).count()
    return render_template('company/dashboard.html', company=company, drive_stats=drive_stats,
                           total_applicants=total_applicants, selected=selected)


@company_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@company_required
def profile():
    company = get_company()
    if request.method == 'POST':
        company.company_name = request.form.get('company_name', company.company_name).strip()
        company.hr_contact_name = request.form.get('hr_contact_name', '').strip()
        company.hr_email = request.form.get('hr_email', '').strip()
        company.hr_phone = request.form.get('hr_phone', '').strip()
        company.website = request.form.get('website', '').strip()
        company.industry = request.form.get('industry', '').strip()
        company.description = request.form.get('description', '').strip()
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('company.profile'))
    return render_template('company/profile.html', company=company)


@company_bp.route('/drives/create', methods=['GET', 'POST'])
@login_required
@company_required
def create_drive():
    company = get_company()
    if request.method == 'POST':
        job_title = request.form.get('job_title', '').strip()
        job_description = request.form.get('job_description', '').strip()
        eligibility = request.form.get('eligibility_criteria', '').strip()
        package = request.form.get('package_lpa', '').strip()
        job_type = request.form.get('job_type', '').strip()
        location = request.form.get('location', '').strip()
        required_skills = request.form.get('required_skills', '').strip()
        min_cgpa = request.form.get('min_cgpa', '0').strip()
        deadline = request.form.get('application_deadline', '').strip()

        if not job_title or not job_description or not deadline:
            flash('Please fill all required fields.', 'danger')
            return render_template('company/create_drive.html', company=company)

        drive = PlacementDrive(
            company_id=company.id,
            job_title=job_title,
            job_description=job_description,
            eligibility_criteria=eligibility,
            package_lpa=float(package) if package else None,
            job_type=job_type,
            location=location,
            required_skills=required_skills,
            min_cgpa=float(min_cgpa) if min_cgpa else 0.0,
            application_deadline=date.fromisoformat(deadline),
            status='pending'
        )
        db.session.add(drive)
        db.session.commit()
        flash('Placement drive created and sent for admin approval.', 'success')
        return redirect(url_for('company.drives'))

    return render_template('company/create_drive.html', company=company)


@company_bp.route('/drives')
@login_required
@company_required
def drives():
    company = get_company()
    drives = PlacementDrive.query.filter_by(company_id=company.id).order_by(PlacementDrive.created_at.desc()).all()
    return render_template('company/drives.html', drives=drives, company=company)


@company_bp.route('/drives/<int:drive_id>/edit', methods=['GET', 'POST'])
@login_required
@company_required
def edit_drive(drive_id):
    company = get_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    if request.method == 'POST':
        drive.job_title = request.form.get('job_title', drive.job_title).strip()
        drive.job_description = request.form.get('job_description', drive.job_description).strip()
        drive.eligibility_criteria = request.form.get('eligibility_criteria', '').strip()
        pkg = request.form.get('package_lpa', '').strip()
        drive.package_lpa = float(pkg) if pkg else None
        drive.job_type = request.form.get('job_type', '').strip()
        drive.location = request.form.get('location', '').strip()
        drive.required_skills = request.form.get('required_skills', '').strip()
        mcgpa = request.form.get('min_cgpa', '0').strip()
        drive.min_cgpa = float(mcgpa) if mcgpa else 0.0
        deadline = request.form.get('application_deadline', '').strip()
        if deadline:
            drive.application_deadline = date.fromisoformat(deadline)
        drive.status = 'pending'
        db.session.commit()
        flash('Drive updated and re-submitted for admin approval.', 'success')
        return redirect(url_for('company.drives'))
    return render_template('company/edit_drive.html', drive=drive, company=company)


@company_bp.route('/drives/<int:drive_id>/close', methods=['POST'])
@login_required
@company_required
def close_drive(drive_id):
    company = get_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    drive.status = 'closed'
    db.session.commit()
    flash('Drive closed.', 'info')
    return redirect(url_for('company.drives'))


@company_bp.route('/drives/<int:drive_id>/delete', methods=['POST'])
@login_required
@company_required
def delete_drive(drive_id):
    company = get_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    db.session.delete(drive)
    db.session.commit()
    flash('Drive deleted.', 'success')
    return redirect(url_for('company.drives'))


@company_bp.route('/drives/<int:drive_id>/applications')
@login_required
@company_required
def view_applications(drive_id):
    company = get_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    status_filter = request.args.get('status', '').strip()
    query = Application.query.filter_by(drive_id=drive_id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    applications = query.order_by(Application.application_date.desc()).all()
    return render_template('company/applications.html', drive=drive, applications=applications,
                           status_filter=status_filter, company=company)


@company_bp.route('/applications/<int:app_id>/update', methods=['POST'])
@login_required
@company_required
def update_application(app_id):
    company = get_company()
    app = Application.query.get_or_404(app_id)
    PlacementDrive.query.filter_by(id=app.drive_id, company_id=company.id).first_or_404()
    new_status = request.form.get('status', '').strip()
    remarks = request.form.get('remarks', '').strip()
    if new_status in ['applied', 'shortlisted', 'selected', 'rejected']:
        app.status = new_status
        app.remarks = remarks
        db.session.commit()
        flash('Application status updated.', 'success')
    return redirect(url_for('company.view_applications', drive_id=app.drive_id))

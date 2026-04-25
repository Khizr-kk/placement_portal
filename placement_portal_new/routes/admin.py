from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from models import db, User, Student, Company, PlacementDrive, Application

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_students = Student.query.count()
    total_companies = Company.query.filter_by(approval_status='approved').count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()
    pending_companies = Company.query.filter_by(approval_status='pending').count()
    pending_drives = PlacementDrive.query.filter_by(status='pending').count()
    selected_count = Application.query.filter_by(status='selected').count()

    recent_applications = Application.query.order_by(Application.application_date.desc()).limit(5).all()
    recent_drives = PlacementDrive.query.order_by(PlacementDrive.created_at.desc()).limit(5).all()

    app_status_counts = {
        'applied': Application.query.filter_by(status='applied').count(),
        'shortlisted': Application.query.filter_by(status='shortlisted').count(),
        'selected': Application.query.filter_by(status='selected').count(),
        'rejected': Application.query.filter_by(status='rejected').count(),
    }

    return render_template('admin/dashboard.html',
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        pending_companies=pending_companies,
        pending_drives=pending_drives,
        selected_count=selected_count,
        recent_applications=recent_applications,
        recent_drives=recent_drives,
        app_status_counts=app_status_counts
    )


@admin_bp.route('/companies')
@login_required
@admin_required
def companies():
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()
    query = Company.query
    if search:
        query = query.filter(Company.company_name.ilike(f'%{search}%'))
    if status_filter:
        query = query.filter_by(approval_status=status_filter)
    companies = query.order_by(Company.created_at.desc()).all()
    return render_template('admin/companies.html', companies=companies, search=search, status_filter=status_filter)


@admin_bp.route('/companies/<int:company_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.approval_status = 'approved'
    db.session.commit()
    flash(f'{company.company_name} has been approved.', 'success')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.approval_status = 'rejected'
    db.session.commit()
    flash(f'{company.company_name} has been rejected.', 'warning')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>/blacklist', methods=['POST'])
@login_required
@admin_required
def blacklist_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.is_blacklisted = not company.is_blacklisted
    status = 'blacklisted' if company.is_blacklisted else 'unblacklisted'
    db.session.commit()
    flash(f'{company.company_name} has been {status}.', 'info')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_company(company_id):
    company = Company.query.get_or_404(company_id)
    user = company.user
    db.session.delete(company)
    db.session.delete(user)
    db.session.commit()
    flash('Company deleted successfully.', 'success')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/students')
@login_required
@admin_required
def students():
    search = request.args.get('search', '').strip()
    dept_filter = request.args.get('department', '').strip()
    query = Student.query
    if search:
        query = query.join(User).filter(
            db.or_(
                Student.full_name.ilike(f'%{search}%'),
                Student.roll_number.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%')
            )
        )
    if dept_filter:
        query = query.filter(Student.department.ilike(f'%{dept_filter}%'))
    students = query.order_by(Student.created_at.desc()).all()
    departments = db.session.query(Student.department).distinct().all()
    departments = [d[0] for d in departments if d[0]]
    return render_template('admin/students.html', students=students, search=search,
                           dept_filter=dept_filter, departments=departments)


@admin_bp.route('/students/<int:student_id>/blacklist', methods=['POST'])
@login_required
@admin_required
def blacklist_student(student_id):
    student = Student.query.get_or_404(student_id)
    student.is_blacklisted = not student.is_blacklisted
    status = 'blacklisted' if student.is_blacklisted else 'unblacklisted'
    db.session.commit()
    flash(f'{student.full_name} has been {status}.', 'info')
    return redirect(url_for('admin.students'))


@admin_bp.route('/students/<int:student_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    user = student.user
    db.session.delete(student)
    db.session.delete(user)
    db.session.commit()
    flash('Student deleted successfully.', 'success')
    return redirect(url_for('admin.students'))


@admin_bp.route('/students/<int:student_id>')
@login_required
@admin_required
def view_student(student_id):
    student = Student.query.get_or_404(student_id)
    applications = Application.query.filter_by(student_id=student_id).order_by(Application.application_date.desc()).all()
    return render_template('admin/view_student.html', student=student, applications=applications)


@admin_bp.route('/drives')
@login_required
@admin_required
def drives():
    status_filter = request.args.get('status', '').strip()
    query = PlacementDrive.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    drives = query.order_by(PlacementDrive.created_at.desc()).all()
    return render_template('admin/drives.html', drives=drives, status_filter=status_filter)


@admin_bp.route('/drives/<int:drive_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'approved'
    db.session.commit()
    flash(f'Drive "{drive.job_title}" approved.', 'success')
    return redirect(url_for('admin.drives'))


@admin_bp.route('/drives/<int:drive_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'rejected'
    db.session.commit()
    flash(f'Drive "{drive.job_title}" rejected.', 'warning')
    return redirect(url_for('admin.drives'))


@admin_bp.route('/drives/<int:drive_id>/close', methods=['POST'])
@login_required
@admin_required
def close_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'closed'
    db.session.commit()
    flash(f'Drive "{drive.job_title}" closed.', 'info')
    return redirect(url_for('admin.drives'))


@admin_bp.route('/drives/<int:drive_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    db.session.delete(drive)
    db.session.commit()
    flash('Drive deleted successfully.', 'success')
    return redirect(url_for('admin.drives'))


@admin_bp.route('/drives/<int:drive_id>')
@login_required
@admin_required
def view_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    applications = Application.query.filter_by(drive_id=drive_id).order_by(Application.application_date.desc()).all()
    return render_template('admin/view_drive.html', drive=drive, applications=applications)


@admin_bp.route('/applications')
@login_required
@admin_required
def applications():
    status_filter = request.args.get('status', '').strip()
    query = Application.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    applications = query.order_by(Application.application_date.desc()).all()
    return render_template('admin/applications.html', applications=applications, status_filter=status_filter)

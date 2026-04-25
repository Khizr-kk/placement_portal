from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Student, Company, generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    return render_template('index.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', '').strip()

        user = User.query.filter_by(email=email, role=role).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid credentials. Please try again.', 'danger')
            return render_template('login.html')

        if not user.is_active:
            flash('Your account has been deactivated. Contact admin.', 'danger')
            return render_template('login.html')

        if role == 'company':
            company = Company.query.filter_by(user_id=user.id).first()
            if company and company.approval_status != 'approved':
                flash('Your company registration is pending admin approval.', 'warning')
                return render_template('login.html')
            if company and company.is_blacklisted:
                flash('Your company has been blacklisted.', 'danger')
                return render_template('login.html')

        if role == 'student':
            student = Student.query.filter_by(user_id=user.id).first()
            if student and student.is_blacklisted:
                flash('Your account has been blacklisted. Contact admin.', 'danger')
                return render_template('login.html')

        login_user(user)
        flash('Welcome back!', 'success')
        return redirect(url_for(f'{role}.dashboard'))

    return render_template('login.html')


@auth_bp.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        full_name = request.form.get('full_name', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        department = request.form.get('department', '').strip()
        batch_year = request.form.get('batch_year', '').strip()
        cgpa = request.form.get('cgpa', '').strip()
        phone = request.form.get('phone', '').strip()

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('register_student.html')
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('register_student.html')
        if Student.query.filter_by(roll_number=roll_number).first():
            flash('Roll number already registered.', 'danger')
            return render_template('register_student.html')

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role='student',
            is_active=True
        )
        db.session.add(user)
        db.session.flush()

        student = Student(
            user_id=user.id,
            full_name=full_name,
            roll_number=roll_number,
            department=department,
            batch_year=int(batch_year) if batch_year else None,
            cgpa=float(cgpa) if cgpa else None,
            phone=phone
        )
        db.session.add(student)
        db.session.commit()
        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register_student.html')


@auth_bp.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        company_name = request.form.get('company_name', '').strip()
        hr_contact_name = request.form.get('hr_contact_name', '').strip()
        hr_email = request.form.get('hr_email', '').strip()
        hr_phone = request.form.get('hr_phone', '').strip()
        website = request.form.get('website', '').strip()
        industry = request.form.get('industry', '').strip()
        description = request.form.get('description', '').strip()

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('register_company.html')
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('register_company.html')

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role='company',
            is_active=True
        )
        db.session.add(user)
        db.session.flush()

        company = Company(
            user_id=user.id,
            company_name=company_name,
            hr_contact_name=hr_contact_name,
            hr_email=hr_email,
            hr_phone=hr_phone,
            website=website,
            industry=industry,
            description=description,
            approval_status='pending'
        )
        db.session.add(company)
        db.session.commit()
        flash('Company registered! Awaiting admin approval before you can log in.', 'info')
        return redirect(url_for('auth.login'))

    return render_template('register_company.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('auth.login'))

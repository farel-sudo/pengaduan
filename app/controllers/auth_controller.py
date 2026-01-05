from datetime import timedelta
from flask import render_template, redirect, url_for, flash, request, session, current_app
from app import db, bcrypt
from app.models.user import User
from flask_login import login_user, logout_user, current_user

def show_register_page():
    if current_user.is_authenticated:
        if current_user.role == 'super_admin':
            return redirect(url_for('superadmin.dashboard'))
        elif current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('user.dashboard'))
    return render_template('auth/register.html', title='Register')

def register_user():
    if current_user.is_authenticated:
        if current_user.role == 'super_admin':
            return redirect(url_for('superadmin.dashboard'))
        elif current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('user.dashboard'))
    
    fullName = request.form.get('fullName')
    email = request.form.get('email')
    phone = request.form.get('phone')
    password = request.form.get('password')
    
    # Validasi apakah email atau nomor telepon sudah ada (lebih efisien)
    existing_user = User.query.filter((User.email == email) | (User.phone == phone)).first()
    if existing_user:
        flash('Email atau nomor telepon sudah terdaftar.', 'danger')
        return redirect(url_for('auth.register'))

    # --- Logika Penentuan Role Otomatis ---
    user_count = User.query.count()
    if user_count == 0:
        role = 'super_admin'
    elif user_count == 1:
        role = 'admin'
    else:
        role = 'user'


    
    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    new_user = User(fullName=fullName, email=email, phone=phone, password=hashed_password, role=role)
    db.session.add(new_user)
    db.session.commit()
    flash(f'Akun Anda telah berhasil dibuat sebagai {role}. Silakan login.', 'success')
    return redirect(url_for('auth.login'))

def show_login_page():
    if current_user.is_authenticated:
        if current_user.role == 'super_admin':
            return redirect(url_for('superadmin.dashboard'))
        elif current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('user.dashboard'))
    return render_template('auth/login.html', title='Login')

def login():
    user = User.query.filter_by(email=request.form.get('email')).first()
    if user and bcrypt.check_password_hash(user.password, request.form.get('password')):
        login_user(user, remember=False)
        session.permanent = True
        current_app.permanent_session_lifetime = timedelta(minutes=10)
        if user.role == 'super_admin':
            return redirect(url_for('superadmin.dashboard'))
        elif user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        else:
            return redirect(url_for('user.dashboard'))
    else:
        flash('Login gagal. Periksa kembali email dan password Anda.', 'danger')
        return redirect(url_for('auth.login'))

def logout():
    logout_user()
    flash('Anda telah berhasil logout.', 'info')
    return redirect(url_for('auth.login'))


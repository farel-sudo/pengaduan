from flask import render_template, request, flash, redirect, url_for
from sqlalchemy import func
from datetime import datetime
from app import db, bcrypt
from app.models.user import User
from app.models.complaint import Complaint
from app.models.category import Category
from app.models.activity_log import ActivityLog
from app.models.system_setting import SystemSetting
from app.services.ai_service import ai_service
from flask_login import current_user

def log_activity(action):
    """Mencatat aktivitas user ke database."""
    if current_user.is_authenticated:
        log = ActivityLog(user_id=current_user.id, action=action)
        db.session.add(log)
        db.session.commit()

def show_dashboard():
    """Menampilkan halaman dashboard untuk superadmin dengan data statistik."""
    total_pengaduan = Complaint.query.count()
    total_users = User.query.filter_by(role='user').count()
    total_admins = User.query.filter_by(role='admin').count()
    pengaduan_selesai = Complaint.query.filter_by(status='Selesai').count()

    # --- Statistik Bulanan (Tahun Ini) ---
    current_year = datetime.now().year
    
    # Query untuk menghitung jumlah pengaduan per bulan
    stats = db.session.query(
        func.extract('month', Complaint.tanggal_lapor),
        func.count(Complaint.id)
    ).filter(
        func.extract('year', Complaint.tanggal_lapor) == current_year
    ).group_by(
        func.extract('month', Complaint.tanggal_lapor)
    ).all()

    # Inisialisasi list 12 bulan dengan nilai 0
    monthly_stats = [0] * 12
    for month, count in stats:
        if month:
            monthly_stats[int(month) - 1] = count

    return render_template(
        'superadmin/dashboardsuperadmin.html',
        title='Dashboard Superadmin',
        total_pengaduan=total_pengaduan,
        total_users=total_users,
        total_admins=total_admins,
        pengaduan_selesai=pengaduan_selesai,
        monthly_stats=monthly_stats
    )


def show_category_management():
    """Menampilkan halaman manajemen kategori."""
    categories = Category.query.order_by(Category.name).all()
    return render_template('superadmin/kategoripengaduan.html', title='Kategori Pengaduan', categories=categories)

def add_category():
    """Menambahkan kategori baru."""
    name = request.form.get('name')
    description = request.form.get('description')
    status = request.form.get('status')

    if not name:
        flash('Nama kategori tidak boleh kosong.', 'danger')
        return redirect(url_for('superadmin.category_management'))

    existing_category = Category.query.filter_by(name=name).first()
    if existing_category:
        flash('Kategori dengan nama tersebut sudah ada.', 'danger')
        return redirect(url_for('superadmin.category_management'))

    new_category = Category(
        name=name,
        description=description,
        is_active=(status == 'Aktif')
    )
    db.session.add(new_category)
    db.session.commit()
    log_activity(f"Menambahkan kategori baru: {name}")
    flash(f'Kategori "{name}" berhasil ditambahkan.', 'success')
    return redirect(url_for('superadmin.category_management'))

def delete_category(category_id):
    """Menghapus kategori."""
    category_to_delete = Category.query.get_or_404(category_id)
    
    # Optional: Cek apakah kategori sedang digunakan sebelum menghapus
    # ...
    db.session.delete(category_to_delete)
    db.session.commit()
    log_activity(f"Menghapus kategori: {category_to_delete.name}")
    flash(f'Kategori "{category_to_delete.name}" berhasil dihapus.', 'success')
    return redirect(url_for('superadmin.category_management'))

def show_user_management():
    """Menampilkan halaman manajemen user."""
    # Ambil semua user kecuali superadmin yang sedang login
    users = User.query.filter(User.id != current_user.id).order_by(User.fullName).all()
    return render_template('superadmin/manajemenuser.html', title='Manajemen User', users=users)

def add_user():
    """Menambahkan user atau admin baru dari form modal."""
    fullName = request.form.get('fullName')
    email = request.form.get('email')
    phone = request.form.get('phone')
    password = request.form.get('password')
    role = request.form.get('role')

    # Validasi
    if not all([fullName, email, phone, password, role]):
        flash('Semua field wajib diisi.', 'danger')
        return redirect(url_for('superadmin.user_management'))

    existing_user = User.query.filter((User.email == email) | (User.phone == phone)).first()
    if existing_user:
        flash('Email atau nomor telepon sudah terdaftar.', 'danger')
        return redirect(url_for('superadmin.user_management'))

    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    new_user = User(fullName=fullName, email=email, phone=phone, password=hashed_password, role=role)
    
    db.session.add(new_user)
    db.session.commit()
    log_activity(f"Menambahkan user baru: {fullName} ({role})")
    flash(f'User {fullName} dengan role {role} berhasil ditambahkan.', 'success')
    return redirect(url_for('superadmin.user_management'))

def delete_user(user_id):
    """Menghapus user."""
    user_to_delete = User.query.get_or_404(user_id)
    db.session.delete(user_to_delete)
    db.session.commit()
    log_activity(f"Menghapus user: {user_to_delete.fullName}")
    flash(f'User {user_to_delete.fullName} berhasil dihapus.', 'success')
    return redirect(url_for('superadmin.user_management'))

def show_all_complaints():
    """Menampilkan semua pengaduan dengan filter."""
    status = request.args.get('status')
    date_str = request.args.get('date')
    category = request.args.get('category')

    query = Complaint.query

    if status and status != 'Semua':
        query = query.filter(Complaint.status == status)
    
    if date_str:
        query = query.filter(func.date(Complaint.tanggal_lapor) == date_str)

    if category and category != 'Semua':
        query = query.filter(Complaint.kategori == category)

    complaints = query.order_by(Complaint.tanggal_lapor.desc()).all()
    categories = Category.query.order_by(Category.name).all()

    return render_template(
        'superadmin/semuapengaduan.html',
        title='Semua Pengaduan',
        complaints=complaints,
        categories=categories,
        filter_status=status,
        filter_date=date_str,
        filter_category=category
    )

def show_complaint_detail(complaint_id):
    """Menampilkan detail pengaduan."""
    complaint = Complaint.query.get_or_404(complaint_id)
    # Kita bisa menggunakan template detail yang sama dengan admin atau buat baru
    return render_template('superadmin/detailpengaduan.html', complaint=complaint)


def show_activity_logs():
    """Menampilkan halaman log aktivitas."""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = ActivityLog.query

    if start_date:
        query = query.filter(func.date(ActivityLog.timestamp) >= start_date)
    if end_date:
        query = query.filter(func.date(ActivityLog.timestamp) <= end_date)

    # Urutkan dari yang terbaru
    logs = query.order_by(ActivityLog.timestamp.desc()).all()

    return render_template('superadmin/logaktivitas.html', title='Log Aktivitas', logs=logs, start_date=start_date, end_date=end_date)

def show_ai_panel():
    """Menampilkan halaman panel AI."""
    status = ai_service.get_status()
    
    # Ambil contoh klasifikasi dinamis (ambil 3 pengaduan acak)
    sample_predictions = []
    if status['active']:
        import random
        complaints = Complaint.query.all()
        if complaints:
            samples = random.sample(complaints, min(len(complaints), 3))
            for c in samples:
                text = f"{c.judul} {c.deskripsi}"
                pred = ai_service.predict(text)
                sample_predictions.append({
                    'text': c.judul,
                    'actual': c.kategori,
                    'predicted': pred
                })

    return render_template('superadmin/panelai.html', title='Panel AI', status=status, samples=sample_predictions)

def train_ai():
    success, message = ai_service.train_model()
    flash(message, 'success' if success else 'danger')
    if success: log_activity("Melatih ulang model AI")
    return redirect(url_for('superadmin.ai_panel'))

def reset_ai():
    success, message = ai_service.reset_model()
    flash(message, 'success' if success else 'danger')
    if success: log_activity("Mereset model AI")
    return redirect(url_for('superadmin.ai_panel'))

def test_ai_manual():
    """Mengetes model AI dengan input teks manual."""
    text = request.form.get('test_text')
    if not text:
        flash('Masukkan teks untuk simulasi.', 'warning')
    else:
        prediction = ai_service.predict(text)
        result = prediction if prediction else "Model belum siap / Gagal memprediksi"
        flash(f'Simulasi: "{text}" \u2192 Terdeteksi sebagai: {result}', 'info')
    return redirect(url_for('superadmin.ai_panel'))

def show_system_settings():
    """Menampilkan halaman pengaturan sistem."""
    # Ambil pengaturan pertama, jika belum ada buat default
    settings = SystemSetting.query.first()
    if not settings:
        settings = SystemSetting()
        db.session.add(settings)
        db.session.commit()
    
    return render_template('superadmin/pengaturansistem.html', title='Pengaturan Sistem', settings=settings)

def update_system_settings():
    """Memperbarui pengaturan sistem."""
    settings = SystemSetting.query.first()
    if not settings:
        settings = SystemSetting()
        db.session.add(settings)
    
    settings.site_name = request.form.get('site_name')
    settings.institution_name = request.form.get('institution_name')
    settings.notification_email = request.form.get('notification_email')
    settings.theme_color = request.form.get('theme_color')
    
    db.session.commit()
    log_activity("Memperbarui pengaturan sistem")
    flash('Pengaturan sistem berhasil diperbarui.', 'success')
    return redirect(url_for('superadmin.system_settings'))
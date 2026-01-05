import os
from datetime import datetime
from flask import render_template, request, flash, redirect, url_for, current_app, abort, jsonify
from flask_login import current_user, login_user
from werkzeug.utils import secure_filename
from app.models.category import Category
from app import db, bcrypt
from app.models.complaint import Complaint
from app.models.user import User
from app.services.ai_service import ai_service

def show_dashboard():
    # Query dasar untuk semua pengaduan milik user yang sedang login
    user_complaints_query = Complaint.query.filter_by(user_id=current_user.id)

    # Menghitung statistik untuk kartu KPI
    total_pengaduan = user_complaints_query.count()
    pengaduan_proses = user_complaints_query.filter(Complaint.status == 'Proses').count()
    pengaduan_selesai = user_complaints_query.filter(Complaint.status == 'Selesai').count()

    # Mengambil 5 pengaduan terbaru untuk ditampilkan di tabel
    pengaduan_terbaru = user_complaints_query.order_by(Complaint.tanggal_lapor.desc()).limit(5).all()

    return render_template(
        'user/dashboarduser.html',
        title='Dashboard',
        total_pengaduan=total_pengaduan,
        pengaduan_proses=pengaduan_proses,
        pengaduan_selesai=pengaduan_selesai,
        pengaduan_terbaru=pengaduan_terbaru
    )

def show_create_complaint_page():
    # Ambil kategori yang aktif saja
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('user/buatpengaduanbaru.html', categories=categories)

def show_history_page():
    # Mengambil parameter dari URL untuk filter dan pencarian
    search_query = request.args.get('q', '')
    status_filter = request.args.get('status', 'all')

    # Query dasar untuk mengambil pengaduan milik user yang login
    query = Complaint.query.filter_by(user_id=current_user.id)

    if search_query:
        query = query.filter(Complaint.judul.ilike(f'%{search_query}%'))
    
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)

    # Mengurutkan berdasarkan yang paling baru dan mengambil semua hasilnya
    complaints = query.order_by(Complaint.tanggal_lapor.desc()).all()

    return render_template('user/riwayatpengaduan.html', title='Riwayat Pengaduan',
                           complaints=complaints, search_query=search_query, status_filter=status_filter)

def show_profile_page():
    return render_template('user/profil.html', title='Profil Saya')

def update_profile():
    # --- Update Info Profil ---
    new_fullName = request.form.get('fullName')
    new_phone = request.form.get('phone')

    # Validasi jika nomor telepon diubah dan sudah ada yang pakai
    if new_phone != current_user.phone:
        existing_user = User.query.filter_by(phone=new_phone).first()
        if existing_user:
            flash('Nomor telepon sudah terdaftar. Silakan gunakan nomor lain.', 'danger')
            return redirect(url_for('user.profile'))
    
    current_user.fullName = new_fullName
    current_user.phone = new_phone

    # --- Ganti Password ---
    old_password = request.form.get('old_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    password_changed = False
    # Hanya proses jika password lama diisi
    if old_password:
        if not bcrypt.check_password_hash(current_user.password, old_password):
            flash('Password lama yang Anda masukkan salah.', 'danger')
            return redirect(url_for('user.profile'))
        
        if not new_password or new_password != confirm_password:
            flash('Password baru tidak cocok atau kosong. Silakan coba lagi.', 'danger')
            return redirect(url_for('user.profile'))
        
        current_user.password = bcrypt.generate_password_hash(new_password).decode('utf-8')
        password_changed = True

    db.session.commit()

    flash_message = 'Profil dan password berhasil diperbarui.' if password_changed else 'Informasi profil berhasil diperbarui.'
    flash(flash_message, 'success')
    return redirect(url_for('user.profile'))


def submit_complaint():
    judul = request.form.get('judul')
    kategori = request.form.get('kategori')
    deskripsi = request.form.get('deskripsi')
    lokasi = request.form.get('lokasi')
    tanggal_kejadian_str = request.form.get('tanggal_kejadian')
    tanggal_kejadian = datetime.strptime(tanggal_kejadian_str, '%Y-%m-%d').date()

    foto_filename = None
    if 'bukti_foto' in request.files:
        file = request.files['bukti_foto']
        if file and file.filename != '':
            foto_filename = secure_filename(file.filename)
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], foto_filename))

    new_complaint = Complaint(
        judul=judul,
        kategori=kategori,
        deskripsi=deskripsi,
        lokasi=lokasi,
        tanggal_kejadian=tanggal_kejadian,
        foto_bukti=foto_filename,
        user_id=current_user.id
    )

    db.session.add(new_complaint)
    db.session.commit()
    flash('Pengaduan Anda telah berhasil dikirim.', 'success')
    return redirect(url_for('user.history'))

def show_complaint_detail(complaint_id):
    """Menampilkan halaman detail pengaduan untuk user."""
    complaint = Complaint.query.get_or_404(complaint_id)
    
    # Pastikan user hanya bisa melihat pengaduannya sendiri
    if complaint.user_id != current_user.id:
        abort(403) # Forbidden access
        
    return render_template('user/detailpengaduan.html', title='Detail Pengaduan', complaint=complaint)

def get_prediction():
    """API untuk memprediksi kategori berdasarkan teks."""
    text = request.args.get('text', '')
    if not text:
        return jsonify({'category': None})
    
    prediction = ai_service.predict(text)
    return jsonify({'category': prediction})
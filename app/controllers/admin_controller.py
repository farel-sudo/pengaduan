from flask import render_template, request, redirect, url_for, flash
from app import db
from datetime import datetime, timedelta
from app.models.complaint import Complaint
from app.models.user import User

def show_dashboard():
    """Menampilkan halaman dashboard admin."""
    # Ambil data statistik dari database
    total_pengaduan = Complaint.query.count()
    pengaduan_pending = Complaint.query.filter_by(status='Pending').count()
    pengaduan_proses = Complaint.query.filter_by(status='Proses').count()
    pengaduan_selesai = Complaint.query.filter_by(status='Selesai').count()
    
    # Ambil 5 pengaduan terbaru
    pengaduan_terbaru = Complaint.query.filter(Complaint.status != 'Selesai').order_by(Complaint.tanggal_lapor.desc()).limit(5).all()

    return render_template(
        'admin/dashboardadmin.html',
        title='Dashboard Admin',
        total_pengaduan=total_pengaduan,
        pengaduan_pending=pengaduan_pending,
        pengaduan_proses=pengaduan_proses,
        pengaduan_selesai=pengaduan_selesai,
        pengaduan_terbaru=pengaduan_terbaru)

def show_complaint_list():
    """Menampilkan daftar semua pengaduan untuk admin dengan filter."""
    search_query = request.args.get('q', '')
    status_filter = request.args.get('status', 'all')

    # Query dasar untuk mengambil semua pengaduan dan join dengan user untuk mendapatkan nama pelapor
    query = db.session.query(Complaint).join(User).filter(Complaint.status != 'Selesai')

    if search_query:
        # Filter berdasarkan judul pengaduan atau nama pelapor
        query = query.filter(
            db.or_(
                Complaint.judul.ilike(f'%{search_query}%'),
                User.fullName.ilike(f'%{search_query}%')
            )
        )
    
    if status_filter != 'all':
        query = query.filter(Complaint.status == status_filter)

    # Mengurutkan berdasarkan yang paling baru
    complaints = query.order_by(Complaint.tanggal_lapor.desc()).all()

    return render_template('admin/daftarpengaduan.html', title='Daftar Pengaduan',
                           complaints=complaints, search_query=search_query, status_filter=status_filter)


def show_history_list():
    """Menampilkan halaman riwayat pengaduan untuk admin."""
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')

    # Query dasar untuk mengambil pengaduan yang sudah selesai dan join dengan user
    query = db.session.query(Complaint).join(User).filter(Complaint.status == 'Selesai')

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            query = query.filter(Complaint.tanggal_lapor >= start_date)
        except ValueError:
            pass  # Abaikan jika format tanggal salah

    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
            # Tambah 1 hari ke end_date untuk membuatnya inklusif (sampai akhir hari)
            query = query.filter(Complaint.tanggal_lapor < end_date + timedelta(days=1))
        except ValueError:
            pass  # Abaikan jika format tanggal salah

    complaints = query.order_by(Complaint.tanggal_lapor.desc()).all()

    return render_template('admin/riwayatpengaduan.html', title='Riwayat Pengaduan',
                           complaints=complaints, start_date=start_date_str, end_date=end_date_str)

def show_complaint_detail(complaint_id):
    """Menampilkan halaman detail pengaduan."""
    complaint = Complaint.query.get_or_404(complaint_id)
    return render_template('admin/detailpengaduanadmin.html', title='Detail Pengaduan', complaint=complaint)

def update_complaint_status(complaint_id):
    """Memperbarui status pengaduan."""
    complaint = Complaint.query.get_or_404(complaint_id)
    new_status = request.form.get('status')
    
    if new_status:
        complaint.status = new_status
        db.session.commit()
        flash('Status pengaduan berhasil diperbarui.', 'success')
    
    return redirect(url_for('admin.complaint_detail', complaint_id=complaint_id))
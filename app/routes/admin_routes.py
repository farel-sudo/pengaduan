from flask import Blueprint
from app.controllers import admin_controller
from app.decorators import admin_required
from flask_login import login_required

admin = Blueprint('admin', __name__, url_prefix='/admin')

@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    return admin_controller.show_dashboard()

@admin.route('/daftar-pengaduan')
@login_required
@admin_required
def complaint_list():
    return admin_controller.show_complaint_list()


@admin.route('/riwayat-pengaduan')
@login_required
@admin_required
def history_list():
    return admin_controller.show_history_list()

@admin.route('/pengaduan/<int:complaint_id>')
@login_required
@admin_required
def complaint_detail(complaint_id):
    return admin_controller.show_complaint_detail(complaint_id)

@admin.route('/pengaduan/<int:complaint_id>/update', methods=['POST'])
@login_required
@admin_required
def update_status(complaint_id):
    return admin_controller.update_complaint_status(complaint_id)
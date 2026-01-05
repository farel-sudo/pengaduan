from flask import Blueprint, request, abort
from app.controllers import user_controller
from flask_login import login_required, current_user
from app.models.complaint import Complaint

user = Blueprint('user', __name__)

@user.route('/dashboard')
@login_required
def dashboard():
    return user_controller.show_dashboard()

@user.route('/buat-pengaduan', methods=['GET', 'POST'])
@login_required
def create_complaint():
    if request.method == 'POST':
        return user_controller.submit_complaint()
    return user_controller.show_create_complaint_page()

@user.route('/riwayat-pengaduan')
@login_required
def history():
    return user_controller.show_history_page()

@user.route('/profil', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        return user_controller.update_profile()
    return user_controller.show_profile_page()

@user.route('/pengaduhan/<int:complaint_id>')
@login_required
def complaint_detail(complaint_id):
    return user_controller.show_complaint_detail(complaint_id)

@user.route('/api/predict')
@login_required
def predict():
    return user_controller.get_prediction()

from flask import Blueprint, request
from app.controllers import auth_controller
from flask import Blueprint, request, redirect, url_for
from app.controllers import auth_controller
from flask_login import login_required, current_user

auth = Blueprint('auth', __name__)

@auth.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('user.dashboard'))
    return redirect(url_for('auth.login'))

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        return auth_controller.register_user()
    return auth_controller.show_register_page()

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        return auth_controller.login()
    return auth_controller.show_login_page()

@auth.route('/logout')
@login_required
def logout():
    return auth_controller.logout()

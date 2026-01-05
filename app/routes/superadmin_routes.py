from flask import Blueprint
from app.controllers import superadmin_controller
from app.decorators import superadmin_required
from flask_login import login_required

superadmin = Blueprint('superadmin', __name__, url_prefix='/superadmin')

@superadmin.context_processor
def inject_system_settings():
    from app.models.system_setting import SystemSetting
    settings = SystemSetting.query.first()
    if not settings:
        settings = SystemSetting(site_name='Sistem Pengaduan', theme_color='blue')
    return dict(system_settings=settings)

@superadmin.route('/dashboard')
@login_required
@superadmin_required
def dashboard():
    return superadmin_controller.show_dashboard()


@superadmin.route('/manajemen-user')
@login_required
@superadmin_required
def user_management():
    return superadmin_controller.show_user_management()

@superadmin.route('/manajemen-user/add', methods=['POST'])
@login_required
@superadmin_required
def add_user():
    return superadmin_controller.add_user()

@superadmin.route('/manajemen-user/delete/<int:user_id>', methods=['POST'])
@login_required
@superadmin_required
def delete_user(user_id):
    return superadmin_controller.delete_user(user_id)


@superadmin.route('/kategori-pengaduan')
@login_required
@superadmin_required
def category_management():
    return superadmin_controller.show_category_management()

@superadmin.route('/kategori-pengaduan/add', methods=['POST'])
@login_required
@superadmin_required
def add_category():
    return superadmin_controller.add_category()

@superadmin.route('/kategori-pengaduan/delete/<int:category_id>', methods=['POST'])
@login_required
@superadmin_required
def delete_category(category_id):
    return superadmin_controller.delete_category(category_id)

@superadmin.route('/semua-pengaduan')
@login_required
@superadmin_required
def all_complaints():
    return superadmin_controller.show_all_complaints()

@superadmin.route('/pengaduan/<int:complaint_id>')
@login_required
@superadmin_required
def complaint_detail(complaint_id):
    return superadmin_controller.show_complaint_detail(complaint_id)

@superadmin.route('/log-aktivitas')
@login_required
@superadmin_required
def activity_logs():
    return superadmin_controller.show_activity_logs()

@superadmin.route('/panel-ai')
@login_required
@superadmin_required
def ai_panel():
    return superadmin_controller.show_ai_panel()

@superadmin.route('/panel-ai/train', methods=['POST'])
@login_required
@superadmin_required
def train_ai():
    return superadmin_controller.train_ai()

@superadmin.route('/panel-ai/reset', methods=['POST'])
@login_required
@superadmin_required
def reset_ai():
    return superadmin_controller.reset_ai()


@superadmin.route('/panel-ai/test-manual', methods=['POST'])
@login_required
@superadmin_required
def test_ai_manual():
    return superadmin_controller.test_ai_manual()

@superadmin.route('/pengaturan-sistem')
@login_required
@superadmin_required
def system_settings():
    return superadmin_controller.show_system_settings()

@superadmin.route('/pengaturan-sistem/update', methods=['POST'])
@login_required
@superadmin_required
def update_system_settings():
    return superadmin_controller.update_system_settings()
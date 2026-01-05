from app import db

class SystemSetting(db.Model):
    __tablename__ = 'system_settings'
    id = db.Column(db.Integer, primary_key=True)
    site_name = db.Column(db.String(100), default='Sistem Pengaduan Masyarakat')
    institution_name = db.Column(db.String(100), default='Pemerintah Daerah XYZ')
    notification_email = db.Column(db.String(100), default='admin@example.com')
    theme_color = db.Column(db.String(20), default='blue') # blue, green, purple

    def __repr__(self):
        return f'<SystemSetting {self.site_name}>'

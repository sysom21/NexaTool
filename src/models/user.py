from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import uuid

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=True)  # nullable for OAuth users
    name = db.Column(db.String(100), nullable=False)
    
    # OAuth fields
    google_id = db.Column(db.String(100), unique=True, nullable=True)
    apple_id = db.Column(db.String(100), unique=True, nullable=True)
    
    # Subscription fields
    subscription_type = db.Column(db.String(20), default='free')  # free, premium
    subscription_start = db.Column(db.DateTime, nullable=True)
    subscription_end = db.Column(db.DateTime, nullable=True)
    
    # Usage tracking
    daily_tasks_used = db.Column(db.Integer, default=0)
    last_reset_date = db.Column(db.Date, default=datetime.utcnow().date())
    
    # Account info
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)
    
    def is_premium(self):
        if self.subscription_type == 'premium' and self.subscription_end:
            return datetime.utcnow() < self.subscription_end
        return False
    
    def can_use_feature(self):
        # Reset daily counter if new day
        today = datetime.utcnow().date()
        if self.last_reset_date != today:
            self.daily_tasks_used = 0
            self.last_reset_date = today
            db.session.commit()
        
        # Premium users have unlimited usage
        if self.is_premium():
            return True
        
        # Free users limited to 3 tasks per day
        return self.daily_tasks_used < 3
    
    def use_task(self):
        if not self.is_premium():
            self.daily_tasks_used += 1
            db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'subscription_type': self.subscription_type,
            'is_premium': self.is_premium(),
            'daily_tasks_used': self.daily_tasks_used,
            'tasks_remaining': 3 - self.daily_tasks_used if not self.is_premium() else 'unlimited'
        }

class PDFTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    task_type = db.Column(db.String(50), nullable=False)  # merge, split, compress, etc.
    status = db.Column(db.String(20), default='processing')  # processing, completed, failed
    input_files = db.Column(db.Text, nullable=True)  # JSON string of file paths
    output_file = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    
    user = db.relationship('User', backref=db.backref('tasks', lazy=True))
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_type': self.task_type,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error_message': self.error_message
        }

class Session(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, default=lambda: datetime.utcnow() + timedelta(days=30))
    is_active = db.Column(db.Boolean, default=True)
    
    user = db.relationship('User', backref=db.backref('sessions', lazy=True))
    
    def is_valid(self):
        return self.is_active and datetime.utcnow() < self.expires_at

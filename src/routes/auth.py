from flask import Blueprint, request, jsonify, session
from src.models.user import db, User, Session
from datetime import datetime, timedelta
import uuid
import re

auth_bp = Blueprint('auth', __name__)

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password):
    return len(password) >= 6

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'لا توجد بيانات'}), 400
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        name = data.get('name', '').strip()
        
        # Validation
        if not email or not validate_email(email):
            return jsonify({'error': 'البريد الإلكتروني غير صحيح'}), 400
        
        if not password or not validate_password(password):
            return jsonify({'error': 'كلمة المرور يجب أن تكون 6 أحرف على الأقل'}), 400
        
        if not name:
            return jsonify({'error': 'الاسم مطلوب'}), 400
        
        # Check if user exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return jsonify({'error': 'البريد الإلكتروني مستخدم بالفعل'}), 400
        
        # Create new user
        user = User(
            email=email,
            name=name,
            subscription_type='free'
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Create session
        session_token = str(uuid.uuid4())
        user_session = Session(
            id=session_token,
            user_id=user.id
        )
        db.session.add(user_session)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم إنشاء الحساب بنجاح',
            'user': user.to_dict(),
            'session_token': session_token
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'لا توجد بيانات'}), 400
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({'error': 'البريد الإلكتروني وكلمة المرور مطلوبان'}), 400
        
        # Find user
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return jsonify({'error': 'البريد الإلكتروني أو كلمة المرور غير صحيحة'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'الحساب غير مفعل'}), 401
        
        # Create session
        session_token = str(uuid.uuid4())
        user_session = Session(
            id=session_token,
            user_id=user.id
        )
        db.session.add(user_session)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم تسجيل الدخول بنجاح',
            'user': user.to_dict(),
            'session_token': session_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'غير مصرح'}), 401
        
        session_token = auth_header.split(' ')[1]
        user_session = Session.query.filter_by(id=session_token).first()
        
        if user_session:
            user_session.is_active = False
            db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم تسجيل الخروج بنجاح'
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@auth_bp.route('/me', methods=['GET'])
def get_current_user():
    try:
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'غير مصرح'}), 401
        
        session_token = auth_header.split(' ')[1]
        user_session = Session.query.filter_by(id=session_token, is_active=True).first()
        
        if not user_session or not user_session.is_valid():
            return jsonify({'error': 'الجلسة منتهية الصلاحية'}), 401
        
        user = User.query.get(user_session.user_id)
        if not user or not user.is_active:
            return jsonify({'error': 'المستخدم غير موجود'}), 404
        
        return jsonify({
            'success': True,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@auth_bp.route('/google-auth', methods=['POST'])
def google_auth():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'لا توجد بيانات'}), 400
        
        google_id = data.get('google_id')
        email = data.get('email', '').strip().lower()
        name = data.get('name', '').strip()
        
        if not google_id or not email or not name:
            return jsonify({'error': 'بيانات Google غير مكتملة'}), 400
        
        # Check if user exists with Google ID
        user = User.query.filter_by(google_id=google_id).first()
        
        if not user:
            # Check if user exists with email
            user = User.query.filter_by(email=email).first()
            if user:
                # Link Google account to existing user
                user.google_id = google_id
            else:
                # Create new user
                user = User(
                    email=email,
                    name=name,
                    google_id=google_id,
                    subscription_type='free'
                )
                db.session.add(user)
        
        db.session.commit()
        
        # Create session
        session_token = str(uuid.uuid4())
        user_session = Session(
            id=session_token,
            user_id=user.id
        )
        db.session.add(user_session)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم تسجيل الدخول بنجاح',
            'user': user.to_dict(),
            'session_token': session_token
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@auth_bp.route('/apple-auth', methods=['POST'])
def apple_auth():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'لا توجد بيانات'}), 400
        
        apple_id = data.get('apple_id')
        email = data.get('email', '').strip().lower()
        name = data.get('name', '').strip()
        
        if not apple_id:
            return jsonify({'error': 'بيانات Apple غير مكتملة'}), 400
        
        # Check if user exists with Apple ID
        user = User.query.filter_by(apple_id=apple_id).first()
        
        if not user:
            if email:
                # Check if user exists with email
                user = User.query.filter_by(email=email).first()
                if user:
                    # Link Apple account to existing user
                    user.apple_id = apple_id
                else:
                    # Create new user
                    user = User(
                        email=email,
                        name=name or 'مستخدم Apple',
                        apple_id=apple_id,
                        subscription_type='free'
                    )
                    db.session.add(user)
            else:
                # Create user without email (Apple privacy)
                user = User(
                    email=f'apple_{apple_id}@nexatool.com',
                    name=name or 'مستخدم Apple',
                    apple_id=apple_id,
                    subscription_type='free'
                )
                db.session.add(user)
        
        db.session.commit()
        
        # Create session
        session_token = str(uuid.uuid4())
        user_session = Session(
            id=session_token,
            user_id=user.id
        )
        db.session.add(user_session)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم تسجيل الدخول بنجاح',
            'user': user.to_dict(),
            'session_token': session_token
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

def require_auth(f):
    """Decorator to require authentication"""
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'غير مصرح'}), 401
        
        session_token = auth_header.split(' ')[1]
        user_session = Session.query.filter_by(id=session_token, is_active=True).first()
        
        if not user_session or not user_session.is_valid():
            return jsonify({'error': 'الجلسة منتهية الصلاحية'}), 401
        
        user = User.query.get(user_session.user_id)
        if not user or not user.is_active:
            return jsonify({'error': 'المستخدم غير موجود'}), 404
        
        # Add user to request context
        request.current_user = user
        return f(*args, **kwargs)
    
    decorated_function.__name__ = f.__name__
    return decorated_function


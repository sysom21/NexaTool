from flask import Blueprint, request, jsonify
from src.models.user import db, User
from src.routes.auth import require_auth
from datetime import datetime, timedelta
import uuid

subscription_bp = Blueprint('subscription', __name__)

# Subscription plans
PLANS = {
    'free': {
        'name': 'مجاني',
        'price': 0,
        'daily_tasks': 3,
        'max_file_size': 10,  # MB
        'features': [
            'دمج وتقسيم PDF',
            'ضغط أساسي',
            '3 مهام يومياً',
            'حجم ملف حتى 10MB'
        ]
    },
    'premium': {
        'name': 'مدفوع',
        'price': 0.5,  # USD per month
        'daily_tasks': 'unlimited',
        'max_file_size': 200,  # MB
        'features': [
            'جميع أدوات PDF',
            'مهام غير محدودة',
            'حجم ملف حتى 200MB',
            'معالجة دفعية',
            'OCR متعدد اللغات',
            'تنقيح وحماية',
            'API أساسي',
            'بدون علامة مائية',
            'أولوية معالجة',
            'دعم فني'
        ]
    }
}

@subscription_bp.route('/plans', methods=['GET'])
def get_plans():
    """Get available subscription plans"""
    return jsonify({
        'success': True,
        'plans': PLANS
    }), 200

@subscription_bp.route('/current', methods=['GET'])
@require_auth
def get_current_subscription():
    """Get user's current subscription"""
    try:
        user = request.current_user
        
        plan_info = PLANS.get(user.subscription_type, PLANS['free'])
        
        return jsonify({
            'success': True,
            'subscription': {
                'type': user.subscription_type,
                'is_premium': user.is_premium(),
                'start_date': user.subscription_start.isoformat() if user.subscription_start else None,
                'end_date': user.subscription_end.isoformat() if user.subscription_end else None,
                'daily_tasks_used': user.daily_tasks_used,
                'tasks_remaining': 3 - user.daily_tasks_used if not user.is_premium() else 'unlimited',
                'plan_info': plan_info
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@subscription_bp.route('/upgrade', methods=['POST'])
@require_auth
def upgrade_subscription():
    """Upgrade to premium subscription"""
    try:
        user = request.current_user
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'لا توجد بيانات'}), 400
        
        plan = data.get('plan', 'premium')
        payment_method = data.get('payment_method')  # stripe, paypal, apple_pay, google_pay
        payment_token = data.get('payment_token')
        
        if plan not in PLANS:
            return jsonify({'error': 'خطة الاشتراك غير صحيحة'}), 400
        
        if plan == 'free':
            return jsonify({'error': 'لا يمكن الترقية للخطة المجانية'}), 400
        
        # In a real implementation, you would process payment here
        # For demo purposes, we'll simulate successful payment
        
        if not payment_method or not payment_token:
            return jsonify({'error': 'بيانات الدفع مطلوبة'}), 400
        
        # Simulate payment processing
        payment_success = True  # In real app, call payment processor
        
        if not payment_success:
            return jsonify({'error': 'فشل في معالجة الدفع'}), 400
        
        # Update user subscription
        user.subscription_type = plan
        user.subscription_start = datetime.utcnow()
        user.subscription_end = datetime.utcnow() + timedelta(days=30)  # 1 month
        
        # Reset daily tasks counter for immediate access
        user.daily_tasks_used = 0
        user.last_reset_date = datetime.utcnow().date()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم ترقية الاشتراك بنجاح!',
            'subscription': {
                'type': user.subscription_type,
                'is_premium': user.is_premium(),
                'start_date': user.subscription_start.isoformat(),
                'end_date': user.subscription_end.isoformat(),
                'plan_info': PLANS[plan]
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'حدث خطأ أثناء ترقية الاشتراك'}), 500

@subscription_bp.route('/cancel', methods=['POST'])
@require_auth
def cancel_subscription():
    """Cancel premium subscription"""
    try:
        user = request.current_user
        
        if user.subscription_type == 'free':
            return jsonify({'error': 'لا يوجد اشتراك مدفوع لإلغائه'}), 400
        
        # In a real implementation, you would cancel the recurring payment
        
        # Set subscription to expire at the end of current period
        # Don't immediately downgrade, let them use until expiry
        
        return jsonify({
            'success': True,
            'message': 'سيتم إلغاء الاشتراك في نهاية الفترة الحالية',
            'expires_at': user.subscription_end.isoformat() if user.subscription_end else None
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء إلغاء الاشتراك'}), 500

@subscription_bp.route('/payment-methods', methods=['GET'])
def get_payment_methods():
    """Get available payment methods"""
    return jsonify({
        'success': True,
        'payment_methods': [
            {
                'id': 'stripe',
                'name': 'بطاقة ائتمان',
                'description': 'Visa, Mastercard, American Express',
                'icon': 'credit-card',
                'enabled': True
            },
            {
                'id': 'paypal',
                'name': 'PayPal',
                'description': 'دفع آمن عبر PayPal',
                'icon': 'paypal',
                'enabled': True
            },
            {
                'id': 'apple_pay',
                'name': 'Apple Pay',
                'description': 'دفع سريع وآمن',
                'icon': 'apple',
                'enabled': True
            },
            {
                'id': 'google_pay',
                'name': 'Google Pay',
                'description': 'دفع بنقرة واحدة',
                'icon': 'google',
                'enabled': True
            }
        ]
    }), 200

@subscription_bp.route('/usage', methods=['GET'])
@require_auth
def get_usage_stats():
    """Get user's usage statistics"""
    try:
        user = request.current_user
        
        # Get tasks from last 30 days
        from src.models.user import PDFTask
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        recent_tasks = PDFTask.query.filter(
            PDFTask.user_id == user.id,
            PDFTask.created_at >= thirty_days_ago
        ).all()
        
        # Group by task type
        task_stats = {}
        for task in recent_tasks:
            task_type = task.task_type
            if task_type not in task_stats:
                task_stats[task_type] = 0
            task_stats[task_type] += 1
        
        return jsonify({
            'success': True,
            'usage': {
                'daily_tasks_used': user.daily_tasks_used,
                'tasks_remaining': 3 - user.daily_tasks_used if not user.is_premium() else 'unlimited',
                'total_tasks_30_days': len(recent_tasks),
                'task_breakdown': task_stats,
                'subscription_type': user.subscription_type,
                'is_premium': user.is_premium()
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@subscription_bp.route('/create-payment-intent', methods=['POST'])
@require_auth
def create_payment_intent():
    """Create payment intent for Stripe"""
    try:
        user = request.current_user
        data = request.get_json()
        
        plan = data.get('plan', 'premium')
        if plan not in PLANS:
            return jsonify({'error': 'خطة غير صحيحة'}), 400
        
        amount = int(PLANS[plan]['price'] * 100)  # Convert to cents
        
        # In a real implementation, you would create a Stripe PaymentIntent here
        # For demo purposes, we'll return a mock response
        
        return jsonify({
            'success': True,
            'client_secret': f'pi_mock_{uuid.uuid4().hex}',
            'amount': amount,
            'currency': 'usd'
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في إنشاء الدفع'}), 500

@subscription_bp.route('/webhook/stripe', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhooks"""
    try:
        # In a real implementation, you would verify the webhook signature
        # and handle different event types (payment_intent.succeeded, etc.)
        
        payload = request.get_json()
        event_type = payload.get('type')
        
        if event_type == 'payment_intent.succeeded':
            # Handle successful payment
            # Update user subscription in database
            pass
        
        return jsonify({'success': True}), 200
        
    except Exception as e:
        return jsonify({'error': 'Webhook error'}), 400


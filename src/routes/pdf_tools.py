from flask import Blueprint, request, jsonify, send_file
from src.models.user import db, User, PDFTask
from src.routes.auth import require_auth
import os
import uuid
import json
from datetime import datetime
from werkzeug.utils import secure_filename
import PyPDF2
from PIL import Image
import io
import zipfile

pdf_bp = Blueprint('pdf', __name__)

# Configuration
UPLOAD_FOLDER = '/tmp/nexatool_uploads'
OUTPUT_FOLDER = '/tmp/nexatool_outputs'
ALLOWED_EXTENSIONS = {'pdf'}

# Create directories if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_size_mb(file_path):
    return os.path.getsize(file_path) / (1024 * 1024)

@pdf_bp.route('/merge', methods=['POST'])
@require_auth
def merge_pdfs():
    try:
        user = request.current_user
        
        # Check if user can use feature
        if not user.can_use_feature():
            return jsonify({
                'error': 'تم استنفاد الحد اليومي للمستخدمين المجانيين (3 مهام/يوم)',
                'upgrade_required': True
            }), 403
        
        # Check if files are present
        if 'files' not in request.files:
            return jsonify({'error': 'لم يتم رفع أي ملفات'}), 400
        
        files = request.files.getlist('files')
        if len(files) < 2:
            return jsonify({'error': 'يجب رفع ملفين على الأقل للدمج'}), 400
        
        # Validate files
        for file in files:
            if not file or not allowed_file(file.filename):
                return jsonify({'error': 'يجب أن تكون جميع الملفات من نوع PDF'}), 400
        
        # Create task
        task = PDFTask(
            user_id=user.id,
            task_type='merge',
            status='processing'
        )
        db.session.add(task)
        db.session.commit()
        
        try:
            # Save uploaded files
            input_files = []
            for i, file in enumerate(files):
                filename = secure_filename(f"merge_input_{task.id}_{i}.pdf")
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                file.save(file_path)
                
                # Check file size (limit for free users)
                if not user.is_premium() and get_file_size_mb(file_path) > 10:
                    return jsonify({
                        'error': 'حجم الملف يتجاوز 10 ميجابايت للمستخدمين المجانيين',
                        'upgrade_required': True
                    }), 403
                
                input_files.append(file_path)
            
            # Merge PDFs
            merger = PyPDF2.PdfMerger()
            for file_path in input_files:
                merger.append(file_path)
            
            # Save merged file
            output_filename = f"merged_{task.id}.pdf"
            output_path = os.path.join(OUTPUT_FOLDER, output_filename)
            
            with open(output_path, 'wb') as output_file:
                merger.write(output_file)
            merger.close()
            
            # Update task
            task.status = 'completed'
            task.output_file = output_path
            task.completed_at = datetime.utcnow()
            task.input_files = json.dumps(input_files)
            
            # Use task quota
            user.use_task()
            
            db.session.commit()
            
            # Clean up input files
            for file_path in input_files:
                try:
                    os.remove(file_path)
                except:
                    pass
            
            return jsonify({
                'success': True,
                'message': 'تم دمج الملفات بنجاح',
                'task_id': task.id,
                'download_url': f'/api/pdf/download/{task.id}'
            }), 200
            
        except Exception as e:
            task.status = 'failed'
            task.error_message = str(e)
            db.session.commit()
            raise e
            
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء دمج الملفات'}), 500

@pdf_bp.route('/split', methods=['POST'])
@require_auth
def split_pdf():
    try:
        user = request.current_user
        
        # Check if user can use feature
        if not user.can_use_feature():
            return jsonify({
                'error': 'تم استنفاد الحد اليومي للمستخدمين المجانيين (3 مهام/يوم)',
                'upgrade_required': True
            }), 403
        
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'لم يتم رفع أي ملف'}), 400
        
        file = request.files['file']
        if not file or not allowed_file(file.filename):
            return jsonify({'error': 'يجب أن يكون الملف من نوع PDF'}), 400
        
        # Create task
        task = PDFTask(
            user_id=user.id,
            task_type='split',
            status='processing'
        )
        db.session.add(task)
        db.session.commit()
        
        try:
            # Save uploaded file
            filename = secure_filename(f"split_input_{task.id}.pdf")
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)
            
            # Check file size
            if not user.is_premium() and get_file_size_mb(input_path) > 10:
                return jsonify({
                    'error': 'حجم الملف يتجاوز 10 ميجابايت للمستخدمين المجانيين',
                    'upgrade_required': True
                }), 403
            
            # Split PDF
            with open(input_path, 'rb') as input_file:
                reader = PyPDF2.PdfReader(input_file)
                num_pages = len(reader.pages)
                
                # Create output directory for this task
                task_output_dir = os.path.join(OUTPUT_FOLDER, f"split_{task.id}")
                os.makedirs(task_output_dir, exist_ok=True)
                
                # Split each page
                for page_num in range(num_pages):
                    writer = PyPDF2.PdfWriter()
                    writer.add_page(reader.pages[page_num])
                    
                    page_filename = f"page_{page_num + 1}.pdf"
                    page_path = os.path.join(task_output_dir, page_filename)
                    
                    with open(page_path, 'wb') as output_file:
                        writer.write(output_file)
                
                # Create ZIP file
                zip_filename = f"split_{task.id}.zip"
                zip_path = os.path.join(OUTPUT_FOLDER, zip_filename)
                
                with zipfile.ZipFile(zip_path, 'w') as zip_file:
                    for page_num in range(num_pages):
                        page_filename = f"page_{page_num + 1}.pdf"
                        page_path = os.path.join(task_output_dir, page_filename)
                        zip_file.write(page_path, page_filename)
            
            # Update task
            task.status = 'completed'
            task.output_file = zip_path
            task.completed_at = datetime.utcnow()
            task.input_files = json.dumps([input_path])
            
            # Use task quota
            user.use_task()
            
            db.session.commit()
            
            # Clean up
            try:
                os.remove(input_path)
                import shutil
                shutil.rmtree(task_output_dir)
            except:
                pass
            
            return jsonify({
                'success': True,
                'message': f'تم تقسيم الملف إلى {num_pages} صفحة',
                'task_id': task.id,
                'pages_count': num_pages,
                'download_url': f'/api/pdf/download/{task.id}'
            }), 200
            
        except Exception as e:
            task.status = 'failed'
            task.error_message = str(e)
            db.session.commit()
            raise e
            
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء تقسيم الملف'}), 500

@pdf_bp.route('/compress', methods=['POST'])
@require_auth
def compress_pdf():
    try:
        user = request.current_user
        
        # Check if user can use feature
        if not user.can_use_feature():
            return jsonify({
                'error': 'تم استنفاد الحد اليومي للمستخدمين المجانيين (3 مهام/يوم)',
                'upgrade_required': True
            }), 403
        
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'لم يتم رفع أي ملف'}), 400
        
        file = request.files['file']
        if not file or not allowed_file(file.filename):
            return jsonify({'error': 'يجب أن يكون الملف من نوع PDF'}), 400
        
        compression_level = request.form.get('level', 'medium')  # low, medium, high
        
        # Create task
        task = PDFTask(
            user_id=user.id,
            task_type='compress',
            status='processing'
        )
        db.session.add(task)
        db.session.commit()
        
        try:
            # Save uploaded file
            filename = secure_filename(f"compress_input_{task.id}.pdf")
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)
            
            # Check file size
            if not user.is_premium() and get_file_size_mb(input_path) > 10:
                return jsonify({
                    'error': 'حجم الملف يتجاوز 10 ميجابايت للمستخدمين المجانيين',
                    'upgrade_required': True
                }), 403
            
            original_size = get_file_size_mb(input_path)
            
            # Compress PDF (basic compression)
            with open(input_path, 'rb') as input_file:
                reader = PyPDF2.PdfReader(input_file)
                writer = PyPDF2.PdfWriter()
                
                for page in reader.pages:
                    writer.add_page(page)
                
                # Apply compression
                writer.compress_identical_objects()
                
                # Save compressed file
                output_filename = f"compressed_{task.id}.pdf"
                output_path = os.path.join(OUTPUT_FOLDER, output_filename)
                
                with open(output_path, 'wb') as output_file:
                    writer.write(output_file)
            
            compressed_size = get_file_size_mb(output_path)
            compression_ratio = ((original_size - compressed_size) / original_size) * 100
            
            # Update task
            task.status = 'completed'
            task.output_file = output_path
            task.completed_at = datetime.utcnow()
            task.input_files = json.dumps([input_path])
            
            # Use task quota
            user.use_task()
            
            db.session.commit()
            
            # Clean up
            try:
                os.remove(input_path)
            except:
                pass
            
            return jsonify({
                'success': True,
                'message': 'تم ضغط الملف بنجاح',
                'task_id': task.id,
                'original_size': f'{original_size:.2f} MB',
                'compressed_size': f'{compressed_size:.2f} MB',
                'compression_ratio': f'{compression_ratio:.1f}%',
                'download_url': f'/api/pdf/download/{task.id}'
            }), 200
            
        except Exception as e:
            task.status = 'failed'
            task.error_message = str(e)
            db.session.commit()
            raise e
            
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء ضغط الملف'}), 500

@pdf_bp.route('/download/<int:task_id>', methods=['GET'])
@require_auth
def download_file(task_id):
    try:
        user = request.current_user
        
        # Get task
        task = PDFTask.query.filter_by(id=task_id, user_id=user.id).first()
        if not task:
            return jsonify({'error': 'المهمة غير موجودة'}), 404
        
        if task.status != 'completed' or not task.output_file:
            return jsonify({'error': 'الملف غير جاهز للتحميل'}), 400
        
        if not os.path.exists(task.output_file):
            return jsonify({'error': 'الملف غير موجود'}), 404
        
        # Determine filename and mimetype
        if task.task_type == 'split':
            filename = f'split_pages_{task_id}.zip'
            mimetype = 'application/zip'
        else:
            filename = f'{task.task_type}_{task_id}.pdf'
            mimetype = 'application/pdf'
        
        return send_file(
            task.output_file,
            as_attachment=True,
            download_name=filename,
            mimetype=mimetype
        )
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء تحميل الملف'}), 500

@pdf_bp.route('/tasks', methods=['GET'])
@require_auth
def get_user_tasks():
    try:
        user = request.current_user
        
        tasks = PDFTask.query.filter_by(user_id=user.id).order_by(PDFTask.created_at.desc()).limit(20).all()
        
        return jsonify({
            'success': True,
            'tasks': [task.to_dict() for task in tasks]
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'حدث خطأ في الخادم'}), 500

@pdf_bp.route('/rotate', methods=['POST'])
@require_auth
def rotate_pdf():
    try:
        user = request.current_user
        
        if not user.can_use_feature():
            return jsonify({
                'error': 'تم استنفاد الحد اليومي للمستخدمين المجانيين (3 مهام/يوم)',
                'upgrade_required': True
            }), 403
        
        if 'file' not in request.files:
            return jsonify({'error': 'لم يتم رفع أي ملف'}), 400
        
        file = request.files['file']
        if not file or not allowed_file(file.filename):
            return jsonify({'error': 'يجب أن يكون الملف من نوع PDF'}), 400
        
        rotation = int(request.form.get('rotation', 90))  # 90, 180, 270
        if rotation not in [90, 180, 270]:
            return jsonify({'error': 'زاوية الدوران يجب أن تكون 90 أو 180 أو 270'}), 400
        
        # Create task
        task = PDFTask(
            user_id=user.id,
            task_type='rotate',
            status='processing'
        )
        db.session.add(task)
        db.session.commit()
        
        try:
            # Save uploaded file
            filename = secure_filename(f"rotate_input_{task.id}.pdf")
            input_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(input_path)
            
            # Check file size
            if not user.is_premium() and get_file_size_mb(input_path) > 10:
                return jsonify({
                    'error': 'حجم الملف يتجاوز 10 ميجابايت للمستخدمين المجانيين',
                    'upgrade_required': True
                }), 403
            
            # Rotate PDF
            with open(input_path, 'rb') as input_file:
                reader = PyPDF2.PdfReader(input_file)
                writer = PyPDF2.PdfWriter()
                
                for page in reader.pages:
                    page.rotate(rotation)
                    writer.add_page(page)
                
                # Save rotated file
                output_filename = f"rotated_{task.id}.pdf"
                output_path = os.path.join(OUTPUT_FOLDER, output_filename)
                
                with open(output_path, 'wb') as output_file:
                    writer.write(output_file)
            
            # Update task
            task.status = 'completed'
            task.output_file = output_path
            task.completed_at = datetime.utcnow()
            task.input_files = json.dumps([input_path])
            
            # Use task quota
            user.use_task()
            
            db.session.commit()
            
            # Clean up
            try:
                os.remove(input_path)
            except:
                pass
            
            return jsonify({
                'success': True,
                'message': f'تم تدوير الملف {rotation} درجة',
                'task_id': task.id,
                'download_url': f'/api/pdf/download/{task.id}'
            }), 200
            
        except Exception as e:
            task.status = 'failed'
            task.error_message = str(e)
            db.session.commit()
            raise e
            
    except Exception as e:
        return jsonify({'error': 'حدث خطأ أثناء تدوير الملف'}), 500


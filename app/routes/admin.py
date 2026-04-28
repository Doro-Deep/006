from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import User, Exam, ExamQuestion, Question, Result, Answer
from datetime import datetime
from app.routes.auth import admin_required
import json
import secrets
import string

admin = Blueprint('admin', __name__)

@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    stats = {
        'users_count': User.query.count(),
        'students_count': User.query.filter_by(role='student').count(),
        'exams_count': Exam.query.count(),
        'active_exams_count': Exam.query.filter_by(is_active=True).count(),
        'questions_count': Question.query.count(),
        'results_count': Result.query.filter_by(is_submitted=True).count()
    }
    
    recent_results = Result.query.filter_by(
        is_submitted=True
    ).order_by(Result.submit_time.desc()).limit(10).all()
    
    upcoming_exams = Exam.query.filter(
        Exam.is_active == True,
        Exam.start_time > datetime.utcnow()
    ).order_by(Exam.start_time).limit(5).all()
    
    return render_template(
        'admin/dashboard.html',
        stats=stats,
        recent_results=recent_results,
        upcoming_exams=upcoming_exams
    )

@admin.route('/questions')
@login_required
@admin_required
def questions():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    question_type = request.args.get('type', '')
    
    query = Question.query
    if question_type:
        query = query.filter_by(question_type=question_type)
    
    pagination = query.order_by(Question.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template(
        'admin/questions.html',
        pagination=pagination,
        question_type=question_type
    )

@admin.route('/question/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_question():
    if request.method == 'POST':
        content = request.form.get('content')
        question_type = request.form.get('question_type')
        score = request.form.get('score', 10, type=int)
        
        if not content or not question_type:
            flash('请填写题目内容和类型。', 'danger')
            return redirect(url_for('admin.add_question'))
        
        options = []
        correct_answer = ''
        
        if question_type == 'single':
            options = [
                request.form.get('option_a', ''),
                request.form.get('option_b', ''),
                request.form.get('option_c', ''),
                request.form.get('option_d', '')
            ]
            correct_answer = request.form.get('correct_answer', '')
        
        elif question_type == 'multiple':
            options = [
                request.form.get('option_a', ''),
                request.form.get('option_b', ''),
                request.form.get('option_c', ''),
                request.form.get('option_d', '')
            ]
            correct_answers = request.form.getlist('correct_answer')
            correct_answer = ','.join(sorted(correct_answers))
        
        elif question_type == 'judge':
            correct_answer = request.form.get('correct_answer', '')
        
        question = Question(
            content=content,
            question_type=question_type,
            options=json.dumps(options) if options else None,
            correct_answer=correct_answer,
            score=score
        )
        
        db.session.add(question)
        db.session.commit()
        
        flash('题目添加成功！', 'success')
        return redirect(url_for('admin.questions'))
    
    return render_template('admin/add_question.html')

@admin.route('/question/<int:question_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_question(question_id):
    question = Question.query.get_or_404(question_id)
    
    if request.method == 'POST':
        content = request.form.get('content')
        question_type = request.form.get('question_type')
        score = request.form.get('score', 10, type=int)
        
        if not content or not question_type:
            flash('请填写题目内容和类型。', 'danger')
            return redirect(url_for('admin.edit_question', question_id=question_id))
        
        options = []
        correct_answer = ''
        
        if question_type == 'single':
            options = [
                request.form.get('option_a', ''),
                request.form.get('option_b', ''),
                request.form.get('option_c', ''),
                request.form.get('option_d', '')
            ]
            correct_answer = request.form.get('correct_answer', '')
        
        elif question_type == 'multiple':
            options = [
                request.form.get('option_a', ''),
                request.form.get('option_b', ''),
                request.form.get('option_c', ''),
                request.form.get('option_d', '')
            ]
            correct_answers = request.form.getlist('correct_answer')
            correct_answer = ','.join(sorted(correct_answers))
        
        elif question_type == 'judge':
            correct_answer = request.form.get('correct_answer', '')
        
        question.content = content
        question.question_type = question_type
        question.options = json.dumps(options) if options else None
        question.correct_answer = correct_answer
        question.score = score
        
        db.session.commit()
        
        flash('题目更新成功！', 'success')
        return redirect(url_for('admin.questions'))
    
    options = json.loads(question.options) if question.options else []
    
    return render_template(
        'admin/edit_question.html',
        question=question,
        options=options
    )

@admin.route('/question/<int:question_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_question(question_id):
    question = Question.query.get_or_404(question_id)
    
    if question.exam_questions.count() > 0:
        flash('该题目已被试卷使用，无法删除。', 'danger')
        return redirect(url_for('admin.questions'))
    
    db.session.delete(question)
    db.session.commit()
    
    flash('题目删除成功！', 'success')
    return redirect(url_for('admin.questions'))

@admin.route('/exams')
@login_required
@admin_required
def exams():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    pagination = Exam.query.order_by(Exam.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/exams.html', pagination=pagination)

@admin.route('/exam/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_exam():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        duration = request.form.get('duration', type=int)
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        is_active = request.form.get('is_active') == 'on'
        selected_questions = request.form.getlist('selected_questions')
        
        if not title or not duration or not start_time_str or not end_time_str:
            flash('请填写所有必填项。', 'danger')
            return redirect(url_for('admin.add_exam'))
        
        if not selected_questions or len(selected_questions) == 0:
            flash('请至少选择一道题目。', 'danger')
            return redirect(url_for('admin.add_exam'))
        
        try:
            start_time = datetime.strptime(start_time_str, '%Y-%m-%dT%H:%M')
            end_time = datetime.strptime(end_time_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('时间格式无效。', 'danger')
            return redirect(url_for('admin.add_exam'))
        
        if end_time <= start_time:
            flash('结束时间必须晚于开始时间。', 'danger')
            return redirect(url_for('admin.add_exam'))
        
        exam = Exam(
            title=title,
            description=description,
            duration=duration,
            start_time=start_time,
            end_time=end_time,
            is_active=is_active
        )
        
        db.session.add(exam)
        db.session.commit()
        
        for idx, question_id in enumerate(selected_questions):
            exam_question = ExamQuestion(
                exam_id=exam.id,
                question_id=int(question_id),
                order=idx
            )
            db.session.add(exam_question)
        
        db.session.commit()
        
        flash('试卷创建成功！', 'success')
        return redirect(url_for('admin.exams'))
    
    questions = Question.query.order_by(Question.created_at.desc()).all()
    
    return render_template('admin/add_exam.html', questions=questions)

@admin.route('/exam/<int:exam_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_exam(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        duration = request.form.get('duration', type=int)
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        is_active = request.form.get('is_active') == 'on'
        selected_questions = request.form.getlist('selected_questions')
        
        if not title or not duration or not start_time_str or not end_time_str:
            flash('请填写所有必填项。', 'danger')
            return redirect(url_for('admin.edit_exam', exam_id=exam_id))
        
        if not selected_questions or len(selected_questions) == 0:
            flash('请至少选择一道题目。', 'danger')
            return redirect(url_for('admin.edit_exam', exam_id=exam_id))
        
        try:
            start_time = datetime.strptime(start_time_str, '%Y-%m-%dT%H:%M')
            end_time = datetime.strptime(end_time_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            flash('时间格式无效。', 'danger')
            return redirect(url_for('admin.edit_exam', exam_id=exam_id))
        
        if end_time <= start_time:
            flash('结束时间必须晚于开始时间。', 'danger')
            return redirect(url_for('admin.edit_exam', exam_id=exam_id))
        
        exam.title = title
        exam.description = description
        exam.duration = duration
        exam.start_time = start_time
        exam.end_time = end_time
        exam.is_active = is_active
        
        ExamQuestion.query.filter_by(exam_id=exam.id).delete()
        
        for idx, question_id in enumerate(selected_questions):
            exam_question = ExamQuestion(
                exam_id=exam.id,
                question_id=int(question_id),
                order=idx
            )
            db.session.add(exam_question)
        
        db.session.commit()
        
        flash('试卷更新成功！', 'success')
        return redirect(url_for('admin.exams'))
    
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam.id).all()
    selected_question_ids = [eq.question_id for eq in exam_questions]
    
    questions = Question.query.order_by(Question.created_at.desc()).all()
    
    return render_template(
        'admin/edit_exam.html',
        exam=exam,
        questions=questions,
        selected_question_ids=selected_question_ids
    )

@admin.route('/exam/<int:exam_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_exam(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    
    if exam.results.count() > 0:
        flash('该试卷已有学生参加考试，无法删除。', 'danger')
        return redirect(url_for('admin.exams'))
    
    db.session.delete(exam)
    db.session.commit()
    
    flash('试卷删除成功！', 'success')
    return redirect(url_for('admin.exams'))

@admin.route('/results')
@login_required
@admin_required
def results():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    exam_id = request.args.get('exam_id', type=int)
    
    query = Result.query.filter_by(is_submitted=True)
    
    if exam_id:
        query = query.filter_by(exam_id=exam_id)
    
    pagination = query.order_by(Result.submit_time.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    exams = Exam.query.all()
    
    return render_template(
        'admin/results.html',
        pagination=pagination,
        exams=exams,
        selected_exam_id=exam_id
    )

@admin.route('/result/<int:result_id>/detail')
@login_required
@admin_required
def result_detail(result_id):
    result = Result.query.get_or_404(result_id)
    
    answers = Answer.query.filter_by(result_id=result.id).all()
    answer_dict = {a.question_id: a for a in answers}
    
    exam_questions = ExamQuestion.query.filter_by(
        exam_id=result.exam_id
    ).order_by(ExamQuestion.order).all()
    
    questions = []
    for eq in exam_questions:
        question = eq.question
        answer = answer_dict.get(question.id)
        questions.append({
            'question': question,
            'options': json.loads(question.options) if question.options else [],
            'student_answer': answer.student_answer if answer else '',
            'is_correct': answer.is_correct if answer else False
        })
    
    return render_template(
        'admin/result_detail.html',
        result=result,
        questions=questions,
        exam=result.exam,
        student=result.student
    )

@admin.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    role = request.args.get('role', '')
    
    query = User.query
    if role:
        query = query.filter_by(role=role)
    
    pagination = query.order_by(User.id).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template(
        'admin/users.html',
        pagination=pagination,
        role=role
    )

def generate_secure_password(length=12):
    alphabet = string.ascii_letters + string.digits + '!@#$%^&*'
    password = []
    password.append(secrets.choice(string.ascii_uppercase))
    password.append(secrets.choice(string.ascii_lowercase))
    password.append(secrets.choice(string.digits))
    password.append(secrets.choice('!@#$%^&*'))
    for _ in range(length - 4):
        password.append(secrets.choice(alphabet))
    secrets.SystemRandom().shuffle(password)
    return ''.join(password)

@admin.route('/user/<int:user_id>/reset-password', methods=['POST'])
@login_required
@admin_required
def reset_password(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.is_admin() and not current_user.id == user.id:
        flash('您没有权限重置其他管理员的密码。', 'danger')
        return redirect(url_for('admin.users'))
    
    temporary_password = generate_secure_password()
    user.set_password(temporary_password)
    user.must_change_password = True
    db.session.commit()
    
    flash(f'密码已重置为：{temporary_password}（用户下次登录时需修改密码）', 'warning')
    return redirect(url_for('admin.users'))

@admin.route('/user/<int:user_id>/toggle-role', methods=['POST'])
@login_required
@admin_required
def toggle_role(user_id):
    user = User.query.get_or_404(user_id)
    
    if current_user.id == user.id:
        flash('您不能修改自己的角色。', 'danger')
        return redirect(url_for('admin.users'))
    
    user.role = 'admin' if user.role == 'student' else 'student'
    db.session.commit()
    
    flash('角色已更新。', 'success')
    return redirect(url_for('admin.users'))

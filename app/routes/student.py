from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, session
from flask_login import login_required, current_user
from app import db
from app.models import User, Exam, ExamQuestion, Question, Result, Answer
from datetime import datetime, timedelta
from app.routes.auth import student_required
import json

student = Blueprint('student', __name__)

@student.route('/dashboard')
@login_required
@student_required
def dashboard():
    now = datetime.utcnow()
    upcoming_exams = Exam.query.filter(
        Exam.is_active == True,
        Exam.start_time > now
    ).order_by(Exam.start_time).all()
    
    ongoing_exams = Exam.query.filter(
        Exam.is_active == True,
        Exam.start_time <= now,
        Exam.end_time >= now
    ).order_by(Exam.start_time).all()
    
    for exam in ongoing_exams:
        result = Result.query.filter_by(
            student_id=current_user.id,
            exam_id=exam.id
        ).first()
        exam.can_take = not (result and result.is_submitted)
    
    past_exams = Exam.query.filter(
        Exam.is_active == True,
        Exam.end_time < now
    ).order_by(Exam.end_time.desc()).all()
    
    results = Result.query.filter_by(
        student_id=current_user.id,
        is_submitted=True
    ).all()
    
    results_dict = {r.exam_id: r for r in results}
    
    return render_template(
        'student/dashboard.html',
        upcoming_exams=upcoming_exams,
        ongoing_exams=ongoing_exams,
        past_exams=past_exams,
        results_dict=results_dict,
        now=now
    )

@student.route('/exam/<int:exam_id>/start', methods=['GET', 'POST'])
@login_required
@student_required
def start_exam(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    now = datetime.utcnow()
    
    if not exam.is_active:
        flash('此考试已关闭。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    if now < exam.start_time:
        flash('考试还未开始。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    if now > exam.end_time:
        flash('考试已结束。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    result = Result.query.filter_by(
        student_id=current_user.id,
        exam_id=exam_id
    ).first()
    
    if result and result.is_submitted:
        flash('您已提交过此考试。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    if not result:
        result = Result(
            student_id=current_user.id,
            exam_id=exam_id,
            start_time=now
        )
        db.session.add(result)
        db.session.commit()
    
    exam_questions = ExamQuestion.query.filter_by(
        exam_id=exam_id
    ).order_by(ExamQuestion.order).all()
    
    if not exam_questions:
        flash('此考试暂无题目。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    questions = []
    for eq in exam_questions:
        question = eq.question
        question_data = {
            'id': question.id,
            'content': question.content,
            'question_type': question.question_type,
            'options': json.loads(question.options) if question.options else [],
            'score': question.score
        }
        questions.append(question_data)
    
    end_time = result.start_time + timedelta(minutes=exam.duration)
    if end_time > exam.end_time:
        end_time = exam.end_time
    
    remaining_seconds = int((end_time - now).total_seconds())
    if remaining_seconds < 0:
        remaining_seconds = 0
    
    return render_template(
        'student/exam.html',
        exam=exam,
        questions=questions,
        result_id=result.id,
        remaining_seconds=remaining_seconds
    )

@student.route('/exam/<int:result_id>/submit', methods=['POST'])
@login_required
@student_required
def submit_exam(result_id):
    result = Result.query.get_or_404(result_id)
    
    if result.student_id != current_user.id:
        flash('您没有权限提交此考试。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    if result.is_submitted:
        flash('您已提交过此考试。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    exam = result.exam
    now = datetime.utcnow()
    
    total_score = 0
    obtained_score = 0
    
    exam_questions = ExamQuestion.query.filter_by(exam_id=exam.id).all()
    question_ids = [eq.question_id for eq in exam_questions]
    
    for question_id in question_ids:
        question = Question.query.get(question_id)
        total_score += question.score
        
        if question.question_type == 'multiple':
            answers = request.form.getlist(f'answer_{question_id}')
            student_answer = ','.join(sorted(answers))
        else:
            student_answer = request.form.get(f'answer_{question_id}', '')
        
        is_correct = student_answer == question.correct_answer
        
        answer = Answer(
            result_id=result.id,
            question_id=question.id,
            student_answer=student_answer,
            is_correct=is_correct
        )
        db.session.add(answer)
        
        if is_correct:
            obtained_score += question.score
    
    result.score = obtained_score
    result.total_score = total_score
    result.submit_time = now
    result.is_submitted = True
    
    db.session.commit()
    
    flash(f'考试提交成功！您的得分：{obtained_score}/{total_score}', 'success')
    return redirect(url_for('student.view_result', result_id=result.id))

@student.route('/exam/<int:result_id>/auto-submit', methods=['POST'])
@login_required
@student_required
def auto_submit_exam(result_id):
    return submit_exam(result_id)

@student.route('/result/<int:result_id>')
@login_required
@student_required
def view_result(result_id):
    result = Result.query.get_or_404(result_id)
    
    if result.student_id != current_user.id:
        flash('您没有权限查看此成绩。', 'danger')
        return redirect(url_for('student.dashboard'))
    
    if not result.is_submitted:
        flash('此考试尚未提交。', 'danger')
        return redirect(url_for('student.dashboard'))
    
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
        'student/result.html',
        result=result,
        questions=questions,
        exam=result.exam
    )

@student.route('/results')
@login_required
@student_required
def my_results():
    results = Result.query.filter_by(
        student_id=current_user.id,
        is_submitted=True
    ).order_by(Result.submit_time.desc()).all()
    
    return render_template(
        'student/results.html',
        results=results
    )

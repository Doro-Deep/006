from app import create_app, db
from app.models import User, Question, Exam, ExamQuestion
from datetime import datetime, timedelta

def init_db():
    app = create_app()
    
    with app.app_context():
        db.create_all()
        
        if User.query.filter_by(username='admin').first():
            print('数据库已初始化，跳过...')
            return
        
        admin = User(
            username='admin',
            name='系统管理员',
            role='admin'
        )
        admin.set_password('123456')
        db.session.add(admin)
        
        student = User(
            username='student',
            name='测试学生',
            role='student'
        )
        student.set_password('123456')
        db.session.add(student)
        
        questions_data = [
            {
                'content': 'Python中，以下哪个是正确的变量命名规则？',
                'question_type': 'single',
                'options': ['变量名可以以数字开头', '变量名可以包含下划线', '变量名可以使用关键字', '变量名区分大小写'],
                'correct_answer': 'B',
                'score': 10
            },
            {
                'content': '以下哪些是Python的内置数据类型？',
                'question_type': 'multiple',
                'options': ['list', 'tuple', 'dictionary', 'array'],
                'correct_answer': 'A,B,C',
                'score': 15
            },
            {
                'content': 'Python中，列表是不可变的数据类型。',
                'question_type': 'judge',
                'options': None,
                'correct_answer': 'F',
                'score': 5
            },
            {
                'content': 'Python中，以下哪个函数可以获取列表的长度？',
                'question_type': 'single',
                'options': ['count()', 'len()', 'size()', 'length()'],
                'correct_answer': 'B',
                'score': 10
            },
            {
                'content': '以下哪些方法可以用于字典操作？',
                'question_type': 'multiple',
                'options': ['keys()', 'values()', 'items()', 'append()'],
                'correct_answer': 'A,B,C',
                'score': 15
            },
            {
                'content': 'Python中，True和False是关键字。',
                'question_type': 'judge',
                'options': None,
                'correct_answer': 'T',
                'score': 5
            },
            {
                'content': 'Python中，以下哪个是错误的注释方式？',
                'question_type': 'single',
                'options': ['# 这是注释', '// 这是注释', '\'\'\'多行注释\'\'\'', '\"\"\"多行注释\"\"\"'],
                'correct_answer': 'B',
                'score': 10
            },
            {
                'content': '以下哪些是Python中的循环语句？',
                'question_type': 'multiple',
                'options': ['for', 'while', 'foreach', 'loop'],
                'correct_answer': 'A,B',
                'score': 15
            },
            {
                'content': 'Python中，函数定义使用def关键字。',
                'question_type': 'judge',
                'options': None,
                'correct_answer': 'T',
                'score': 5
            },
            {
                'content': 'Python中，以下哪个运算符用于判断两个对象是否相等？',
                'question_type': 'single',
                'options': ['=', '==', '===', 'is'],
                'correct_answer': 'B',
                'score': 10
            }
        ]
        
        questions = []
        for q_data in questions_data:
            import json
            question = Question(
                content=q_data['content'],
                question_type=q_data['question_type'],
                options=json.dumps(q_data['options']) if q_data['options'] else None,
                correct_answer=q_data['correct_answer'],
                score=q_data['score']
            )
            db.session.add(question)
            questions.append(question)
        
        db.session.commit()
        
        now = datetime.utcnow()
        exam = Exam(
            title='Python基础测试',
            description='这是一份Python基础知识测试试卷，包含单选、多选和判断题。',
            duration=60,
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(days=7),
            is_active=True
        )
        db.session.add(exam)
        db.session.commit()
        
        for idx, question in enumerate(questions):
            exam_question = ExamQuestion(
                exam_id=exam.id,
                question_id=question.id,
                order=idx
            )
            db.session.add(exam_question)
        
        db.session.commit()
        
        print('=' * 50)
        print('数据库初始化完成！')
        print('=' * 50)
        print('')
        print('测试账号：')
        print('  管理员：admin / 123456')
        print('  学生：  student / 123456')
        print('')
        print('已创建：')
        print('  - 2个测试用户')
        print('  - 10道测试题目')
        print('  - 1份测试试卷')
        print('')
        print('=' * 50)

if __name__ == '__main__':
    init_db()

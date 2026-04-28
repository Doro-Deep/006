from app import create_app, db
from app.models import User, Question, Exam, ExamQuestion, Result, Answer

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Question': Question,
        'Exam': Exam,
        'ExamQuestion': ExamQuestion,
        'Result': Result,
        'Answer': Answer
    }

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)

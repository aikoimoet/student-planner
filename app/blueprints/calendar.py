import json
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Task, Grade, StudySession

bp = Blueprint('calendar', __name__, url_prefix='/calendar')


@bp.route('/')
@login_required
def calendar():
    tasks = Task.query.filter_by(user_id=current_user.id).filter(
        Task.due_date != None
    ).all()

    grades = Grade.query.filter_by(user_id=current_user.id).all()
    sessions = StudySession.query.filter_by(user_id=current_user.id).all()

    task_list = [{
        'id': t.id,
        'title': t.title,
        'subject': t.subject,
        'due_date': t.due_date.strftime('%Y-%m-%d'),
        'priority': t.priority,
        'status': t.status
    } for t in tasks]

    grade_list = [{
        'id': g.id,
        'title': g.title,
        'subject': g.subject,
        'date': g.date.strftime('%Y-%m-%d'),
        'percentage': g.percentage,
        'grade_type': g.grade_type
    } for g in grades]

    session_list = [{
        'id': s.id,
        'subject': s.subject,
        'date': s.date.strftime('%Y-%m-%d'),
        'duration': s.duration
    } for s in sessions]

    return render_template('calendar.html',
                         tasks_json=json.dumps(task_list),
                         grades_json=json.dumps(grade_list),
                         sessions_json=json.dumps(session_list))


@bp.route('/add-task', methods=['POST'])
@login_required
def add_task_from_calendar():
    title = request.form.get('title')
    subject = request.form.get('subject')
    due_date_str = request.form.get('due_date')
    priority = request.form.get('priority', 'medium')

    due_date = datetime.strptime(due_date_str, '%Y-%m-%d') if due_date_str else None

    task = Task(
        title=title,
        subject=subject,
        due_date=due_date,
        priority=priority,
        user_id=current_user.id
    )
    db.session.add(task)
    db.session.commit()
    flash('Task added from calendar!', 'success')
    return redirect(url_for('calendar.calendar'))


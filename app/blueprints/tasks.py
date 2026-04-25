from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Task

bp = Blueprint('tasks', __name__, url_prefix='/tasks')


@bp.route('/')
@login_required
def tasks():
    all_tasks = Task.query.filter_by(user_id=current_user.id).order_by(
        Task.due_date.asc()
    ).all()
    return render_template('tasks.html', tasks=all_tasks)


@bp.route('/add', methods=['POST'])
@login_required
def add_task():
    title = request.form.get('title')
    description = request.form.get('description')
    subject = request.form.get('subject')
    due_date_str = request.form.get('due_date')
    priority = request.form.get('priority', 'medium')

    due_date = None
    if due_date_str:
        due_date = datetime.strptime(due_date_str, '%Y-%m-%d')

    task = Task(
        title=title,
        description=description,
        subject=subject,
        due_date=due_date,
        priority=priority,
        user_id=current_user.id
    )
    db.session.add(task)
    db.session.commit()
    flash('Task added successfully!', 'success')
    return redirect(url_for('tasks.tasks'))


@bp.route('/<int:task_id>/update', methods=['POST'])
@login_required
def update_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id != current_user.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('tasks.tasks'))

    task.status = request.form.get('status', task.status)
    db.session.commit()
    flash('Task updated!', 'success')
    return redirect(url_for('tasks.tasks'))


@bp.route('/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id != current_user.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('tasks.tasks'))

    db.session.delete(task)
    db.session.commit()
    flash('Task deleted!', 'info')
    return redirect(url_for('tasks.tasks'))


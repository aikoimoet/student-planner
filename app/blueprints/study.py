from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import StudySession

bp = Blueprint('study', __name__, url_prefix='/study-log')


@bp.route('/')
@login_required
def study_log():
    sessions = StudySession.query.filter_by(user_id=current_user.id).order_by(
        StudySession.date.desc()
    ).all()
    return render_template('study_log.html', sessions=sessions)


@bp.route('/add', methods=['POST'])
@login_required
def add_study_session():
    subject = request.form.get('subject')
    duration = request.form.get('duration', 0)
    notes = request.form.get('notes')

    session = StudySession(
        subject=subject,
        duration=int(duration),
        notes=notes,
        user_id=current_user.id
    )
    db.session.add(session)
    db.session.commit()
    flash('Study session logged!', 'success')
    return redirect(url_for('study.study_log'))


import json
from datetime import date, datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
import plotly.graph_objs as go
from plotly.utils import PlotlyJSONEncoder
from werkzeug.security import generate_password_hash
from app.extensions import db
from app.models import User, Task, StudySession, Grade, Achievement, UserAchievement, Friendship
from app.utils.helpers import get_user_stats, check_and_award_achievements

bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required():
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('main.dashboard'))


@bp.route('/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password) and user.is_admin:
            from flask_login import login_user
            login_user(user)
            flash('Admin login successful!', 'success')
            return redirect(url_for('admin.admin_dashboard'))
        flash('Invalid admin credentials', 'danger')
    return render_template('adminloginpage.html')


@bp.route('/dashboard')
@login_required
def admin_dashboard():
    result = admin_required()
    if result:
        return result

    total_users = User.query.count()
    total_tasks = Task.query.count()
    total_study_minutes = db.session.query(func.sum(StudySession.duration)).scalar() or 0
    total_study_hours = round(total_study_minutes / 60, 1)
    total_grades = Grade.query.count()

    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()

    users = User.query.order_by(User.created_at.desc()).all()
    users_data = []
    for u in users:
        stats = get_user_stats(u.id)
        users_data.append({'user': u, 'stats': stats})

    task_status_counts = db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
    task_status_labels = [s[0] for s in task_status_counts]
    task_status_values = [s[1] for s in task_status_counts]

    pie_chart = go.Figure(data=[go.Pie(labels=task_status_labels, values=task_status_values, hole=0.3)])
    pie_chart.update_layout(
        title_text='All Tasks by Status',
        showlegend=True,
        autosize=True,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    pie_chart_json = json.dumps(pie_chart, cls=PlotlyJSONEncoder)

    today = date.today()
    reg_dates = []
    reg_counts = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        day_start = datetime.combine(d, datetime.min.time())
        day_end = day_start + timedelta(days=1)
        count = User.query.filter(
            User.created_at >= day_start,
            User.created_at < day_end
        ).count()
        reg_dates.append(d.strftime('%b %d'))
        reg_counts.append(count)

    line_chart = go.Figure(data=[go.Scatter(
        x=reg_dates,
        y=reg_counts,
        mode='lines+markers',
        fill='tozeroy',
        line=dict(color='#4e73df', width=2)
    )])
    line_chart.update_layout(
        title_text='User Registrations (Last 14 Days)',
        xaxis_title='Date',
        yaxis_title='New Users',
        autosize=True,
        margin=dict(l=40, r=20, t=50, b=60),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    line_chart_json = json.dumps(line_chart, cls=PlotlyJSONEncoder)

    return render_template('admindashboard.html',
                         total_users=total_users,
                         total_tasks=total_tasks,
                         total_study_hours=total_study_hours,
                         total_grades=total_grades,
                         recent_users=recent_users,
                         users_data=users_data,
                         pie_chart_json=pie_chart_json,
                         line_chart_json=line_chart_json)


@bp.route('/user/<int:user_id>/update', methods=['POST'])
@login_required
def admin_update_user(user_id):
    result = admin_required()
    if result:
        return result

    user = User.query.get_or_404(user_id)
    username = request.form.get('username')
    email = request.form.get('email')

    if username and username != user.username:
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'warning')
            return redirect(url_for('admin.admin_dashboard'))
        user.username = username

    if email and email != user.email:
        if User.query.filter_by(email=email).first():
            flash('Email already exists.', 'warning')
            return redirect(url_for('admin.admin_dashboard'))
        user.email = email

    db.session.commit()
    flash('User updated successfully.', 'success')
    return redirect(url_for('admin.admin_dashboard'))


@bp.route('/user/<int:user_id>/reset-password', methods=['POST'])
@login_required
def admin_reset_password(user_id):
    result = admin_required()
    if result:
        return result

    user = User.query.get_or_404(user_id)
    new_password = request.form.get('new_password')

    if not new_password or len(new_password) < 6:
        flash('Password must be at least 6 characters.', 'warning')
        return redirect(url_for('admin.admin_dashboard'))

    user.set_password(new_password)
    db.session.commit()
    flash('Password reset successfully.', 'success')
    return redirect(url_for('admin.admin_dashboard'))


@bp.route('/user/<int:user_id>/delete', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    result = admin_required()
    if result:
        return result

    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete yourself.', 'warning')
        return redirect(url_for('admin.admin_dashboard'))

    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully.', 'info')
    return redirect(url_for('admin.admin_dashboard'))


@bp.route('/profile')
@login_required
def admin_profile():
    result = admin_required()
    if result:
        return result

    check_and_award_achievements(current_user.id)
    stats = get_user_stats(current_user.id)
    score = get_user_stats(current_user.id)['score']
    from app.utils.helpers import get_rank_score
    score = get_rank_score(current_user.id)

    achievements = db.session.query(Achievement).join(
        UserAchievement, UserAchievement.achievement_id == Achievement.id
    ).filter(UserAchievement.user_id == current_user.id).order_by(
        UserAchievement.earned_at.desc()
    ).all()

    return render_template('admin_profile.html',
                         user=current_user,
                         stats=stats,
                         score=score,
                         achievements=achievements,
                         study_calendar={})


@bp.route('/achievements')
@login_required
def admin_achievements():
    result = admin_required()
    if result:
        return result

    achievements = Achievement.query.order_by(Achievement.name.asc()).all()
    return render_template('admin_achievements.html', achievements=achievements)


@bp.route('/achievements/add', methods=['POST'])
@login_required
def admin_add_achievement():
    result = admin_required()
    if result:
        return result

    key = request.form.get('key', '').strip()
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    icon = request.form.get('icon', 'bi-trophy').strip()
    color = request.form.get('color', 'warning').strip()

    if not key or not name or not description:
        flash('Key, name, and description are required.', 'warning')
        return redirect(url_for('admin.admin_achievements'))

    if Achievement.query.filter_by(key=key).first():
        flash('An achievement with this key already exists.', 'warning')
        return redirect(url_for('admin.admin_achievements'))

    ach = Achievement(key=key, name=name, description=description, icon=icon, color=color)
    db.session.add(ach)
    db.session.commit()
    flash('Achievement added successfully!', 'success')
    return redirect(url_for('admin.admin_achievements'))


@bp.route('/achievements/<int:ach_id>/edit', methods=['POST'])
@login_required
def admin_edit_achievement(ach_id):
    result = admin_required()
    if result:
        return result

    ach = Achievement.query.get_or_404(ach_id)
    key = request.form.get('key', '').strip()
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    icon = request.form.get('icon', 'bi-trophy').strip()
    color = request.form.get('color', 'warning').strip()

    if not key or not name or not description:
        flash('Key, name, and description are required.', 'warning')
        return redirect(url_for('admin.admin_achievements'))

    existing = Achievement.query.filter(Achievement.key == key, Achievement.id != ach.id).first()
    if existing:
        flash('Another achievement with this key already exists.', 'warning')
        return redirect(url_for('admin.admin_achievements'))

    ach.key = key
    ach.name = name
    ach.description = description
    ach.icon = icon
    ach.color = color
    db.session.commit()
    flash('Achievement updated successfully!', 'success')
    return redirect(url_for('admin.admin_achievements'))


@bp.route('/achievements/<int:ach_id>/delete', methods=['POST'])
@login_required
def admin_delete_achievement(ach_id):
    result = admin_required()
    if result:
        return result

    ach = Achievement.query.get_or_404(ach_id)
    UserAchievement.query.filter_by(achievement_id=ach.id).delete()
    db.session.delete(ach)
    db.session.commit()
    flash('Achievement deleted successfully.', 'info')
    return redirect(url_for('admin.admin_achievements'))


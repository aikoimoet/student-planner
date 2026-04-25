import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime
from app.extensions import db
from app.models import User, Achievement, UserAchievement, StudySession, Friendship
from app.utils.helpers import get_user_stats, get_rank_score, check_and_award_achievements

bp = Blueprint('profile', __name__, url_prefix='/profile')


@bp.route('/')
@login_required
def profile():
    check_and_award_achievements(current_user.id)
    stats = get_user_stats(current_user.id)
    score = get_rank_score(current_user.id)

    achievements = db.session.query(Achievement).join(
        UserAchievement, UserAchievement.achievement_id == Achievement.id
    ).filter(UserAchievement.user_id == current_user.id).order_by(
        UserAchievement.earned_at.desc()
    ).all()

    from datetime import date, timedelta
    today = date.today()
    study_days = {}
    for i in range(30):
        d = today - timedelta(days=i)
        study_days[d.isoformat()] = False

    sessions = StudySession.query.filter_by(user_id=current_user.id).filter(
        StudySession.date >= datetime.combine(today - timedelta(days=29), datetime.min.time())
    ).all()
    for s in sessions:
        study_days[s.date.date().isoformat()] = True

    return render_template('profile.html',
                         user=current_user,
                         stats=stats,
                         score=score,
                         achievements=achievements,
                         study_calendar=study_days)


@bp.route('/<int:user_id>')
@login_required
def view_profile(user_id):
    user = User.query.get_or_404(user_id)
    friendship = Friendship.query.filter(
        ((Friendship.requester_id == current_user.id) & (Friendship.addressee_id == user_id)) |
        ((Friendship.addressee_id == current_user.id) & (Friendship.requester_id == user_id)),
        Friendship.status == 'accepted'
    ).first()

    if not friendship and user_id != current_user.id:
        flash('You can only view profiles of your friends.', 'warning')
        return redirect(url_for('friends.friends'))

    stats = get_user_stats(user.id)
    score = get_rank_score(user.id)

    achievements = db.session.query(Achievement).join(
        UserAchievement, UserAchievement.achievement_id == Achievement.id
    ).filter(UserAchievement.user_id == user.id).order_by(
        UserAchievement.earned_at.desc()
    ).all()

    return render_template('profile.html',
                         user=user,
                         stats=stats,
                         score=score,
                         achievements=achievements,
                         study_calendar={})


@bp.route('/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        file = request.files.get('profile_photo')
        if file and file.filename:
            allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
            ext = file.filename.rsplit('.', 1)[-1].lower()
            if ext in allowed_extensions:
                filename = secure_filename(f"user_{current_user.id}_{file.filename}")
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                current_user.profile_photo = filename
            else:
                flash('Invalid file type. Allowed: png, jpg, jpeg, gif, webp', 'warning')
                return redirect(url_for('profile.edit_profile'))

        username = request.form.get('username', '').strip()
        if username and username != current_user.username:
            if len(username) < 3:
                flash('Username must be at least 3 characters.', 'warning')
                return redirect(url_for('profile.edit_profile'))
            if User.query.filter(User.username == username, User.id != current_user.id).first():
                flash('Username already taken.', 'warning')
                return redirect(url_for('profile.edit_profile'))
            current_user.username = username

        email = request.form.get('email')
        if email and email != current_user.email:
            if User.query.filter(User.email == email, User.id != current_user.id).first():
                flash('Email already in use.', 'warning')
                return redirect(url_for('profile.edit_profile'))
            current_user.email = email

        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        if current_password or new_password or confirm_password:
            if not current_user.check_password(current_password):
                flash('Current password is incorrect.', 'danger')
                return redirect(url_for('profile.edit_profile'))
            if new_password != confirm_password:
                flash('New passwords do not match.', 'warning')
                return redirect(url_for('profile.edit_profile'))
            if len(new_password) < 6:
                flash('New password must be at least 6 characters.', 'warning')
                return redirect(url_for('profile.edit_profile'))
            current_user.set_password(new_password)

        dob_str = request.form.get('date_of_birth')
        if dob_str:
            current_user.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
        else:
            current_user.date_of_birth = None

        current_user.class_grade = request.form.get('class_grade', '').strip() or None

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        if current_user.is_admin:
            return redirect(url_for('admin.admin_profile'))
        return redirect(url_for('profile.profile'))

    template = 'admin_edit_profile.html' if current_user.is_admin else 'edit_profile.html'
    return render_template(template, user=current_user)


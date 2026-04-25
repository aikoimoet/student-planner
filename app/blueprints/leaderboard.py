from datetime import date, datetime, timedelta
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.models import User, StudySession
from app.utils.helpers import get_user_stats, get_rank_score, calculate_streak

bp = Blueprint('leaderboard', __name__)


@bp.route('/leaderboard')
@login_required
def leaderboard():
    all_users = User.query.all()
    ranked = []
    for u in all_users:
        stats = get_user_stats(u.id)
        score = get_rank_score(u.id)
        ranked.append({
            'user': u,
            'score': score,
            'stats': stats
        })

    ranked.sort(key=lambda x: x['score'], reverse=True)
    for idx, r in enumerate(ranked):
        r['rank'] = idx + 1

    return render_template('leaderboard.html', ranked=ranked)


@bp.route('/streak')
@login_required
def streak():
    current_streak, best_streak = calculate_streak(current_user.id)
    stats = get_user_stats(current_user.id)

    today = date.today()
    labels = []
    data = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        labels.append(d.strftime('%a'))
        day_start = datetime.combine(d, datetime.min.time())
        day_end = day_start + timedelta(days=1)
        total = db.session.query(func.sum(StudySession.duration)).filter(
            StudySession.user_id == current_user.id,
            StudySession.date >= day_start,
            StudySession.date < day_end
        ).scalar() or 0
        data.append(round(total / 60, 1))

    recent_sessions = StudySession.query.filter_by(user_id=current_user.id).order_by(
        StudySession.date.desc()
    ).limit(10).all()

    return render_template('streak.html',
                         current_streak=current_streak,
                         best_streak=best_streak,
                         total_hours=stats['total_study_hours'],
                         labels=labels,
                         data=data,
                         recent_sessions=recent_sessions)

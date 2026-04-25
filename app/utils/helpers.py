from datetime import date, datetime, timedelta
from sqlalchemy import func, text
from app.extensions import db
from app.models import StudySession, Task, Grade, Friendship, Achievement, UserAchievement


def calculate_streak(user_id):
    """Calculate current consecutive days with study sessions."""
    sessions = StudySession.query.filter_by(user_id=user_id).order_by(StudySession.date.desc()).all()
    if not sessions:
        return 0, 0  # current_streak, best_streak

    # Get unique dates with sessions (date only)
    study_dates = sorted(set([s.date.date() for s in sessions]), reverse=True)

    current_streak = 0
    best_streak = 0
    temp_streak = 0
    prev_date = None

    for d in study_dates:
        if prev_date is None:
            temp_streak = 1
        elif (prev_date - d).days == 1:
            temp_streak += 1
        else:
            best_streak = max(best_streak, temp_streak)
            temp_streak = 1
        prev_date = d

    best_streak = max(best_streak, temp_streak)

    # Check if current streak is ongoing (studied today or yesterday)
    today = date.today()
    if study_dates and (today - study_dates[0]).days <= 1:
        current_streak = temp_streak
    else:
        current_streak = 0

    return current_streak, best_streak


def get_user_stats(user_id):
    """Compute stats for a user."""
    total_tasks = Task.query.filter_by(user_id=user_id).count()
    completed_tasks = Task.query.filter_by(user_id=user_id, status='completed').count()
    total_study_minutes = db.session.query(func.sum(StudySession.duration)).filter_by(user_id=user_id).scalar() or 0
    total_grades = Grade.query.filter_by(user_id=user_id).count()
    avg_grade = 0
    if total_grades > 0:
        avg_grade = round(
            sum(g.percentage for g in Grade.query.filter_by(user_id=user_id).all()) / total_grades, 1
        )
    current_streak, best_streak = calculate_streak(user_id)
    score = round(
        round(total_study_minutes / 60, 1) * 10 +
        completed_tasks * 5 +
        current_streak * 50 +
        avg_grade * 2, 1
    )
    return {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'total_study_minutes': total_study_minutes,
        'total_study_hours': round(total_study_minutes / 60, 1),
        'total_grades': total_grades,
        'avg_grade': avg_grade,
        'current_streak': current_streak,
        'best_streak': best_streak,
        'score': score,
    }


def get_rank_score(user_id):
    """Compute a ranking score for leaderboard."""
    stats = get_user_stats(user_id)
    score = (
        stats['total_study_hours'] * 10 +
        stats['completed_tasks'] * 5 +
        stats['current_streak'] * 50 +
        stats['avg_grade'] * 2
    )
    return round(score, 1)


ACHIEVEMENTS_DATA = [
    {'key': 'first_task', 'name': 'Getting Started', 'description': 'Add your first task.', 'icon': 'bi-check-circle', 'color': 'primary'},
    {'key': 'task_master_10', 'name': 'Task Master', 'description': 'Complete 10 tasks.', 'icon': 'bi-list-check', 'color': 'success'},
    {'key': 'task_master_50', 'name': 'Task Champion', 'description': 'Complete 50 tasks.', 'icon': 'bi-trophy', 'color': 'warning'},
    {'key': 'first_study', 'name': 'First Step', 'description': 'Log your first study session.', 'icon': 'bi-book', 'color': 'info'},
    {'key': 'study_10_hours', 'name': 'Scholar', 'description': 'Study for 10 hours total.', 'icon': 'bi-clock-history', 'color': 'primary'},
    {'key': 'study_50_hours', 'name': 'Bookworm', 'description': 'Study for 50 hours total.', 'icon': 'bi-journal-bookmark', 'color': 'success'},
    {'key': 'streak_3', 'name': 'On Fire', 'description': 'Maintain a 3-day study streak.', 'icon': 'bi-fire', 'color': 'danger'},
    {'key': 'streak_7', 'name': 'Unstoppable', 'description': 'Maintain a 7-day study streak.', 'icon': 'bi-lightning', 'color': 'warning'},
    {'key': 'streak_30', 'name': 'Legendary', 'description': 'Maintain a 30-day study streak.', 'icon': 'bi-star-fill', 'color': 'warning'},
    {'key': 'straight_a', 'name': 'Straight A', 'description': 'Achieve an average grade of 90% or higher.', 'icon': 'bi-award', 'color': 'success'},
    {'key': 'first_friend', 'name': 'Social Butterfly', 'description': 'Make your first friend.', 'icon': 'bi-people', 'color': 'info'},
    {'key': 'collector', 'name': 'Collector', 'description': 'Earn 5 achievements.', 'icon': 'bi-gem', 'color': 'primary'},
]


def init_achievements():
    """Seed achievements if they don't exist."""
    for ach in ACHIEVEMENTS_DATA:
        if not Achievement.query.filter_by(key=ach['key']).first():
            db.session.add(Achievement(**ach))
    db.session.commit()


def migrate_db():
    """Add missing columns to existing SQLite database."""
    inspector = db.inspect(db.engine)
    user_columns = [c['name'] for c in inspector.get_columns('user')]
    with db.engine.connect() as conn:
        if 'profile_photo' not in user_columns:
            conn.execute(text("ALTER TABLE user ADD COLUMN profile_photo VARCHAR(255)"))
        if 'date_of_birth' not in user_columns:
            conn.execute(text("ALTER TABLE user ADD COLUMN date_of_birth DATE"))
        if 'class_grade' not in user_columns:
            conn.execute(text("ALTER TABLE user ADD COLUMN class_grade VARCHAR(50)"))
        conn.commit()


def check_and_award_achievements(user_id):
    """Check conditions and award new achievements to a user."""
    from app.models import User
    init_achievements()
    stats = get_user_stats(user_id)

    # Get already earned keys
    earned_ids = [ua.achievement_id for ua in UserAchievement.query.filter_by(user_id=user_id).all()]
    earned_keys = set()
    for aid in earned_ids:
        a = Achievement.query.get(aid)
        if a:
            earned_keys.add(a.key)

    new_awards = []

    conditions = {
        'first_task': stats['total_tasks'] >= 1,
        'task_master_10': stats['completed_tasks'] >= 10,
        'task_master_50': stats['completed_tasks'] >= 50,
        'first_study': stats['total_study_minutes'] > 0,
        'study_10_hours': stats['total_study_hours'] >= 10,
        'study_50_hours': stats['total_study_hours'] >= 50,
        'streak_3': stats['current_streak'] >= 3,
        'streak_7': stats['current_streak'] >= 7,
        'streak_30': stats['current_streak'] >= 30,
        'straight_a': stats['avg_grade'] >= 90,
    }

    for key, condition in conditions.items():
        if condition and key not in earned_keys:
            ach = Achievement.query.filter_by(key=key).first()
            if ach:
                db.session.add(UserAchievement(user_id=user_id, achievement_id=ach.id))
                new_awards.append(ach)

    # Check first_friend separately
    friend_count = Friendship.query.filter(
        ((Friendship.requester_id == user_id) | (Friendship.addressee_id == user_id)),
        Friendship.status == 'accepted'
    ).count()
    if friend_count >= 1 and 'first_friend' not in earned_keys:
        ach = Achievement.query.filter_by(key='first_friend').first()
        if ach:
            db.session.add(UserAchievement(user_id=user_id, achievement_id=ach.id))
            new_awards.append(ach)

    # Collector achievement: count after adding above
    if len(earned_keys) + len(new_awards) >= 5 and 'collector' not in earned_keys:
        ach = Achievement.query.filter_by(key='collector').first()
        if ach:
            # Ensure not already added in this batch
            if ach not in new_awards:
                db.session.add(UserAchievement(user_id=user_id, achievement_id=ach.id))
                new_awards.append(ach)

    db.session.commit()
    return new_awards


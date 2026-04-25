import json
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy import func
import plotly.graph_objs as go
from plotly.utils import PlotlyJSONEncoder
from app.extensions import db
from app.models import Task
from app.utils.helpers import get_user_stats

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    return redirect(url_for('main.dashboard'))


@bp.route('/dashboard')
@login_required
def dashboard():
    # Task statistics
    total_tasks = Task.query.filter_by(user_id=current_user.id).count()
    completed_tasks = Task.query.filter_by(user_id=current_user.id, status='completed').count()
    pending_tasks = Task.query.filter_by(user_id=current_user.id, status='pending').count()
    in_progress_tasks = Task.query.filter_by(user_id=current_user.id, status='in_progress').count()

    # Priority distribution for pie chart
    priority_counts = db.session.query(
        Task.priority, func.count(Task.id)
    ).filter_by(user_id=current_user.id).group_by(Task.priority).all()

    priority_labels = [p[0] for p in priority_counts]
    priority_values = [p[1] for p in priority_counts]

    pie_chart = go.Figure(data=[go.Pie(labels=priority_labels, values=priority_values, hole=0.3)])
    pie_chart.update_layout(
        title_text='Tasks by Priority',
        showlegend=True,
        autosize=True,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    pie_chart_json = json.dumps(pie_chart, cls=PlotlyJSONEncoder)

    # Study hours by subject (last 7 days)
    from app.models import StudySession
    week_ago = datetime.utcnow() - timedelta(days=7)
    study_data = db.session.query(
        StudySession.subject, func.sum(StudySession.duration)
    ).filter(
        StudySession.user_id == current_user.id,
        StudySession.date >= week_ago
    ).group_by(StudySession.subject).all()

    study_subjects = [s[0] for s in study_data]
    study_hours = [round(s[1] / 60, 1) if s[1] else 0 for s in study_data]

    bar_chart = go.Figure(data=[go.Bar(x=study_subjects, y=study_hours)])
    bar_chart.update_layout(
        title_text='Study Hours by Subject (Last 7 Days)',
        xaxis_title='Subject',
        yaxis_title='Hours',
        autosize=True,
        margin=dict(l=40, r=20, t=50, b=60),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    bar_chart_json = json.dumps(bar_chart, cls=PlotlyJSONEncoder)

    # Recent tasks
    recent_tasks = Task.query.filter_by(user_id=current_user.id).order_by(
        Task.created_at.desc()
    ).limit(5).all()

    return render_template('dashboard.html',
                         total_tasks=total_tasks,
                         completed_tasks=completed_tasks,
                         pending_tasks=pending_tasks,
                         in_progress_tasks=in_progress_tasks,
                         pie_chart_json=pie_chart_json,
                         bar_chart_json=bar_chart_json,
                         recent_tasks=recent_tasks)


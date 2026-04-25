import json
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import func
import plotly.graph_objs as go
from plotly.utils import PlotlyJSONEncoder
from app.extensions import db
from app.models import Grade

bp = Blueprint('grades', __name__, url_prefix='/grades')


@bp.route('/')
@login_required
def grades():
    all_grades = Grade.query.filter_by(user_id=current_user.id).order_by(
        Grade.date.desc()
    ).all()

    total_grades = len(all_grades)
    avg_percentage = 0
    best_subject = '-'
    recent_grade = None

    if all_grades:
        avg_percentage = round(
            sum(g.percentage for g in all_grades) / total_grades, 1
        )
        recent_grade = all_grades[0]

        subject_avgs = db.session.query(
            Grade.subject,
            func.avg(Grade.score / Grade.max_score * 100).label('avg_pct')
        ).filter_by(user_id=current_user.id).group_by(Grade.subject).all()

        if subject_avgs:
            best = max(subject_avgs, key=lambda x: x.avg_pct)
            best_subject = best.subject

    trend_grades = Grade.query.filter_by(user_id=current_user.id).order_by(
        Grade.date.asc()
    ).limit(30).all()

    trend_dates = [g.date.strftime('%b %d') for g in trend_grades]
    trend_scores = [g.percentage for g in trend_grades]

    line_chart = go.Figure(data=[go.Scatter(
        x=trend_dates,
        y=trend_scores,
        mode='lines+markers',
        line=dict(color='#4e73df', width=2),
        marker=dict(size=6)
    )])
    line_chart.update_layout(
        title_text='Grade Trend Over Time',
        xaxis_title='Date',
        yaxis_title='Score (%)',
        autosize=True,
        margin=dict(l=40, r=20, t=50, b=60),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        yaxis=dict(range=[0, 105])
    )
    line_chart_json = json.dumps(line_chart, cls=PlotlyJSONEncoder)

    subject_avg_data = db.session.query(
        Grade.subject,
        func.avg(Grade.score / Grade.max_score * 100).label('avg_pct')
    ).filter_by(user_id=current_user.id).group_by(Grade.subject).all()

    subj_names = [s[0] for s in subject_avg_data]
    subj_avgs = [round(s[1], 1) for s in subject_avg_data]

    bar_chart = go.Figure(data=[go.Bar(
        x=subj_names,
        y=subj_avgs,
        marker_color='#36b9cc'
    )])
    bar_chart.update_layout(
        title_text='Average Score by Subject',
        xaxis_title='Subject',
        yaxis_title='Average (%)',
        autosize=True,
        margin=dict(l=40, r=20, t=50, b=60),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        yaxis=dict(range=[0, 105])
    )
    bar_chart_json = json.dumps(bar_chart, cls=PlotlyJSONEncoder)

    return render_template('grades.html',
                         grades=all_grades,
                         total_grades=total_grades,
                         avg_percentage=avg_percentage,
                         best_subject=best_subject,
                         recent_grade=recent_grade,
                         line_chart_json=line_chart_json,
                         bar_chart_json=bar_chart_json)


@bp.route('/add', methods=['POST'])
@login_required
def add_grade():
    subject = request.form.get('subject')
    title = request.form.get('title')
    score = request.form.get('score', 0)
    max_score = request.form.get('max_score', 100)
    grade_type = request.form.get('grade_type', 'task')
    date_str = request.form.get('date')
    notes = request.form.get('notes')

    grade_date = datetime.utcnow()
    if date_str:
        grade_date = datetime.strptime(date_str, '%Y-%m-%d')

    grade = Grade(
        subject=subject,
        title=title,
        score=float(score),
        max_score=float(max_score),
        grade_type=grade_type,
        date=grade_date,
        notes=notes,
        user_id=current_user.id
    )
    db.session.add(grade)
    db.session.commit()
    flash('Grade added successfully!', 'success')
    return redirect(url_for('grades.grades'))


@bp.route('/<int:grade_id>/delete', methods=['POST'])
@login_required
def delete_grade(grade_id):
    grade = Grade.query.get_or_404(grade_id)
    if grade.user_id != current_user.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('grades.grades'))

    db.session.delete(grade)
    db.session.commit()
    flash('Grade deleted!', 'info')
    return redirect(url_for('grades.grades'))


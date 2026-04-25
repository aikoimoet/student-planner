from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, Friendship
from app.utils.helpers import check_and_award_achievements

bp = Blueprint('friends', __name__, url_prefix='/friends')


@bp.route('/')
@login_required
def friends():
    accepted = Friendship.query.filter(
        ((Friendship.requester_id == current_user.id) | (Friendship.addressee_id == current_user.id)),
        Friendship.status == 'accepted'
    ).all()

    from app.utils.helpers import get_user_stats
    friends_list = []
    for f in accepted:
        other = f.addressee if f.requester_id == current_user.id else f.requester
        stats = get_user_stats(other.id)
        friends_list.append({'user': other, 'stats': stats, 'friendship': f})

    pending_received = Friendship.query.filter_by(
        addressee_id=current_user.id, status='pending'
    ).all()

    pending_sent = Friendship.query.filter_by(
        requester_id=current_user.id, status='pending'
    ).all()

    return render_template('friends.html',
                         friends=friends_list,
                         pending_received=pending_received,
                         pending_sent=pending_sent)


@bp.route('/search')
@login_required
def search_friends():
    query = request.args.get('q', '').strip()
    results = []
    if query:
        results = User.query.filter(
            User.username.contains(query),
            User.id != current_user.id
        ).limit(10).all()

    filtered = []
    for u in results:
        existing = Friendship.query.filter(
            ((Friendship.requester_id == current_user.id) & (Friendship.addressee_id == u.id)) |
            ((Friendship.addressee_id == current_user.id) & (Friendship.requester_id == u.id))
        ).first()
        if not existing:
            filtered.append(u)

    return render_template('friends.html',
                         search_query=query,
                         search_results=filtered,
                         friends=[],
                         pending_received=[],
                         pending_sent=[])


@bp.route('/request/<int:user_id>', methods=['POST'])
@login_required
def send_friend_request(user_id):
    if user_id == current_user.id:
        flash('You cannot friend yourself.', 'warning')
        return redirect(url_for('friends.friends'))

    existing = Friendship.query.filter(
        ((Friendship.requester_id == current_user.id) & (Friendship.addressee_id == user_id)) |
        ((Friendship.addressee_id == current_user.id) & (Friendship.requester_id == user_id))
    ).first()

    if existing:
        flash('Friendship already exists.', 'info')
    else:
        f = Friendship(requester_id=current_user.id, addressee_id=user_id, status='pending')
        db.session.add(f)
        db.session.commit()
        flash('Friend request sent!', 'success')
    return redirect(url_for('friends.friends'))


@bp.route('/accept/<int:friendship_id>', methods=['POST'])
@login_required
def accept_friend_request(friendship_id):
    f = Friendship.query.get_or_404(friendship_id)
    if f.addressee_id != current_user.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('friends.friends'))
    f.status = 'accepted'
    db.session.commit()
    check_and_award_achievements(f.requester_id)
    check_and_award_achievements(f.addressee_id)
    flash('Friend request accepted!', 'success')
    return redirect(url_for('friends.friends'))


@bp.route('/remove/<int:friendship_id>', methods=['POST'])
@login_required
def remove_friend(friendship_id):
    f = Friendship.query.get_or_404(friendship_id)
    if current_user.id not in [f.requester_id, f.addressee_id]:
        flash('Unauthorized', 'danger')
        return redirect(url_for('friends.friends'))
    db.session.delete(f)
    db.session.commit()
    flash('Friend removed.', 'info')
    return redirect(url_for('friends.friends'))


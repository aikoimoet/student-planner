import os

replacements = {
    "url_for('login')": "url_for('auth.login')",
    "url_for('register')": "url_for('auth.register')",
    "url_for('logout')": "url_for('auth.logout')",
    "url_for('dashboard')": "url_for('main.dashboard')",
    "url_for('tasks')": "url_for('tasks.tasks')",
    "url_for('add_task')": "url_for('tasks.add_task')",
    "url_for('update_task'": "url_for('tasks.update_task'",
    "url_for('delete_task'": "url_for('tasks.delete_task'",
    "url_for('study_log')": "url_for('study.study_log')",
    "url_for('add_study_session')": "url_for('study.add_study_session')",
    "url_for('grades')": "url_for('grades.grades')",
    "url_for('add_grade')": "url_for('grades.add_grade')",
    "url_for('delete_grade'": "url_for('grades.delete_grade'",
    "url_for('calendar')": "url_for('calendar.calendar')",
    "url_for('add_task_from_calendar')": "url_for('calendar.add_task_from_calendar')",
    "url_for('friends')": "url_for('friends.friends')",
    "url_for('search_friends')": "url_for('friends.search_friends')",
    "url_for('send_friend_request'": "url_for('friends.send_friend_request'",
    "url_for('accept_friend_request'": "url_for('friends.accept_friend_request'",
    "url_for('remove_friend'": "url_for('friends.remove_friend'",
    "url_for('profile')": "url_for('profile.profile')",
    "url_for('view_profile'": "url_for('profile.view_profile'",
    "url_for('edit_profile')": "url_for('profile.edit_profile')",
    "url_for('admin_login')": "url_for('admin.admin_login')",
    "url_for('admin_dashboard')": "url_for('admin.admin_dashboard')",
    "url_for('admin_profile')": "url_for('admin.admin_profile')",
    "url_for('admin_achievements')": "url_for('admin.admin_achievements')",
    "url_for('admin_add_achievement')": "url_for('admin.admin_add_achievement')",
    "url_for('leaderboard')": "url_for('leaderboard.leaderboard')",
    "url_for('streak')": "url_for('leaderboard.streak')",
}

endpoint_replacements = {
    "request.endpoint == 'dashboard'": "request.endpoint == 'main.dashboard'",
    "request.endpoint == 'tasks'": "request.endpoint == 'tasks.tasks'",
    "request.endpoint == 'study_log'": "request.endpoint == 'study.study_log'",
    "request.endpoint == 'grades'": "request.endpoint == 'grades.grades'",
    "request.endpoint == 'calendar'": "request.endpoint == 'calendar.calendar'",
    "request.endpoint == 'streak'": "request.endpoint == 'leaderboard.streak'",
    "request.endpoint == 'friends'": "request.endpoint == 'friends.friends'",
    "request.endpoint == 'leaderboard'": "request.endpoint == 'leaderboard.leaderboard'",
    "request.endpoint == 'profile'": "request.endpoint == 'profile.profile'",
    "request.endpoint == 'admin_dashboard'": "request.endpoint == 'admin.admin_dashboard'",
    "request.endpoint == 'admin_achievements'": "request.endpoint == 'admin.admin_achievements'",
}

for root, dirs, files in os.walk('templates'):
    for file in files:
        if file.endswith('.html'):
            path = os.path.join(root, file)
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            original = content
            for old, new in replacements.items():
                content = content.replace(old, new)
            for old, new in endpoint_replacements.items():
                content = content.replace(old, new)
            if content != original:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f'Updated: {path}')

print('Done updating templates!')

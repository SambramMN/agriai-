"""
AgriAI — Authentication Module
Flask-Login integration with role-based access control.
"""
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

from modules.db_manager import (
    create_user, get_user_by_username, get_user_by_id, get_user_by_email
)

# Blueprint
auth_bp = Blueprint('auth', __name__)

# Login Manager
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'


class User(UserMixin):
    """User model for Flask-Login."""
    def __init__(self, id, username, email, role, city=''):
        self.id = id
        self.username = username
        self.email = email
        self.role = role
        self.city = city

    @property
    def is_admin(self):
        return self.role == 'admin'


@login_manager.user_loader
def load_user(user_id):
    user_data = get_user_by_id(int(user_id))
    if user_data:
        return User(
            id=user_data['id'],
            username=user_data['username'],
            email=user_data['email'],
            role=user_data['role'],
            city=user_data['city']
        )
    return None


def admin_required(f):
    """Decorator: require admin role."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ═══════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user_data = get_user_by_username(username)

        if user_data and check_password_hash(user_data['password_hash'], password):
            user = User(
                id=user_data['id'],
                username=user_data['username'],
                email=user_data['email'],
                role=user_data['role'],
                city=user_data['city']
            )
            login_user(user, remember=True)
            flash(f'Welcome back, {username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        city = request.form.get('city', '').strip()

        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if get_user_by_username(username):
            flash('Username already exists.', 'danger')
            return render_template('register.html')

        if get_user_by_email(email):
            flash('Email already registered.', 'danger')
            return render_template('register.html')

        # Create user
        password_hash = generate_password_hash(password)
        success = create_user(username, email, password_hash, role='user', city=city)

        if success:
            flash('Account created! Please login.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Registration failed. Try again.', 'danger')

    return render_template('register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))

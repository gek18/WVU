import re

from flask import Blueprint, abort, flash as flask_flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func

from .extensions import db
from .i18n import translate
from .models import User

auth_bp = Blueprint("auth", __name__)


def flash(message, category=None):
    flask_flash(translate(message), category)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        errors = []
        if not 2 <= len(name) <= 100:
            errors.append("Ad 2 ile 100 karakter arasında olmalıdır.")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 255:
            errors.append("Geçerli bir e-posta adresi girin.")
        if len(password) < 8 or len(password) > 128:
            errors.append("Şifre en az 8 karakter olmalıdır.")
        if db.session.scalar(db.select(User.id).where(func.lower(User.email) == email)):
            errors.append("Bu e-posta adresi zaten kayıtlı.")
        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("auth/register.html"), 400
        user = User(name=name, email=email, role="student")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Hesap başarıyla oluşturuldu.", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        return redirect(url_for("auth.login"))
    return render_template("auth/choose_login.html")


@auth_bp.route("/login/<role>", methods=["GET", "POST"])
def role_login(role):
    role_labels = {"student": "Öğrenci", "technician": "Teknisyen", "manager": "Yönetici"}
    if role not in role_labels:
        abort(404)
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.session.scalar(db.select(User).where(func.lower(User.email) == email))
        password_valid = user is not None and user.check_password(password)
        if not password_valid or not user.is_active or user.role != role:
            flash("E-posta adresi veya şifre yanlış.", "danger")
            return render_template("auth/login.html", role=role, role_label=role_labels[role]), 401
        login_user(user, remember=not user.must_change_password and request.form.get("remember") == "on")
        if user.must_change_password:
            return redirect(url_for("auth.change_password"))
        return redirect(url_for("main.dashboard"))
    return render_template("auth/login.html", role=role, role_label=role_labels[role])


@auth_bp.before_app_request
def require_password_change():
    if request.endpoint in {"static", "auth.change_password", "auth.logout", "language.set_language", "health"}:
        return
    if current_user.is_authenticated and current_user.must_change_password:
        if request.blueprint == "api":
            return jsonify(error=translate("Devam etmek için geçici şifrenizi değiştirin.")), 403
        return redirect(url_for("auth.change_password"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    return password_form(current_user, reset=False)


@auth_bp.route("/users/<int:user_id>/reset-password", methods=["GET", "POST"])
@login_required
def reset_password(user_id):
    if current_user.role != "manager":
        abort(403)
    target = db.get_or_404(User, user_id)
    if target.role not in {"student", "technician"}:
        abort(404)
    return password_form(target, reset=True)


def password_form(target, *, reset):
    def form(error=None):
        return render_template("auth/password.html", target=target, reset=reset, error=error), 400 if error else 200

    if request.method == "GET":
        return form()

    current = request.form.get("current_password", "")
    new = request.form.get("new_password", "")
    if not current or not current_user.check_password(current):
        return form("Mevcut şifre yanlış.")
    if not 8 <= len(new) <= 128 or not new.strip():
        return form("Şifre 8–128 karakter olmalıdır.")
    if new != request.form.get("confirm_password"):
        return form("Şifreler eşleşmiyor.")
    if new == current:
        return form("Farklı bir şifre seçin.")

    # Never overwrite a concurrent reset, password change or account deactivation.
    version = target.session_version
    target = db.session.scalar(db.select(User).where(
        User.id == target.id, User.session_version == version
    ).with_for_update().execution_options(populate_existing=True))
    if target is None:
        abort(409)
    target.set_password(new)
    target.must_change_password = reset
    target.session_version += 1
    db.session.commit()
    if reset:
        flash("Geçici şifre kaydedildi. Kullanıcı ilk girişte şifresini değiştirmelidir.", "success")
        return redirect(url_for("main.students" if target.role == "student" else "main.rooms"))

    logout_user()
    login_user(target)
    flash("Şifreniz değiştirildi. Diğer oturumlar kapatıldı.", "success")
    return redirect(url_for("main.dashboard"))


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("Oturum kapatıldı.", "info")
    return redirect(url_for("auth.login"))

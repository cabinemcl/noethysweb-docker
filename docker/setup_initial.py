from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db.utils import OperationalError, ProgrammingError
from django.http import Http404, HttpResponse
from django.shortcuts import redirect
from django.template import engines
from django.templatetags.static import static

_setup_done = False


def superuser_exists():
    """True / False, ou None si la base n'est pas utilisable."""
    try:
        return get_user_model().objects.filter(is_superuser=True).exists()
    except (OperationalError, ProgrammingError):
        return None


class FirstRunSetupMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        global _setup_done
        if not _setup_done:
            etat = superuser_exists()
            if etat:
                _setup_done = True
            elif etat is False and not request.path.startswith(("/setup/", "/static/", "/media/")):
                return redirect("/setup/")
        return self.get_response(request)


class SetupForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Nom d'utilisateur", "autofocus": True}),
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Mot de passe", "id": "id_password"}),
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Confirmer le mot de passe"}),
    )

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2:
            if p1 != p2:
                raise forms.ValidationError("Les mots de passe ne correspondent pas.")
            validate_password(p1)
        return data


PAGE = """
{% extends "core/base_login.html" %}

{% block titre_contenu %}Initialisation : création du compte administrateur{% endblock titre_contenu %}

{% block contenu_page %}
    <form method="post">
        {% csrf_token %}

        {% for error in form.non_field_errors %}
            <div class="alert alert-danger"><strong>{{ error|escape }}</strong></div>
        {% endfor %}

        {% for error in form.username.errors %}
            <div class="alert alert-danger">{{ error|escape }}</div>
        {% endfor %}
        <div class="form-group has-feedback input-group ligne">
            <div class="input-group-prepend">
                <span class="input-group-text"><i class="fa fa-fw fa-user"></i></span>
            </div>
            {{ form.username }}
        </div>

        {% for error in form.password1.errors %}
            <div class="alert alert-danger">{{ error|escape }}</div>
        {% endfor %}
        <div class="form-group has-feedback input-group ligne">
            <div class="input-group-prepend">
                <span class="input-group-text"><i class="fa fa-fw fa-lock"></i></span>
            </div>
            {{ form.password1 }}
            <div class="input-group-append">
                <span class="input-group-text">
                    <a id="id_afficher_mdp" href="" title="Afficher ou masquer le mot de passe"><i id="id_eye" class="fa fa-fw fa-eye-slash" aria-hidden="true"></i></a>
                </span>
            </div>
        </div>

        <div class="form-group has-feedback input-group ligne">
            <div class="input-group-prepend">
                <span class="input-group-text"><i class="fa fa-fw fa-lock"></i></span>
            </div>
            {{ form.password2 }}
        </div>

        <button class="btn btn-block btn-primary login-btn mb-4" type="submit">Créer l'administrateur</button>
    </form>
{% endblock contenu_page %}
"""


def setup_view(request):
    if superuser_exists() is not False:
        raise Http404
    User = get_user_model()
    form = SetupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        User.objects.create_superuser(username=d["username"], password=d["password1"])
        return redirect("/" + settings.URL_BUREAU)
    html = engines["django"].from_string(PAGE).render(
        {"form": form, "url_image_fond": static("images/bureau.jpg")}, request
    )
    return HttpResponse(html)

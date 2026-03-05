from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import APIKeysForm, UserLoginForm, UserRegisterForm
from .models import APIKeys


def register_view(request):
    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Compte créé avec succès, vous pouvez vous connecter.")
            return redirect("accounts:login")
    else:
        form = UserRegisterForm()
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("dashboard:home")
    else:
        form = UserLoginForm(request)
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("accounts:login")


@login_required
def api_keys_config_view(request):
    try:
        instance = APIKeys.objects.filter(user=request.user).first()
    except APIKeys.DoesNotExist:
        instance = None

    if request.method == "POST":
        form = APIKeysForm(request.POST, instance=instance)
        if form.is_valid():
            api_keys = form.save(commit=False)
            api_keys.user = request.user
            api_keys.save()
            messages.success(request, "Clés API mises à jour avec succès.")
            return redirect(reverse("accounts:api_config"))
    else:
        form = APIKeysForm(instance=instance)

    return render(request, "accounts/api_config.html", {"form": form})


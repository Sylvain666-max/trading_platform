from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm

from .models import APIKeys, User


class UserRegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "timezone")


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label="Nom d'utilisateur")


class APIKeysForm(forms.ModelForm):
    class Meta:
        model = APIKeys
        fields = ("platform", "public_key", "secret_key", "account_id", "mode", "is_active")


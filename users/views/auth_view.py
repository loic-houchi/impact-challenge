# users/views/auth_view.py

from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.views.generic import CreateView

from users.forms import LoginForm, RegisterForm


class UserLoginView(LoginView):
    template_name = "home/auth/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class RegisterView(CreateView):
    template_name = "home/auth/register.html"
    form_class = RegisterForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("core:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return redirect("core:dashboard")

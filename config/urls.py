from django.contrib import admin
from django.urls import path, include
from finance import views as finance_views

urlpatterns = [
    path("admin/", admin.site.urls),

    path("accounts/signup/", finance_views.SignUpView.as_view(), name="signup"),
    path("accounts/login/", finance_views.CustomLoginView.as_view(), name="login"),
    path("accounts/", include("django.contrib.auth.urls")),

    path("", include("finance.urls")),
]

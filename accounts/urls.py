from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('', views.home, name = 'home'),
    path('logout/', views.logout_view, name = 'logout_user'),
    path('login/', views.login_view, name ='login'),
]
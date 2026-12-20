from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from accounts.services import logout






def home(request):
    return render(request, 'accounts/home.html')

@login_required
@require_POST
def logout_view(request):

    
    success = logout.logout_user(request)
    if success:
        return redirect('login')
    else:
        messages.error(
            request, "فشل تسجيل الخروج, أعد المحاولة"
        )
        return redirect(request.META.get("HTTP_REFERER", "home"))


# def login(request):
#     return render(request, 'accounts/login.html')
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from accounts.services import login, logout


#اضافه
ERROR_MESSAGES = {
    "missing_fields": "يرجى إدخال اسم المستخدم أو البريد الإلكتروني وكلمة المرور.",
    "invalid_credentials": "بيانات الدخول غير صحيحة.",
    "pending": "الحساب قيد الانتظار. يرجى تأكيد بريدك الإلكتروني أولاً.",
    "banned": "تم حظر هذا الحساب. يرجى التواصل مع الدعم الفني.",
    "inactive": "هذا الحساب معطّل حالياً.",
}


def home(request):
    return render(request, 'accounts/home.html')

# اضافه للتحقق 
def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:home')

    identifier = ""
    if request.method == "POST":
        identifier = request.POST.get("identifier", "")
        password = request.POST.get("password", "")

        result = login.login_user(request, identifier=identifier, password=password)
        if result["success"]:
            return redirect('accounts:home')

        error_msg = ERROR_MESSAGES.get(result["reason"], "فشل تسجيل الدخول.")
        messages.error(request, error_msg)

    return render(request, 'accounts/login.html', {"identifier": identifier})

@login_required
@require_POST
def logout_view(request):

    
    success = logout.logout_user(request)
    if success:
        return redirect('accounts:login')
    else:
        messages.error(
            request, "فشل تسجيل الخروج, أعد المحاولة"
        )
        return redirect(request.META.get("HTTP_REFERER")or  "accounts:home")


# def login(request):
#     return render(request, 'accounts/login.html')
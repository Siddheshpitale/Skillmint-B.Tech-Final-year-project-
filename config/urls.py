from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render, redirect


def home_view(request):
    if request.user.is_authenticated:
        if request.user.is_admin() or request.user.is_staff:
            return redirect('accounts:admin_dashboard')
        return redirect('student_dashboard')
    return render(request, 'home.html')


urlpatterns = [
    path('', home_view, name='home'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('skillmint-admin/', include('exams.urls')),  # ← All admin pages
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
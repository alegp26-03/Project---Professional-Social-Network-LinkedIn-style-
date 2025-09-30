# job_finding/urls.py

from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views # Import Django's built-in auth views
from mainapp.forms import MyAuthenticationForm # NEW: Import your custom form
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('mainapp.urls')), # Your app's URLs

    # NEW: Explicit LoginView path
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        authentication_form=MyAuthenticationForm # Use your custom form here
    ), name='login'),

    # Keep these if you want other auth views but they should be after your custom login
    path('accounts/', include('django.contrib.auth.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
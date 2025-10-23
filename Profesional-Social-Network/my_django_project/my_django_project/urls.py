from django.contrib import admin
from django.urls import include, path
from django.shortcuts import redirect

def redirect_to_polls(request):
    return redirect('polls:index')  # Corrected redirect target

urlpatterns = [
    path("polls/", include("polls.urls")),
    path("admin/", admin.site.urls),
    path("", redirect_to_polls),
]
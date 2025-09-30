# job_finding/mainapp/decorators.py

from django.shortcuts import redirect
from django.contrib.auth.decorators import user_passes_test
from .models import UserProfile # Import UserProfile

def is_company(user):
    """
    Check if the user is authenticated and their profile indicates they are a 'company'.
    """
    return user.is_authenticated and hasattr(user, 'profile') and user.profile.user_type == 'company'

def is_job_seeker(user):
    """
    Check if the user is authenticated and their profile indicates they are a 'job_seeker'.
    """
    return user.is_authenticated and hasattr(user, 'profile') and user.profile.user_type == 'job_seeker'

def company_required(function=None, redirect_field_name='next', login_url='login'):
    """
    Decorator for views that checks that the user is logged in AND is a company,
    redirecting to the login page if necessary.
    """
    actual_decorator = user_passes_test(
        is_company,
        login_url=login_url,
        redirect_field_name=redirect_field_name
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

def job_seeker_required(function=None, redirect_field_name='next', login_url='login'):
    """
    Decorator for views that checks that the user is logged in AND is a job seeker,
    redirecting to the login page if necessary.
    """
    actual_decorator = user_passes_test(
        is_job_seeker,
        login_url=login_url,
        redirect_field_name=redirect_field_name
    )
    if function:
        return actual_decorator(function)
    return actual_decorator
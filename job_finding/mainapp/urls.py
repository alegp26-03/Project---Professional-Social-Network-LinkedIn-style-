# job_finding/mainapp/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('jobs/', views.job_offer_list, name='job_list'),
    path('jobs/create/', views.create_job_offer, name='create_job_offer'),

    path('jobs/<int:offer_id>/', views.job_offer_detail, name='job_detail'),
    path('jobs/<int:offer_id>/define-fields/', views.define_response_fields, name='define_response_fields'),
    path('jobs/<int:offer_id>/apply/', views.apply_for_job, name='apply_for_job'),

    # NEW: Job Seeker Initiated Conversation (linked to Job Offer)
    path('jobs/<int:offer_id>/start-conversation/', views.start_job_offer_conversation,
         name='start_job_offer_conversation'),

    # User Authentication URLs
    path('register/job-seeker/', views.job_seeker_register, name='job_seeker_register'),
    path('register/company/', views.company_register, name='company_register'),

    # Company Dashboard URLs
    path('company/dashboard/', views.company_dashboard, name='company_dashboard'),

    # NEW: Company Job Offers Management URL
    path('company/jobs/', views.company_job_offers_list, name='company_job_offers_list'),

    path('jobs/<int:offer_id>/applications/', views.view_applications, name='view_applications'),
    # This might be obsolete if 'company_applications_dashboard' is used instead
    path('applications/<int:application_id>/update-status/', views.update_application_status,
         name='update_application_status'),
    path('jobs/<int:offer_id>/edit/', views.edit_job_offer, name='edit_job_offer'),
    path('jobs/<int:offer_id>/toggle-status/', views.toggle_job_offer_status, name='toggle_job_offer_status'),

    # URL for editing company profile
    path('company/edit-profile/', views.edit_company_profile, name='edit_company_profile'),

    # Job Seeker Profile & Management URLs
    path('my-profile/', views.job_seeker_profile, name='job_seeker_profile'),
    path('my-profile/edit/', views.edit_job_seeker_profile, name='edit_job_seeker_profile'),
    path('my-profile/alerts/', views.manage_job_alerts, name='manage_job_alerts'),
    path('jobs/<int:offer_id>/toggle-save/', views.toggle_save_job, name='toggle_save_job'),

    # Direct Messaging URLs
    path('messages/', views.conversation_list, name='conversation_list'),
    path('messages/<int:conversation_id>/', views.conversation_detail, name='conversation_detail'),
    path('messages/<int:conversation_id>/archive/', views.archive_conversation, name='archive_conversation'),

    # Company Profile Toggle
    path('company/toggle-public/', views.toggle_company_public_status, name='toggle_company_public_status'),
    path('company/applications/', views.company_applications_dashboard, name='company_applications_dashboard'),
    path('company/applications/<int:application_id>/', views.company_application_detail,
         name='company_application_detail'),
    path('company/search-job-seekers/', views.company_job_seeker_search, name='company_job_seeker_search'),

    # Company Job Seeker Search
    path('company/search-job-seekers/', views.company_job_seeker_search, name='company_job_seeker_search'),

    # NEW: Start Conversation with Job Seeker (linked from company_job_seeker_search)
    path('company/start-conversation/<int:job_seeker_id>/', views.start_conversation, name='start_job_seeker_conversation'),


    # Public Company Profile URL
    path('company/<int:company_id>/', views.company_public_profile, name='company_public_profile'),
]

# job_finding/mainapp/views.py

from django.shortcuts import render, get_object_or_404, redirect
from django import forms
from django.db.models import Q
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .decorators import company_required, job_seeker_required
from .models import JobOffer, Company, ResponseField, JobSeeker, Application, UserProfile, User, SavedJob, JobAlert, \
    ApplicationHistory, Message, Conversation

from .forms import (
    JobOfferForm, ResponseFieldForm, JobSeekerForm,
    JobSeekerRegistrationForm, CompanyRegistrationForm,
    COMMON_INPUT_CLASSES, COMMON_CHECKBOX_CLASSES,
    MyAuthenticationForm, JobAlertForm, ApplicationUpdateForm, MessageForm,
    ConversationFilterForm,
    ConversationSubjectForm,
    CompanyForm, JobSeekerSearchForm
)

import datetime
from django.utils import timezone

import json
from django.core.files.base import ContentFile

from django.db.models import F


def home(request):
    """
    Renders the homepage of the application.
    """
    return render(request, 'mainapp/home.html', {})


def job_offer_list(request):
    """
    Displays a list of all active job offers with search and filtering capabilities, paginated.
    Filters by: keyword (title, description), industry, and position.
    """
    offers = JobOffer.objects.filter(is_active=True)
    query = request.GET.get('q')
    industry_filter = request.GET.get('industry')
    position_filter = request.GET.get('position')

    if query:
        offers = offers.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if industry_filter:
        offers = offers.filter(industry=industry_filter)
    if position_filter:
        offers = offers.filter(position=position_filter)

    offers = offers.order_by('-published_date')

    # NEW: Pagination Logic
    paginator = Paginator(offers, 9)  # Show 9 job offers per page
    page_number = request.GET.get('page')
    try:
        paginated_offers = paginator.page(page_number)
    except PageNotAnInteger:
        # If page is not an integer, deliver first page.
        paginated_offers = paginator.page(1)
    except EmptyPage:
        # If page is out of range (e.g. 9999), deliver last page of results.
        paginated_offers = paginator.page(paginator.num_pages)

    available_industries = JobOffer.objects.values_list('industry', flat=True).distinct().order_by('industry')
    available_positions = JobOffer.objects.values_list('position', flat=True).distinct().order_by('position')

    context = {
        'job_offers': paginated_offers, # Pass the paginated object, not the full queryset
        'title': 'All Job Offers',
        'query': query,
        'industry_filter': industry_filter,
        'position_filter': position_filter,
        'available_industries': available_industries,
        'available_positions': available_positions,
    }
    return render(request, 'mainapp/job_offer_list.html', context)


@login_required
def job_offer_detail(request, offer_id):
    """
    Displays details of a job offer.
    Allows job seekers to apply and save job offers.
    NEW: Allows job seekers to start a conversation with the company.
    """
    job_offer = get_object_or_404(JobOffer, pk=offer_id)

    # Check if the job seeker has already applied
    has_applied = False
    if request.user.is_authenticated and hasattr(request.user.profile, 'job_seeker_profile'):
        has_applied = Application.objects.filter(
            job_offer=job_offer,
            job_seeker=request.user.profile.job_seeker_profile
        ).exists()

    # Check if the job offer is saved by the current job seeker
    is_saved = False
    if request.user.is_authenticated and request.user.profile.user_type == 'job_seeker':
        is_saved = SavedJob.objects.filter(
            job_seeker=request.user.profile.job_seeker_profile,
            job_offer=job_offer
        ).exists()

    # Determine if the current user is a job seeker for chat button logic
    is_job_seeker = request.user.is_authenticated and request.user.profile.user_type == 'job_seeker'

    context = {
        'job_offer': job_offer,
        'title': job_offer.title,
        'has_applied': has_applied,
        'is_saved': is_saved,
        'is_job_seeker': is_job_seeker,  # <--- ADD THIS LINE
        'subject_form': ConversationSubjectForm()  # <--- ADD THIS LINE
    }
    return render(request, 'mainapp/job_offer_detail.html', context)


@login_required
@company_required
def post_job_offer(request):
    # Check for company profile as a safeguard, though decorator should handle primary redirection
    if not hasattr(request.user, 'profile') or not hasattr(request.user.profile, 'company_profile'):
        messages.warning(request, "Your account is not linked to a company profile.")  # NEW: Warning message
        return redirect('home')  # Redirect if profile setup is incomplete

    company_profile = request.user.profile.company_profile

    if request.method == 'POST':
        form = JobOfferForm(request.POST, user=request.user)
        if form.is_valid():
            job_offer = form.save(commit=False)
            job_offer.company = company_profile  # Assign the logged-in company
            job_offer.save()
            messages.success(request, f'Job offer "{job_offer.title}" posted successfully!')  # NEW: Success message
            return redirect('job_detail', offer_id=job_offer.pk)
        else:
            messages.error(request, 'Please correct the errors in the form.')  # NEW: Error message for invalid form
    else:
        form = JobOfferForm(user=request.user)

    context = {
        'form': form,
        'title': 'Post a New Job Offer'
    }
    return render(request, 'mainapp/post_job_offer.html', context)


@login_required  # Requires any user to be logged in
@company_required  # Requires the logged-in user to be a company
def define_response_fields(request, offer_id):
    """
    Allows a company to define custom response fields for a specific job offer.
    Also displays existing fields for that offer.
    Ensures the logged-in company owns the job offer.
    """
    job_offer = get_object_or_404(JobOffer, pk=offer_id)

    # Security check: Ensure the logged-in user is associated with the company that owns this job offer
    if not hasattr(request.user, 'profile') or not hasattr(request.user.profile,
                                                           'company_profile') or job_offer.company != request.user.profile.company_profile:
        messages.warning(request,
                         "You don't have permission to define fields for this job offer.")  # NEW: Warning message
        return redirect('company_dashboard')  # Redirect back to their dashboard, or to a permission denied page

    existing_fields = job_offer.response_fields.all().order_by('order')

    if request.method == 'POST':
        form = ResponseFieldForm(request.POST)
        if form.is_valid():
            response_field = form.save(commit=False)
            response_field.job_offer = job_offer  # Assign the current job offer to the new field
            response_field.save()
            messages.success(request,
                             f'Response field "{response_field.field_name}" added successfully!')  # NEW: Success message
            # Redirect to the same page to show the newly added field
            return redirect('define_response_fields', offer_id=offer_id)
        else:
            messages.error(request, 'Please correct the errors in the form.')  # NEW: Error message
    else:
        form = ResponseFieldForm()

    context = {
        'job_offer': job_offer,
        'form': form,
        'existing_fields': existing_fields,
        'title': f'Define Application Fields for "{job_offer.title}"'
    }
    return render(request, 'mainapp/define_response_fields.html', context)


@login_required
@job_seeker_required
def apply_for_job(request, offer_id):
    job_offer = get_object_or_404(JobOffer, pk=offer_id)
    job_seeker = request.user.profile.job_seeker_profile

    # Check if the job seeker has already applied to this job
    existing_application = Application.objects.filter(
        job_offer=job_offer,
        job_seeker=job_seeker
    ).first()

    # Handle POST request for application submission
    if request.method == 'POST':
        # Determine if it's an "Easy Apply" submission
        is_easy_apply = 'easy_apply' in request.POST

        # If an application already exists and it's an Easy Apply, redirect
        if existing_application and is_easy_apply:
            messages.info(request, f"You have already applied for '{job_offer.title}'. You can view/update your existing application.")
            return redirect('job_detail', offer_id=offer_id) # Or redirect to application detail

        # Prepare initial data for custom response fields if they exist
        response_fields = ResponseField.objects.filter(job_offer=job_offer).order_by('order')
        form_fields = {}
        for field in response_fields:
            if field.field_type == 'text':
                form_fields[field.field_name] = forms.CharField(label=field.label, required=field.is_required,
                                                               widget=forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES}))
            elif field.field_type == 'textarea':
                form_fields[field.field_name] = forms.CharField(label=field.label, required=field.is_required,
                                                               widget=forms.Textarea(attrs={'class': COMMON_INPUT_CLASSES + ' h-24'}))
            elif field.field_type == 'email':
                form_fields[field.field_name] = forms.EmailField(label=field.label, required=field.is_required,
                                                                widget=forms.EmailInput(attrs={'class': COMMON_INPUT_CLASSES}))
            # Add more field types as needed (e.g., number, date, file)
        DynamicApplicationForm = type('DynamicApplicationForm', (forms.Form,), form_fields)

        # Process form submission for custom response fields or Easy Apply
        form = DynamicApplicationForm(request.POST)

        if form.is_valid() or is_easy_apply: # Form is valid OR it's an easy apply (no dynamic form validation needed)
            # If it's an Easy Apply, collect profile snapshot
            if is_easy_apply:
                # Collect basic job seeker profile data for snapshot
                profile_data_snapshot = {
                    'first_name': job_seeker.first_name,
                    'last_name': job_seeker.last_name,
                    'contact_email': job_seeker.contact_email,
                    'phone_number': job_seeker.phone_number,
                    'address': job_seeker.address,
                    'city': job_seeker.city,
                    'country': job_seeker.country,
                    'experience': job_seeker.experience,
                    'education': job_seeker.education,
                    'skills': job_seeker.skills,
                    'linkedin_profile': job_seeker.linkedin_profile, # Include new fields
                    'other_resume_link': job_seeker.other_resume_link, # Include new fields
                    # Add any other relevant fields you want to snapshot
                }
                # Serialize to JSON (JSONField automatically handles this for saving, but useful for debugging)
                # For older Django with TextField: json.dumps(profile_data_snapshot)

                # Create a new application instance or update existing
                if existing_application:
                    application = existing_application
                    application.status = 'pending' # Reset status if re-applying or updating via easy apply
                    messages.info(request, f"Your application for '{job_offer.title}' has been updated via Easy Apply.")
                else:
                    application = Application(job_offer=job_offer, job_seeker=job_seeker)
                    messages.success(request, f"Successfully applied for '{job_offer.title}' via Easy Apply!")

                # Save the profile snapshot
                application.profile_snapshot_at_application = profile_data_snapshot

                # Save a copy of the resume file
                if job_seeker.resume:
                    # Ensure the job seeker's resume exists before attempting to copy
                    try:
                        # Open the source resume file in binary read mode
                        job_seeker.resume.open('rb')
                        # Create a ContentFile from the resume content
                        content = ContentFile(job_seeker.resume.read())
                        # Assign the ContentFile to the application's resume_file_at_application field
                        application.resume_file_at_application.save(job_seeker.resume.name, content, save=False)
                        job_seeker.resume.close() # Close the source file
                    except Exception as e:
                        print(f"Error copying resume file for Easy Apply: {e}")
                        messages.warning(request, "Could not attach your current resume. Please ensure it's uploaded.")
                        application.resume_file_at_application = None # Set to None if copy fails
                else:
                    application.resume_file_at_application = None # No resume to copy

                application.response_data = {} # Clear custom response data for easy apply if needed
                application.save()
                ApplicationHistory.objects.create(application=application, new_status=application.status, changed_by=request.user)


            # If it's a regular application form submission
            else:
                response_data = form.cleaned_data
                if existing_application:
                    application = existing_application
                    application.status = 'pending' # Reset status on new submission
                    messages.info(request, f"Your application for '{job_offer.title}' has been updated.")
                else:
                    application = Application(job_offer=job_offer, job_seeker=job_seeker)
                    messages.success(request, f"Successfully applied for '{job_offer.title}'!")

                application.response_data = response_data
                application.resume_file_at_application = None # Clear if not easy apply (or keep existing if desired)
                application.profile_snapshot_at_application = {} # Clear if not easy apply (or keep existing if desired)
                application.save()
                ApplicationHistory.objects.create(application=application, new_status=application.status, changed_by=request.user)

            return redirect('job_detail', offer_id=offer_id)
        else:
            messages.error(request, 'Please correct the errors in the application form.')

    # Handle GET request or invalid POST
    else:
        DynamicApplicationForm = type('DynamicApplicationForm', (forms.Form,), {}) # Default empty form
        response_fields = ResponseField.objects.filter(job_offer=job_offer).order_by('order')

        if response_fields.exists():
            form_fields = {}
            for field in response_fields:
                if field.field_type == 'text':
                    form_fields[field.field_name] = forms.CharField(label=field.label, required=field.is_required,
                                                                   widget=forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES}))
                elif field.field_type == 'textarea':
                    form_fields[field.field_name] = forms.CharField(label=field.label, required=field.is_required,
                                                                   widget=forms.Textarea(attrs={'class': COMMON_INPUT_CLASSES + ' h-24'}))
                elif field.field_type == 'email':
                    form_fields[field.field_name] = forms.EmailField(label=field.label, required=field.is_required,
                                                                    widget=forms.EmailInput(attrs={'class': COMMON_INPUT_CLASSES}))
            DynamicApplicationForm = type('DynamicApplicationForm', (forms.Form,), form_fields)
            form = DynamicApplicationForm(initial=existing_application.response_data if existing_application else None)
        else:
            # If no custom fields, we might still want to display a form to confirm application,
            # or just directly apply if it's an "Easy Apply" context.
            # For now, we'll keep it so a form is always presented unless it's a direct Easy Apply button action.
            form = DynamicApplicationForm() # Empty form if no custom fields

    context = {
        'job_offer': job_offer,
        'form': form,
        'existing_application': existing_application,
        'title': f'Apply for {job_offer.title}'
    }
    return render(request, 'mainapp/apply_for_job.html', context)


def job_seeker_register(request):
    if request.method == 'POST':
        form = JobSeekerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Automatically log in the user after registration
            messages.success(request, 'Account created successfully! Welcome to Job Finder.')  # NEW: Success message
            return redirect('home')  # Redirect to home page after successful registration
        else:
            messages.error(request, 'Please correct the errors in the registration form.')  # NEW: Error message
    else:
        form = JobSeekerRegistrationForm()

    context = {
        'form': form,
        'title': 'Register as a Job Seeker'
    }
    return render(request, 'mainapp/register.html', context)


def company_register(request):
    if request.method == 'POST':
        form = CompanyRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Automatically log in the user after registration
            messages.success(request,
                             f'Company account for "{user.username}" created successfully! You can now post jobs.')  # NEW: Success message
            return redirect('home')  # Redirect to home page after successful registration
        else:
            messages.error(request, 'Please correct the errors in the registration form.')  # NEW: Error message
    else:
        form = CompanyRegistrationForm()

    context = {
        'form': form,
        'title': 'Register as a Company'
    }
    return render(request, 'mainapp/register.html', context)


@login_required
@company_required
def company_dashboard(request):
    """
    Displays a dashboard for companies, listing their posted job offers.
    """
    # Get the Company object linked to the logged-in user's profile
    company = request.user.profile.company_profile

    # Fetch job offers posted by this specific company
    # We also want to display inactive offers here for management purposes.
    posted_job_offers = JobOffer.objects.filter(company=company).order_by('-published_date')

    context = {
        'company': company,
        'posted_job_offers': posted_job_offers,
        'title': f'{company.name} Dashboard'
    }
    return render(request, 'mainapp/company_dashboard.html', context)


@login_required
@company_required
def company_job_offers_list(request):
    """
    Displays a list of all job offers posted by the logged-in company,
    with filtering, sorting, and pagination options.
    """
    company_profile = request.user.profile.company_profile
    job_offers_queryset = JobOffer.objects.filter(company=company_profile)

    # --- Filtering ---
    # Filter by search query (title, description)
    search_query = request.GET.get('q')
    if search_query:
        job_offers_queryset = job_offers_queryset.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )

    # Filter by industry
    industry_filter = request.GET.get('industry')
    if industry_filter:
        job_offers_queryset = job_offers_queryset.filter(industry=industry_filter)

    # Filter by position
    position_filter = request.GET.get('position')
    if position_filter:
        job_offers_queryset = job_offers_queryset.filter(position=position_filter)

    # Filter by status (active/inactive)
    status_filter = request.GET.get('status')
    if status_filter:
        if status_filter == 'active':
            job_offers_queryset = job_offers_queryset.filter(is_active=True)
        elif status_filter == 'inactive':
            job_offers_queryset = job_offers_queryset.filter(is_active=False)

    # Filter by date range (published date)
    start_date_filter = request.GET.get('start_date')
    end_date_filter = request.GET.get('end_date')
    if start_date_filter:
        try:
            start_date_obj = datetime.datetime.strptime(start_date_filter, '%Y-%m-%d').date()
            job_offers_queryset = job_offers_queryset.filter(published_date__gte=start_date_obj)
        except ValueError:
            messages.error(request, "Invalid start date format. Please use YYYY-MM-DD.")
    if end_date_filter:
        try:
            end_date_obj = datetime.datetime.strptime(end_date_filter, '%Y-%m-%d').date()
            # To include the entire end day, add one day to the end date
            job_offers_queryset = job_offers_queryset.filter(published_date__lt=end_date_obj + datetime.timedelta(days=1))
        except ValueError:
            messages.error(request, "Invalid end date format. Please use YYYY-MM-DD.")


    # --- Sorting ---
    sort_by = request.GET.get('sort_by', '-published_date') # Default to newest first
    # Allowed sorting options to prevent arbitrary field lookups
    allowed_sort_fields = ['title', '-title', 'published_date', '-published_date', 'industry', '-industry', 'position', '-position']
    if sort_by in allowed_sort_fields:
        job_offers_queryset = job_offers_queryset.order_by(sort_by)
    else:
        # Fallback to default if an invalid sort_by value is provided
        job_offers_queryset = job_offers_queryset.order_by('-published_date')


    # --- Pagination ---
    paginator = Paginator(job_offers_queryset, 10)  # Show 10 job offers per page
    page_number = request.GET.get('page')
    try:
        paginated_job_offers = paginator.page(page_number)
    except PageNotAnInteger:
        paginated_job_offers = paginator.page(1)
    except EmptyPage:
        paginated_job_offers = paginator.page(paginator.num_pages)

    # Get distinct values for filter options
    available_industries = JobOffer.objects.filter(company=company_profile).values_list('industry', flat=True).distinct().order_by('industry')
    available_positions = JobOffer.objects.filter(company=company_profile).values_list('position', flat=True).distinct().order_by('position')

    context = {
        'job_offers': paginated_job_offers,
        'title': f'{company_profile.name} - Manage Job Offers',
        'search_query': search_query,
        'industry_filter': industry_filter,
        'position_filter': position_filter,
        'status_filter': status_filter,
        'start_date_filter': start_date_filter,
        'end_date_filter': end_date_filter,
        'sort_by': sort_by,
        'available_industries': available_industries,
        'available_positions': available_positions,
        'status_choices': [('active', 'Active'), ('inactive', 'Inactive')], # For status filter dropdown
        'sort_options': [
            ('-published_date', 'Newest First'),
            ('published_date', 'Oldest First'),
            ('title', 'Title (A-Z)'),
            ('-title', 'Title (Z-A)'),
            ('industry', 'Industry (A-Z)'),
            ('-industry', 'Industry (Z-A)'),
            ('position', 'Position (A-Z)'),
            ('-position', 'Position (Z-A)'),
        ]
    }
    return render(request, 'mainapp/company_job_offers_list.html', context)


@login_required
@company_required
def view_applications(request, offer_id):
    """
    Displays applications submitted for a specific job offer.
    Allows companies to filter applications by status and date range,
    and update application status, notes, AND initiate conversations.
    Ensures the logged-in company owns the job offer.
    """
    job_offer = get_object_or_404(JobOffer, pk=offer_id)

    if not hasattr(request.user, 'profile') or not hasattr(request.user.profile,
                                                           'company_profile') or job_offer.company != request.user.profile.company_profile:
        messages.warning(request, "You don't have permission to view applications for this job offer.")
        return redirect('company_dashboard')

    applications_queryset = Application.objects.filter(job_offer=job_offer).order_by('-application_date')

    # Filtering Logic (existing)
    status_filter = request.GET.get('status')
    start_date_filter = request.GET.get('start_date')
    end_date_filter = request.GET.get('end_date')

    if status_filter:
        applications_queryset = applications_queryset.filter(status=status_filter)
    if start_date_filter:
        applications_queryset = applications_queryset.filter(application_date__gte=start_date_filter)
    if end_date_filter:
        end_date_obj = datetime.datetime.strptime(end_date_filter, '%Y-%m-%d').date()
        applications_queryset = applications_queryset.filter(application_date__lt=end_date_obj + datetime.timedelta(days=1))

    # Handle POST request for updating application status/notes OR initiating conversation
    if request.method == 'POST':
        application_id = request.POST.get('application_id')
        action = request.POST.get('action')

        # --- NEW PRINT STATEMENTS FOR DEBUGGING ---
        print(f"DEBUG: Entering POST request in view_applications.")
        print(f"DEBUG: Received application_id: '{application_id}' (Type: {type(application_id)})")
        print(f"DEBUG: Received action: '{action}'")
        print(f"DEBUG: Job Offer ID from URL: '{offer_id}' (Type: {type(offer_id)})")
        print(f"DEBUG: Job Offer object retrieved: {job_offer.id} - {job_offer.title}")
        # --- END NEW PRINT STATEMENTS ---

        if application_id:
            try:
                # The error happens here, so let's log just before it
                print(f"DEBUG: Attempting to get Application with pk={application_id} and job_offer={job_offer.id}")
                application_to_process = get_object_or_404(Application, pk=application_id, job_offer=job_offer)
                print(f"DEBUG: Successfully retrieved application: {application_to_process.id}")

                if action == 'update_application':
                    # ... (existing update_application logic) ...
                    update_form = ApplicationUpdateForm(request.POST, instance=application_to_process)
                    if update_form.is_valid():
                        old_status = application_to_process.status
                        updated_application = update_form.save()

                        if updated_application.status != old_status:
                            ApplicationHistory.objects.create(
                                application=updated_application,
                                old_status=old_status,
                                new_status=updated_application.status,
                                changed_by=request.user
                            )
                            messages.success(request, f'Application status for {updated_application.job_seeker.first_name} {updated_application.job_seeker.last_name} updated to "{updated_application.get_status_display()}".')
                        else:
                            messages.success(request, f'Notes for {updated_application.job_seeker.first_name} {updated_application.job_seeker.last_name} updated successfully.')
                    else:
                        messages.error(request, 'Please correct the errors in the application update form.')

                elif action == 'start_conversation':
                    job_seeker_user = application_to_process.job_seeker.user_profile.user
                    company_user = request.user

                    subject_form = ConversationSubjectForm(request.POST)
                    if subject_form.is_valid():
                        new_subject = subject_form.cleaned_data.get('subject')

                        Conversation.objects.filter(
                            company_user=company_user,
                            job_seeker_user=job_seeker_user,
                            is_active=True
                        ).update(is_active=False)

                        conversation = Conversation.objects.create(
                            company_user=company_user,
                            job_seeker_user=job_seeker_user,
                            subject=new_subject,
                            job_offer=job_offer,
                            is_active=True,
                            last_message_at=timezone.now()
                        )

                        messages.success(request, f'New conversation started with {job_seeker_user.first_name or job_seeker_user.username}!')
                        return redirect('conversation_detail', conversation_id=conversation.id)
                    else:
                        messages.error(request, 'Please provide a valid subject for the new conversation.')
            except Exception as e:
                # Catch any exception during object retrieval and log it
                print(f"DEBUG: Exception during application retrieval: {e}")
                messages.error(request, f"An error occurred: Could not find the application. Please try again. ({e})")
                # Redirect back to the applications page to show the error
                current_filters = request.GET.urlencode()
                return redirect(f"{request.path}?{current_filters}")
        else:
            messages.error(request, 'No application ID provided for action.')

        if action == 'update_application': # This redirect applies only if it was an update action
            current_filters = request.GET.urlencode()
            return redirect(f"{request.path}?{current_filters}")
        # If action was start_conversation, we already redirected or showed an error with redirect.

    # Initialize forms for each application for GET requests or invalid POST
    applications_with_forms = []
    for app in applications_queryset:
        app.update_form = ApplicationUpdateForm(instance=app)
        applications_with_forms.append(app)

    subject_form_for_modal = ConversationSubjectForm()

    context = {
        'job_offer': job_offer,
        'applications': applications_with_forms,
        'title': f'Applications for "{job_offer.title}"',
        'status_choices': Application.STATUS_CHOICES,
        'status_filter': status_filter,
        'start_date_filter': start_date_filter,
        'end_date_filter': end_date_filter,
        'subject_form': subject_form_for_modal,
    }
    return render(request, 'mainapp/view_applications.html', context)


@login_required
@job_seeker_required
def job_seeker_profile(request):
    """
    Displays the dashboard/profile for job seekers, listing their submitted applications
    (with history), saved job offers, profile completeness meter, and ADVANCED Job Recommendations.
    """
    job_seeker = request.user.profile.job_seeker_profile

    # Fetch submitted applications
    submitted_applications = Application.objects.filter(job_seeker=job_seeker)\
                                .select_related('job_offer', 'job_offer__company')\
                                .prefetch_related('history')\
                                .order_by('-application_date')

    # Fetch saved job offers
    saved_job_offers = SavedJob.objects.filter(job_seeker=job_seeker).order_by('-saved_date')

    # Profile Completeness Calculation
    profile_fields_to_check = [
        job_seeker.first_name, job_seeker.last_name, job_seeker.contact_email,
        job_seeker.phone_number, job_seeker.address, job_seeker.city,
        job_seeker.country, job_seeker.experience, job_seeker.education,
        job_seeker.skills, job_seeker.resume, job_seeker.linkedin_profile,
        job_seeker.other_resume_link,
    ]
    completed_fields = 0
    for field_value in profile_fields_to_check:
        if field_value and str(field_value).strip() != '':
            completed_fields += 1
    total_fields = len(profile_fields_to_check)
    profile_completeness_percentage = int((completed_fields / total_fields) * 100) if total_fields > 0 else 0

    # Profile Suggestions
    profile_suggestions = []
    if not job_seeker.first_name: profile_suggestions.append('Add your first name.')
    if not job_seeker.last_name: profile_suggestions.append('Add your last name.')
    if not job_seeker.contact_email: profile_suggestions.append('Add your contact email.')
    if not job_seeker.phone_number: profile_suggestions.append('Add your phone number.')
    if not job_seeker.address: profile_suggestions.append('Add your address.')
    if not job_seeker.city: profile_suggestions.append('Add your city.')
    if not job_seeker.country: profile_suggestions.append('Add your country.')
    if not job_seeker.experience: profile_suggestions.append('Add your work experience.')
    if not job_seeker.education: profile_suggestions.append('Add your education details.')
    if not job_seeker.skills: profile_suggestions.append('Add your skills.')
    if not job_seeker.resume: profile_suggestions.append('Upload your resume/CV file.')
    if not job_seeker.linkedin_profile: profile_suggestions.append('Add your LinkedIn Profile URL.')
    if not job_seeker.other_resume_link: profile_suggestions.append('Add another online resume/portfolio link.')

    # --- ADVANCED JOB RECOMMENDATION LOGIC ---
    # Start with all active job offers
    recommended_jobs = JobOffer.objects.filter(is_active=True)

    # Exclude jobs the seeker has already applied to or saved
    applied_offer_ids = submitted_applications.values_list('job_offer__id', flat=True)
    saved_offer_ids = saved_job_offers.values_list('job_offer__id', flat=True)
    excluded_offer_ids = list(applied_offer_ids) + list(saved_offer_ids)
    recommended_jobs = recommended_jobs.exclude(id__in=excluded_offer_ids)

    # Build a comprehensive set of keywords from job seeker's profile and alerts
    seeker_keywords = set()

    # 1. From Job Seeker's Skills, Experience, and Education
    if job_seeker.skills:
        seeker_keywords.update(kw.strip().lower() for kw in job_seeker.skills.split(',') if kw.strip())
    if job_seeker.experience:
        seeker_keywords.update(job_seeker.experience.lower().split()) # Simple split for now
    if job_seeker.education:
        seeker_keywords.update(job_seeker.education.lower().split()) # Simple split for now

    # 2. From Active Job Alerts
    active_alerts = JobAlert.objects.filter(job_seeker=job_seeker, is_active=True)
    alert_industries = set()
    alert_positions = set()

    for alert in active_alerts:
        if alert.keywords:
            seeker_keywords.update(kw.strip().lower() for kw in alert.keywords.split(',') if kw.strip())
        if alert.industry:
            alert_industries.add(alert.industry.lower())
        if alert.position:
            alert_positions.add(alert.position.lower())

    # Build Q objects for filtering
    recommendation_filters = Q()

    if seeker_keywords:
        keyword_q = Q()
        for kw in list(seeker_keywords): # Convert set to list for iteration
            keyword_q |= Q(title__icontains=kw) | Q(description__icontains=kw)
        recommendation_filters |= keyword_q

    if alert_industries:
        industry_q = Q()
        for industry in alert_industries:
            industry_q |= Q(industry__iexact=industry)
        recommendation_filters |= industry_q

    if alert_positions:
        position_q = Q()
        for position in alert_positions:
            position_q |= Q(position__iexact=position)
        recommendation_filters |= position_q

    if recommendation_filters:
        recommended_jobs = recommended_jobs.filter(recommendation_filters).distinct()
    else:
        # Fallback if no keywords, industries, or positions are defined in profile/alerts
        # Just show recent active jobs not yet applied to or saved
        recommended_jobs = recommended_jobs.order_by('-published_date')

    # Limit the number of recommendations
    recommended_jobs = recommended_jobs[:10] # Show top 10 recommendations

    context = {
        'job_seeker': job_seeker,
        'submitted_applications': submitted_applications,
        'saved_job_offers': saved_job_offers,
        'profile_completeness_percentage': profile_completeness_percentage,
        'profile_suggestions': profile_suggestions,
        'recommended_jobs': recommended_jobs, # This will now be the advanced recommendations
        'title': f'{job_seeker.first_name} {job_seeker.last_name}\'s Profile'
    }
    return render(request, 'mainapp/job_seeker_profile.html', context)


@login_required
@company_required
def update_application_status(request, application_id):
    """
    Allows a company to update the status of a specific application.
    Requires POST request and ownership verification.
    """
    if request.method == 'POST':
        application = get_object_or_404(Application, pk=application_id)

        # Security Check 1: Ensure the logged-in user is a company
        # This is already handled by @company_required, but good for explicit context.
        if not hasattr(request.user, 'profile') or not hasattr(request.user.profile, 'company_profile'):
            messages.warning(request, "Your account is not linked to a company profile.")  # NEW: Warning message
            return redirect('company_dashboard')  # Or permission denied

        # Security Check 2: Ensure the logged-in company owns the job offer this application is for
        company_profile = request.user.profile.company_profile
        if application.job_offer.company != company_profile:
            messages.warning(request, "You don't have permission to update this application.")  # NEW: Warning message
            return redirect('company_dashboard')  # Or Http403 (Forbidden)

        new_status = request.POST.get('status')

        # Validate new_status against choices in Application model
        valid_statuses = [choice[0] for choice in Application.STATUS_CHOICES]
        if new_status and new_status in valid_statuses:
            application.status = new_status
            application.save()
            messages.success(request,
                             f'Application status updated to "{application.get_status_display}" for {application.job_seeker.first_name} {application.job_seeker.last_name}.')  # NEW: Success message
        else:
            messages.error(request, 'Invalid status provided.')  # NEW: Error message

        # Redirect back to the applications list for that job offer
        return redirect('view_applications', offer_id=application.job_offer.pk)
    else:
        # If not a POST request, redirect or show an error (this view is for form submission only)
        messages.error(request, 'Invalid request method for status update.')  # NEW: Error message
        return redirect('company_dashboard')

@login_required
@company_required
def edit_job_offer(request, offer_id):
    """
    Allows a company to edit an existing job offer.
    Ensures the logged-in company owns the job offer.
    """
    job_offer = get_object_or_404(JobOffer, pk=offer_id)

    # Security check: Ensure the logged-in company owns this job offer
    if not hasattr(request.user, 'profile') or not hasattr(request.user.profile,
                                                           'company_profile') or job_offer.company != request.user.profile.company_profile:
        messages.warning(request, "You don't have permission to edit this job offer.")
        return redirect('company_dashboard')

    if request.method == 'POST':
        # Pass instance to form to update existing object
        form = JobOfferForm(request.POST, instance=job_offer, user=request.user)
        if form.is_valid():
            form.save()  # Save will update the existing job_offer instance
            messages.success(request, f'Job offer "{job_offer.title}" updated successfully!')
            return redirect('job_detail', offer_id=job_offer.pk)
        else:
            messages.error(request, 'Please correct the errors in the form.')
    else:
        # Pre-fill form with existing job offer data
        form = JobOfferForm(instance=job_offer, user=request.user)

    context = {
        'form': form,
        'job_offer': job_offer,  # Pass job_offer for title/context in template
        'title': f'Edit Job Offer: "{job_offer.title}"'
    }
    return render(request, 'mainapp/edit_job_offer.html', context)

@login_required
@company_required
def toggle_job_offer_status(request, offer_id):
    """
    Allows a company to toggle the 'is_active' status of an existing job offer.
    Requires POST request and ownership verification.
    """
    if request.method == 'POST':
        job_offer = get_object_or_404(JobOffer, pk=offer_id)

        # Security check: Ensure the logged-in company owns this job offer
        if not hasattr(request.user, 'profile') or not hasattr(request.user.profile, 'company_profile') or job_offer.company != request.user.profile.company_profile:
            messages.warning(request, "You don't have permission to change the status of this job offer.")
            return redirect('company_dashboard')

        # Toggle the is_active status
        job_offer.is_active = not job_offer.is_active
        job_offer.save()

        if job_offer.is_active:
            messages.success(request, f'Job offer "{job_offer.title}" has been activated.')
        else:
            messages.info(request, f'Job offer "{job_offer.title}" has been deactivated.')

        return redirect('company_dashboard') # Redirect back to the company dashboard
    else:
        messages.error(request, 'Invalid request method for status toggle.')
        return redirect('company_dashboard')

@login_required
@job_seeker_required  # Ensure only job seekers can save jobs
def toggle_save_job(request, offer_id):
    """
    Allows a job seeker to save or unsave a job offer.
    Requires POST request.
    """
    job_offer = get_object_or_404(JobOffer, pk=offer_id, is_active=True)

    if request.method == 'POST':
        job_seeker_profile = request.user.profile.job_seeker_profile

        # Check if the job is already saved by this job seeker
        saved_job_exists = SavedJob.objects.filter(
            job_seeker=job_seeker_profile,
            job_offer=job_offer
        ).exists()

        if saved_job_exists:
            # If already saved, unsave it
            SavedJob.objects.filter(
                job_seeker=job_seeker_profile,
                job_offer=job_offer
            ).delete()
            messages.info(request, f'Job offer "{job_offer.title}" unsaved.')
        else:
            # If not saved, save it
            SavedJob.objects.create(
                job_seeker=job_seeker_profile,
                job_offer=job_offer
            )
            messages.success(request, f'Job offer "{job_offer.title}" saved successfully!')

        # Redirect back to the job detail page or job list
        return redirect('job_detail', offer_id=offer_id)
    else:
        messages.error(request, 'Invalid request method for saving/unsaving job.')
        return redirect('job_detail', offer_id=offer_id)

@login_required
@job_seeker_required
def edit_job_seeker_profile(request):
    job_seeker = request.user.profile.job_seeker_profile
    if request.method == 'POST':
        # NEW: Pass request.FILES to the form for file uploads
        form = JobSeekerForm(request.POST, request.FILES, instance=job_seeker)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('job_seeker_profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = JobSeekerForm(instance=job_seeker)
    context = {
        'form': form,
        'title': 'Edit Your Profile'
    }
    return render(request, 'mainapp/edit_job_seeker_profile.html', context)

@login_required
@job_seeker_required
def manage_job_alerts(request):
    """
    Allows a job seeker to create new job alerts and view/manage existing ones.
    """
    job_seeker_profile = request.user.profile.job_seeker_profile

    # Handle form submission for creating a new alert or updating an existing one
    if request.method == 'POST':
        # Check if an alert_id is passed, indicating an update/delete action
        alert_id = request.POST.get('alert_id')
        action = request.POST.get('action') # 'create', 'update', 'delete', 'toggle'

        if action == 'delete' and alert_id:
            alert_to_delete = get_object_or_404(JobAlert, pk=alert_id, job_seeker=job_seeker_profile)
            alert_to_delete.delete()
            messages.success(request, "Job alert deleted successfully.")
            return redirect('manage_job_alerts')

        elif action == 'toggle' and alert_id:
            alert_to_toggle = get_object_or_404(JobAlert, pk=alert_id, job_seeker=job_seeker_profile)
            alert_to_toggle.is_active = not alert_to_toggle.is_active
            alert_to_toggle.save()
            if alert_to_toggle.is_active:
                messages.success(request, f"Job alert '{alert_to_toggle}' activated.")
            else:
                messages.info(request, f"Job alert '{alert_to_toggle}' deactivated.")
            return redirect('manage_job_alerts')

        # For creating or updating an alert
        form = JobAlertForm(request.POST)
        if form.is_valid():
            alert = form.save(commit=False)
            alert.job_seeker = job_seeker_profile
            alert.save()
            messages.success(request, "Job alert created successfully!")
            return redirect('manage_job_alerts')
        else:
            messages.error(request, 'Please correct the errors in the alert form.')
    else:
        form = JobAlertForm() # Form for creating new alerts

    # Fetch existing alerts for the current job seeker
    existing_alerts = JobAlert.objects.filter(job_seeker=job_seeker_profile).order_by('-created_at')

    context = {
        'form': form,
        'existing_alerts': existing_alerts,
        'title': 'Manage Your Job Alerts'
    }
    return render(request, 'mainapp/manage_job_alerts.html', context)

@login_required
@company_required
def update_application_status(request, application_id):
    """
    Allows a company to update the status of a specific application.
    Requires POST request and ownership verification.
    Also creates a history entry for the status change.
    """
    if request.method == 'POST':
        application = get_object_or_404(Application, pk=application_id)

        if not hasattr(request.user, 'profile') or not hasattr(request.user.profile, 'company_profile'):
            messages.warning(request, "Your account is not linked to a company profile.")
            return redirect('company_dashboard')

        company_profile = request.user.profile.company_profile
        if application.job_offer.company != company_profile:
            messages.warning(request, "You don't have permission to update this application.")
            return redirect('company_dashboard')

        new_status = request.POST.get('status')
        valid_statuses = [choice[0] for choice in Application.STATUS_CHOICES]

        # NEW: Store old status before updating
        old_status = application.status

        if new_status and new_status in valid_statuses and new_status != old_status: # Only record if status actually changes
            application.status = new_status
            application.save()

            # NEW: Create ApplicationHistory entry
            ApplicationHistory.objects.create(
                application=application,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user # Record who made the change (the company user)
            )

            messages.success(request, f'Application status updated to "{application.get_status_display}" for {application.job_seeker.first_name} {application.job_seeker.last_name}.')
        elif new_status == old_status:
            messages.info(request, f'Application status for {application.job_seeker.first_name} {application.job_seeker.last_name} is already "{application.get_status_display}". No change made.')
        else:
            messages.error(request, 'Invalid status provided.')

        return redirect('view_applications', offer_id=application.job_offer.pk)
    else:
        messages.error(request, 'Invalid request method for status update.')
        return redirect('company_dashboard')

def company_public_profile(request, company_id):
    """
    Displays a public profile for a company.
    Only accessible if the company has marked its profile as public.
    """
    company = get_object_or_404(Company, pk=company_id)

    # NEW: Check if the company profile is public
    if not company.is_public:
        messages.error(request, "This company's profile is not publicly available.")
        return redirect('job_list') # Redirect to job list or a generic 404/permission denied page
        # Alternatively, raise Http404, but a redirect with a message is more user-friendly

    # Fetch active job offers for the company
    job_offers = JobOffer.objects.filter(company=company, is_active=True).order_by('-published_date')

    context = {
        'company': company,
        'job_offers': job_offers,
        'title': f'Company Profile: {company.name}',
        # Pass the current user's profile to check if they are a job seeker (for chat button)
        'is_job_seeker': request.user.is_authenticated and request.user.profile.user_type == 'job_seeker'
    }
    return render(request, 'mainapp/company_public_profile.html', context)


@login_required
def conversation_list(request):
    """
    Displays a list of all conversations for the logged-in user,
    with filtering, sorting, and pagination.
    """
    user = request.user

    form = ConversationFilterForm(request.GET)

    # Start with all conversations involving the user
    # NEW: Select related job_offer for displaying its title
    conversations = Conversation.objects.filter(
        Q(company_user=user) | Q(job_seeker_user=user)
    ).select_related('company_user__profile', 'job_seeker_user__profile', 'job_offer')  # <--- UPDATED LINE

    # Apply filtering if form is valid
    if form.is_valid():
        status_filter = form.cleaned_data.get('status')
        search_query = form.cleaned_data.get('search_query')
        job_title_filter = form.cleaned_data.get('job_title')
        sort_by = form.cleaned_data.get('sort_by')

        # Filter by status (active/archived)
        if status_filter == 'active':
            conversations = conversations.filter(is_active=True)
        elif status_filter == 'archived':
            conversations = conversations.filter(is_active=False)

        # Filter by search query (subject, participant names/usernames)
        if search_query:
            search_q = Q()
            search_q |= Q(subject__icontains=search_query)
            search_q |= Q(company_user__username__icontains=search_query)
            search_q |= Q(company_user__first_name__icontains=search_query)
            search_q |= Q(company_user__last_name__icontains=search_query)
            search_q |= Q(job_seeker_user__username__icontains=search_query)
            search_q |= Q(job_seeker_user__first_name__icontains=search_query)
            search_q |= Q(job_seeker_user__last_name__icontains=search_query)
            conversations = conversations.filter(search_q)

        # Filter by associated job title (simplified due to direct ForeignKey)
        if job_title_filter:  # <--- START NEW/MODIFIED JOB_TITLE_FILTER BLOCK
            conversations = conversations.filter(job_offer__title__icontains=job_title_filter)  # <--- UPDATED LINE
        # <--- END NEW/MODIFIED JOB_TITLE_FILTER BLOCK

        # Apply sorting
        if sort_by:
            conversations = conversations.order_by(sort_by)
        else:
            conversations = conversations.order_by('-last_message_at')

    # Pagination
    paginator = Paginator(conversations, 10) # Show 10 conversations per page
    page_number = request.GET.get('page')

    try:
        paginated_conversations = paginator.page(page_number)
    except PageNotAnInteger:
        # If page is not an integer, deliver first page.
        paginated_conversations = paginator.page(1)
    except EmptyPage:
        # If page is out of range (e.g. 9999), deliver last page of results.
        paginated_conversations = paginator.page(paginator.num_pages)

    context = {
        'conversations': paginated_conversations, # Pass the paginated object
        'filter_form': form, # Pass the populated filter form
        'title': 'My Messages',
    }
    return render(request, 'mainapp/conversation_list.html', context)

@login_required
def conversation_detail(request, conversation_id):
    """
    Displays messages within a specific conversation and allows sending new messages.
    Ensures only participants can view the conversation.
    """
    conversation = get_object_or_404(Conversation, pk=conversation_id)
    user = request.user

    # Security check: Ensure the logged-in user is a participant in this conversation
    if not (conversation.company_user == user or conversation.job_seeker_user == user):
        messages.error(request, "You do not have permission to view this conversation.")
        return redirect('conversation_list')

    # Mark all messages in this conversation as read for the current user
    # Exclude messages sent by the current user themselves
    # from django.utils import timezone # Make sure this is imported at the top
    Message.objects.filter(
        conversation=conversation,
        is_read=False
    ).exclude(sender=user).update(is_read=True)

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = user
            message.save()

            # Corrected: Use timezone.now() from django.utils.timezone
            conversation.last_message_at = timezone.now()
            conversation.save()

            messages.success(request, "Message sent!")
            return redirect('conversation_detail', conversation_id=conversation.id)
        else:
            messages.error(request, 'Please correct the errors in your message.')
    else:
        form = MessageForm()

    messages_in_conversation = conversation.messages.all().order_by('timestamp')

    context = {
        'conversation': conversation,
        'messages': messages_in_conversation,
        'form': form,
        'title': f'Conversation with {conversation.company_user.username if conversation.job_seeker_user == user else conversation.job_seeker_user.username}'
    }
    return render(request, 'mainapp/conversation_detail.html', context)

@login_required
@company_required
def toggle_company_public_status(request):
    """
    Allows a company user to toggle their company profile's 'is_public' status.
    """
    company_profile = request.user.profile.company_profile # Get the logged-in company's profile

    if request.method == 'POST':
        company_profile.is_public = not company_profile.is_public # Toggle the status
        company_profile.save() # Save the change

        if company_profile.is_public:
            messages.success(request, "Your company profile is now PUBLIC. Job seekers can view it and start conversations.")
        else:
            messages.info(request, "Your company profile is now PRIVATE. It is not viewable by job seekers.")
    else:
        messages.warning(request, "Invalid request method for toggling public status.")

    return redirect('company_dashboard')

@login_required
@company_required
def edit_company_profile(request):
    """
    Allows a company user to edit their company profile.
    """
    company_profile = request.user.profile.company_profile
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES, instance=company_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Company profile updated successfully!')
            return redirect('company_dashboard')  # Redirect to the company dashboard after successful update
        else:
            messages.error(request, 'Please correct the errors in the form.')
    else:
        form = CompanyForm(instance=company_profile)
    context = {
        'form': form,
        'title': 'Edit Company Profile'
    }
    return render(request, 'mainapp/edit_company_profile.html', context)

@login_required
@job_seeker_required
def start_job_offer_conversation(request, offer_id):
    """
    Allows a job seeker to initiate a new conversation with a company
    about a specific job offer, with an optional subject.
    It will archive previous active conversations between these two users.
    """
    job_offer = get_object_or_404(JobOffer, pk=offer_id)

    # Ensure the job offer is active before allowing conversation initiation
    if not job_offer.is_active:
        messages.error(request, "Cannot start a conversation for an inactive job offer.")
        return redirect('job_detail', offer_id=offer_id)

    # Ensure the company's profile is public
    if not job_offer.company.is_public:
        messages.error(request,
                       "This company's profile is not public, so a conversation cannot be initiated from this job offer.")
        return redirect('job_detail', offer_id=offer_id)

    job_seeker_user = request.user
    company_user = job_offer.company.user_profile.user  # Get the User object for the company

    if request.method == 'POST':
        form = ConversationSubjectForm(request.POST)
        if form.is_valid():
            new_subject = form.cleaned_data.get(
                'subject') or f"Regarding your application for '{job_offer.title}'"  # Default subject

            # Deactivate all *previous* active conversations between this job seeker and company
            Conversation.objects.filter(
                job_seeker_user=job_seeker_user,
                company_user=company_user,
                is_active=True
            ).update(is_active=False)

            # Create a NEW active conversation, linked to the job offer
            conversation = Conversation.objects.create(
                company_user=company_user,
                job_seeker_user=job_seeker_user,
                subject=new_subject,
                job_offer=job_offer,  # Link the conversation to the job offer
                is_active=True,
                last_message_at=timezone.now()
            )

            messages.success(request,
                             f'New conversation started with {company_user.first_name or company_user.username} regarding "{job_offer.title}"!')
            return redirect('conversation_detail', conversation_id=conversation.id)
        else:
            messages.error(request, 'Please provide a valid subject for the new conversation.')
            return redirect('job_detail', offer_id=offer_id)  # Redirect back to job detail if form is invalid
    else:
        messages.warning(request, "Invalid request method for starting a conversation.")
        return redirect('job_detail', offer_id=offer_id)


@login_required
def archive_conversation(request, conversation_id):
    """
    Allows a participant of a conversation to archive it (set is_active to False).
    """
    user = request.user

    # Ensure only a participant of the conversation can archive it
    conversation = get_object_or_404(
        Conversation,
        Q(company_user=user) | Q(job_seeker_user=user),
        pk=conversation_id
    )

    if request.method == 'POST':
        if conversation.is_active:
            conversation.is_active = False
            conversation.save()
            messages.success(request, "Conversation successfully archived.")
        else:
            messages.info(request, "This conversation is already archived.")

        return redirect('conversation_list')
    else:
        messages.warning(request, "Invalid request method for archiving conversation.")
        return redirect('conversation_detail', conversation_id=conversation.id)

@login_required
@company_required # Ensures only company users can access this view
def company_applications_dashboard(request):
    """
    Displays a dashboard for companies to view and manage applications
    for all their posted job offers.
    Provides filtering, sorting, and pagination.
    """
    company_profile = request.user.profile.company_profile

    # Start with all applications for job offers posted by this company
    applications_queryset = Application.objects.filter(job_offer__company=company_profile)\
                                    .select_related('job_offer', 'job_seeker', 'job_seeker__user_profile__user')\
                                    .prefetch_related('history') # Pre-fetch history for potential display or detail links


    # --- Filtering and Sorting Form ---
    # We will reuse ConversationFilterForm as it has generic search and status fields.
    # We might need to adjust its 'sort_by' choices or handle them carefully here.
    form = ConversationFilterForm(request.GET) # Use request.GET to pre-populate form fields

    if form.is_valid():
        status_filter = form.cleaned_data.get('status')
        search_query = form.cleaned_data.get('search_query') # Will search applicant name/email
        job_title_filter = form.cleaned_data.get('job_title') # Will search job offer title
        sort_by = form.cleaned_data.get('sort_by')


        if status_filter:
            applications_queryset = applications_queryset.filter(status=status_filter)

        if search_query:
            applications_queryset = applications_queryset.filter(
                Q(job_seeker__first_name__icontains=search_query) |
                Q(job_seeker__last_name__icontains=search_query) |
                Q(job_seeker__contact_email__icontains=search_query)
            )

        if form.is_valid():
            status_filter = form.cleaned_data.get('status')
            search_query = form.cleaned_data.get('search_query')  # Will search applicant name/email
            job_title_filter = form.cleaned_data.get('job_title')  # Will search job offer title
            sort_by = form.cleaned_data.get('sort_by')

            if status_filter:
                applications_queryset = applications_queryset.filter(status=status_filter)

            if search_query:
                applications_queryset = applications_queryset.filter(
                    Q(job_seeker__first_name__icontains=search_query) |
                    Q(job_seeker__last_name__icontains=search_query) |
                    Q(job_seeker__contact_email__icontains=search_query)
                )

            if job_title_filter:
                applications_queryset = applications_queryset.filter(job_offer__title__icontains=job_title_filter)

            # --- Sorting Logic for Applications (MOVED OUTSIDE 'if job_title_filter') ---
            # The ConversationFilterForm's sort_by choices might not perfectly align with Application model fields.
            # We'll map them or use direct field names.
            # Default sorting if no sort_by parameter is provided or if form is not valid
        current_sort_by = request.GET.get('sort_by', '-application_date')  # Use GET param directly here

        if current_sort_by == '-application_date':
            applications_queryset = applications_queryset.order_by('-application_date')
        elif current_sort_by == 'application_date':
            applications_queryset = applications_queryset.order_by('application_date')
        elif current_sort_by == 'job_offer__title':
            applications_queryset = applications_queryset.order_by('job_offer__title')
        elif current_sort_by == '-job_offer__title':
            applications_queryset = applications_queryset.order_by('-job_offer__title')
        elif current_sort_by == 'job_seeker__last_name':
            applications_queryset = applications_queryset.order_by('job_seeker__last_name')
        elif current_sort_by == '-job_seeker__last_name':
            applications_queryset = applications_queryset.order_by('-job_seeker__last_name')
        elif current_sort_by == 'rating':  # Sort by rating ascending
            applications_queryset = applications_queryset.order_by(F('rating').asc(nulls_last=True))
        elif current_sort_by == '-rating':  # Sort by rating descending
            applications_queryset = applications_queryset.order_by(F('rating').desc(nulls_last=True))
        else:
            # Fallback for unmatched sort_by values, or if sort_by was an empty string
            applications_queryset = applications_queryset.order_by('-application_date')


    # --- Pagination ---
    paginator = Paginator(applications_queryset, 10) # 10 applications per page
    page_number = request.GET.get('page')
    try:
        paginated_applications = paginator.page(page_number)
    except PageNotAnInteger:
        paginated_applications = paginator.page(1)
    except EmptyPage:
        paginated_applications = paginator.page(paginator.num_pages)

    # Initialize forms for each application in the paginated set for status updates
    # This prepares an update form for each application displayed on the dashboard
    applications_with_forms = []
    for app in paginated_applications:
        app.update_form = ApplicationUpdateForm(instance=app)
        applications_with_forms.append(app)

    context = {
        'form': form,  # Pass the filter form
        'applications': applications_with_forms,  # Pass paginated applications with their forms
        'title': f'{company_profile.name} - Application Dashboard',
        'status_choices': Application.STATUS_CHOICES,  # Pass status choices for dropdown
        'sort_options': [  # Define sort options specific to applications if ConversationFilterForm's aren't ideal
            ('-application_date', 'Newest Application First'),
            ('application_date', 'Oldest Application First'),
            ('job_offer__title', 'Job Title (A-Z)'),
            ('-job_offer__title', 'Job Title (Z-A)'),
            ('job_seeker__last_name', 'Applicant Last Name (A-Z)'),
            ('-job_seeker__last_name', 'Applicant Last Name (Z-A)'),
            ('rating', 'Rating (Lowest First)'),  # NEW: Sort by rating ascending
            ('-rating', 'Rating (Highest First)'),  # NEW: Sort by rating descending
            # Add more sort options as needed
        ]
    }
    return render(request, 'mainapp/company_applications_dashboard.html', context)

@login_required
@company_required
def company_application_detail(request, application_id):
    """
    Displays detailed information for a single job application for a company user.
    Allows viewing applicant's snapshot data and updating application status, notes, and rating.
    """
    application = get_object_or_404(
        Application.objects.select_related('job_offer', 'job_seeker', 'job_seeker__user_profile__user'),
        pk=application_id
    )

    company_profile = request.user.profile.company_profile

    # IMPORTANT SECURITY CHECK: Ensure the application belongs to a job offer
    # posted by the currently logged-in company.
    if application.job_offer.company != company_profile:
        messages.error(request, "You do not have permission to view this application.")
        return redirect('company_applications_dashboard')

    # Retrieve snapshot data
    profile_snapshot = application.profile_snapshot_at_application if application.profile_snapshot_at_application else {}

    # Handle POST request for status update, notes, and rating
    if request.method == 'POST':
        # Instantiate the form with POST data and the existing application instance
        form = ApplicationUpdateForm(request.POST, instance=application)
        if form.is_valid():
            old_status = application.status # Store old status for history before saving

            # Save the form, which updates the application instance (status, notes, rating)
            updated_application = form.save()

            # Create history entry if status has changed
            if updated_application.status != old_status:
                ApplicationHistory.objects.create(
                    application=updated_application,
                    old_status=old_status,
                    new_status=updated_application.status,
                    changed_by=request.user
                )
                messages.success(request, f"Application updated! Status: '{updated_application.get_status_display()}' Rating: '{updated_application.get_rating_display() or 'Not Rated'}'.")
            else:
                # If status didn't change, but notes or rating might have
                messages.success(request, "Application notes and/or rating updated successfully.")

            return redirect('company_application_detail', application_id=application.id)
        else:
            # If form is not valid, re-render the page with errors
            messages.error(request, 'Please correct the errors in the form.')
            # Fall through to the GET request context preparation to re-render the form with errors
    else:
        # For GET request, instantiate the form with existing data
        form = ApplicationUpdateForm(instance=application)

    context = {
        'application': application,
        'form': form, # Pass the form to the template for rendering (with errors if applicable)
        'job_offer': application.job_offer,
        'job_seeker': application.job_seeker,
        'profile_snapshot': profile_snapshot,
        'application_history': application.history.all().order_by('change_date'),
        'status_choices': Application.STATUS_CHOICES, # Still useful for displaying status in table, though form handles input
        'title': f'Application Details for {application.job_offer.title}'
    }
    return render(request, 'mainapp/company_application_detail.html', context)

@login_required
@company_required
def create_job_offer(request):
    """
    Allows a company user to create a new job offer.
    """
    company_profile = request.user.profile.company_profile
    if request.method == 'POST':
        form = JobOfferForm(request.POST, request.FILES)
        if form.is_valid():
            job_offer = form.save(commit=False)
            job_offer.company = company_profile
            job_offer.published_date = timezone.now()
            job_offer.save()
            messages.success(request, 'Job Offer posted successfully! Now you can define custom application fields if needed.')
            # Redirect to define response fields for the new job offer
            return redirect('define_response_fields', offer_id=job_offer.id)
        else:
            messages.error(request, 'Please correct the errors in the form.')
    else:
        form = JobOfferForm()
    context = {
        'form': form,
        'title': 'Post New Job Offer'
    }
    return render(request, 'mainapp/create_job_offer.html', context)

@login_required
@company_required
def company_job_seeker_search(request):
    """
    Allows company users to search for discoverable job seekers.
    Filters by keywords (skills, experience, education), city, country,
    minimum experience years, and education level.
    """
    # Only discoverable job seekers should be visible
    job_seekers_queryset = JobSeeker.objects.filter(is_discoverable=True)

    form = JobSeekerSearchForm(request.GET)
    search_performed = False # Flag to indicate if a search was actually run

    if form.is_valid():
        search_performed = True
        keywords = form.cleaned_data.get('keywords')
        city = form.cleaned_data.get('city')
        country = form.cleaned_data.get('country')
        min_experience_years = form.cleaned_data.get('min_experience_years')
        education_level = form.cleaned_data.get('education_level')

        if keywords:
            # Search keywords across skills, experience, and education
            keyword_q = Q()
            for kw in keywords.split(','):
                kw = kw.strip()
                if kw:
                    keyword_q |= Q(skills__icontains=kw) | Q(experience__icontains=kw) | Q(education__icontains=kw)
            job_seekers_queryset = job_seekers_queryset.filter(keyword_q)

        if city:
            job_seekers_queryset = job_seekers_queryset.filter(city__icontains=city)
        if country:
            job_seekers_queryset = job_seekers_queryset.filter(country__icontains=country)
        if min_experience_years is not None:
            # This is a simple text search, more robust would be a structured field or parsed numbers
            # For now, a rough text search.
            # Example: check if "X years" or "X+ years" is present. This is highly simplified.
            # A more advanced solution might involve a dedicated numeric field for years of experience.
            # Given current models, we rely on text matching.
            # This logic needs to be carefully considered depending on how 'experience' is stored.
            # For simplicity, we'll just add a note about it, as direct numerical comparison on TextField is hard.
            messages.info(request, "Minimum Experience filtering is based on text search and may not be fully precise.")
            job_seekers_queryset = job_seekers_queryset.filter(experience__icontains=f"{min_experience_years} year")

        if education_level:
            # This requires some way to map the education_level choice to the text in the 'education' field.
            # This is also a simplification. A better approach would be to have a dedicated
            # 'education_level' field on the JobSeeker model with choices.
            # For now, we'll try a very basic text match.
            education_map = {
                'high_school': 'high school', 'associate': 'associate', 'bachelor': 'bachelor',
                'master': 'master', 'doctorate': 'doctorate'
            }
            if education_level in education_map:
                job_seekers_queryset = job_seekers_queryset.filter(education__icontains=education_map[education_level])
            elif education_level == 'other':
                 # How to filter 'other' is ambiguous with free-text education field.
                 # Perhaps filter by non-matching known levels, or just omit if no strong criteria.
                 pass # For now, 'other' won't filter based on current text field structure
            messages.info(request, "Education Level filtering is based on text search and may not be fully precise.")

    # Order by relevant fields (e.g., last name, then first name)
    job_seekers_queryset = job_seekers_queryset.order_by('last_name', 'first_name')

    # Pagination
    paginator = Paginator(job_seekers_queryset, 10) # 10 job seekers per page
    page_number = request.GET.get('page')
    try:
        paginated_job_seekers = paginator.page(page_number)
    except PageNotAnInteger:
        paginated_job_seekers = paginator.page(1)
    except EmptyPage:
        paginated_job_seekers = paginator.page(paginator.num_pages)

    context = {
        'form': form,
        'job_seekers': paginated_job_seekers,
        'title': 'Search Job Seekers',
        'search_performed': search_performed,
    }
    return render(request, 'mainapp/company_job_seeker_search.html', context)

# From mainapp/views.py - Ensure this function exists and is correct
@login_required
def start_conversation(request, job_seeker_id):
    """
    Allows a company user to initiate a new conversation with a job seeker.
    Creates a new conversation or redirects to existing active one.
    """
    job_seeker_profile = get_object_or_404(JobSeeker, pk=job_seeker_id)
    company_user = request.user # The current company user initiating the chat

    # Ensure current user is a company
    if not (hasattr(request.user, 'profile') and request.user.profile.user_type == 'company'):
        messages.error(request, "Only company users can initiate conversations.")
        return redirect('home') # Or appropriate dashboard

    # Check for existing active conversation between this company and job seeker
    existing_conversation = Conversation.objects.filter(
        company_user=company_user,
        job_seeker_user=job_seeker_profile.user_profile.user,
        is_active=True # Only consider active conversations
    ).first()

    if existing_conversation:
        messages.info(request, "An active conversation already exists with this job seeker.")
        return redirect('conversation_detail', conversation_id=existing_conversation.id)

    # If no active conversation, create a new one
    if request.method == 'POST':
        subject_form = ConversationSubjectForm(request.POST)
        message_form = MessageForm(request.POST)

        if subject_form.is_valid() and message_form.is_valid():
            new_conversation = Conversation.objects.create(
                company_user=company_user,
                job_seeker_user=job_seeker_profile.user_profile.user,
                subject=subject_form.cleaned_data['subject'] or f"Conversation with {job_seeker_profile.first_name} {job_seeker_profile.last_name}",
                started_at=timezone.now(),
                last_message_at=timezone.now(),
                is_active=True # New conversations are active by default
            )
            # Save the initial message
            initial_message = message_form.save(commit=False)
            initial_message.conversation = new_conversation
            initial_message.sender = company_user
            initial_message.save()

            messages.success(request, "Conversation started and message sent!")
            return redirect('conversation_detail', conversation_id=new_conversation.id)
        else:
            messages.error(request, "Please correct the errors in the forms.")
    else:
        subject_form = ConversationSubjectForm()
        message_form = MessageForm()

    context = {
        'job_seeker_profile': job_seeker_profile,
        'subject_form': subject_form,
        'message_form': message_form,
        'title': f'Start Conversation with {job_seeker_profile.first_name} {job_seeker_profile.last_name}'
    }
    return render(request, 'mainapp/start_conversation.html', context)
# job_finding/mainapp/models.py

from django.db import models
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.db.models import JSONField as DjangoJSONField

# New: UserProfile Model to extend Django's User and define user roles
class UserProfile(models.Model):
    USER_TYPE_CHOICES = [
        ('company', 'Company'),
        ('job_seeker', 'Job Seeker'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"{self.user.username}'s Profile ({self.get_user_type_display()})"

# Modified: Company Model now links to UserProfile
class Company(models.Model):
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='company_profile')
    name = models.CharField(max_length=255, verbose_name="Company Name")
    description = models.TextField(blank=True, null=True, verbose_name="Company Description")
    website = models.URLField(max_length=200, blank=True, null=True, verbose_name="Website URL")
    headquarters = models.CharField(max_length=255, blank=True, null=True, verbose_name="Headquarters Location")
    industry = models.CharField(max_length=100, blank=True, null=True, verbose_name="Industry")
    founding_date = models.DateField(blank=True, null=True, verbose_name="Founding Date")

    # NEW FIELD: To control public visibility and chat initiation
    is_public = models.BooleanField(default=False, verbose_name="Is Publicly Viewable")

    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"

    def __str__(self):
        return self.name

# JobOffer Model: No direct changes needed here, as it links to Company
class JobOffer(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='job_offers', verbose_name="Company")
    title = models.CharField(max_length=255, verbose_name="Job Title")
    industry = models.CharField(max_length=100, verbose_name="Industry")
    occupation = models.CharField(max_length=100, verbose_name="Occupation")
    position = models.CharField(max_length=100, verbose_name="Position")
    description = models.TextField(verbose_name="Job Description")
    published_date = models.DateField(auto_now_add=True, verbose_name="Published Date")
    is_active = models.BooleanField(default=True, verbose_name="Is Active")

    class Meta:
        verbose_name = "Job Offer"
        verbose_name_plural = "Job Offers"
        ordering = ['-published_date', 'title']

    def __str__(self):
        return f"{self.title} at {self.company.name}"

# ResponseField Model: No changes needed
class ResponseField(models.Model):
    FIELD_TYPES = [
        ('text', 'Text Input'),
        ('number', 'Number Input'),
        ('date', 'Date Input'),
        ('textarea', 'Large Text Area'),
        ('email', 'Email Input'),
    ]
    job_offer = models.ForeignKey(JobOffer, on_delete=models.CASCADE, related_name='response_fields', verbose_name="Job Offer")
    field_name = models.CharField(max_length=100, verbose_name="Field Name (e.g., Age, Education)")
    field_type = models.CharField(max_length=20, choices=FIELD_TYPES, default='text', verbose_name="Field Type")
    is_required = models.BooleanField(default=True, verbose_name="Is Required")
    order = models.IntegerField(default=0, verbose_name="Order")

    class Meta:
        verbose_name = "Response Field"
        verbose_name_plural = "Response Fields"
        unique_together = ('job_offer', 'field_name')
        ordering = ['order', 'field_name']

    def __str__(self):
        return f"{self.field_name} ({self.field_type}) for {self.job_offer.title}"

# Modified: JobSeeker Model now links to UserProfile
class JobSeeker(models.Model):
    user_profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name='job_seeker_profile')
    first_name = models.CharField(max_length=100, verbose_name="First Name")
    last_name = models.CharField(max_length=100, verbose_name="Last Name")
    contact_email = models.EmailField(blank=True, null=True, verbose_name="Contact Email (for communication)")
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="Phone Number")
    address = models.CharField(max_length=255, blank=True, null=True, verbose_name="Address")
    city = models.CharField(max_length=100, blank=True, null=True, verbose_name="City")
    country = models.CharField(max_length=100, blank=True, null=True, verbose_name="Country")
    experience = models.TextField(blank=True, null=True, verbose_name="Work Experience Summary")
    education = models.TextField(blank=True, null=True, verbose_name="Education Details")
    skills = models.TextField(blank=True, null=True, verbose_name="Skills (comma-separated)")
    resume = models.FileField(upload_to='resumes/', blank=True, null=True, verbose_name="Upload Resume/CV")
    linkedin_profile = models.URLField(max_length=200, blank=True, null=True, verbose_name="LinkedIn Profile URL")
    other_resume_link = models.URLField(max_length=200, blank=True, null=True, verbose_name="Other Online Resume/Portfolio Link")

    # NEW FIELD: Allows job seekers to be discoverable by companies
    is_discoverable = models.BooleanField(
        default=False,
        verbose_name="Make my profile discoverable by companies",
        help_text="If checked, companies can search for and view a limited version of your profile."
    )

class Application(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('reviewed', 'Reviewed'),
        ('interviewing', 'Interviewing'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]
    # NEW: Choices for rating field
    RATING_CHOICES = [
        (1, '1 Star - Poor'),
        (2, '2 Stars - Fair'),
        (3, '3 Stars - Good'),
        (4, '4 Stars - Very Good'),
        (5, '5 Stars - Excellent'),
    ]

    job_offer = models.ForeignKey(JobOffer, on_delete=models.CASCADE, related_name='applications')
    job_seeker = models.ForeignKey(JobSeeker, on_delete=models.CASCADE, related_name='applications')
    application_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    response_data = DjangoJSONField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True, verbose_name="Application Notes")

    # NEW FIELD: For rating the applicant (e.g., 1-5 stars)
    rating = models.IntegerField(
        choices=RATING_CHOICES,
        blank=True,
        null=True,
        verbose_name="Applicant Rating",
        help_text="Rate this applicant from 1 to 5 stars."
    )

    # NEW FIELDS FOR EASY APPLY / SNAPSHOTS
    resume_file_at_application = models.FileField(
        upload_to='application_resumes/',
        blank=True,
        null=True,
        verbose_name="Resume File at Application"
    )
    profile_snapshot_at_application = DjangoJSONField(
        blank=True,
        null=True,
        verbose_name="Job Seeker Profile Snapshot"
    )

    class Meta:
        unique_together = ('job_offer', 'job_seeker')
        ordering = ['-application_date']
        verbose_name = "Job Application"
        verbose_name_plural = "Job Applications"

    def __str__(self):
        return f"Application for {self.job_offer.title} by {self.job_seeker.first_name} {self.job_seeker.last_name}"


class SavedJob(models.Model):
    job_seeker = models.ForeignKey(JobSeeker, on_delete=models.CASCADE, related_name='saved_jobs',
                                   verbose_name="Job Seeker")
    job_offer = models.ForeignKey(JobOffer, on_delete=models.CASCADE, related_name='saved_by_seekers',
                                  verbose_name="Job Offer")
    saved_date = models.DateTimeField(auto_now_add=True, verbose_name="Saved Date")

    class Meta:
        verbose_name = "Saved Job"
        verbose_name_plural = "Saved Jobs"
        # Ensure a job seeker can save a specific job offer only once
        unique_together = ('job_seeker', 'job_offer')
        ordering = ['-saved_date']

    def __str__(self):
        return f"Job Offer '{self.job_offer.title}' saved by {self.job_seeker.first_name} {self.job_seeker.last_name}"

class JobAlert(models.Model):
    job_seeker = models.ForeignKey(JobSeeker, on_delete=models.CASCADE, related_name='job_alerts', verbose_name="Job Seeker")
    keywords = models.CharField(max_length=255, blank=True, verbose_name="Keywords (e.g., Python, Marketing)")
    industry = models.CharField(max_length=100, blank=True, verbose_name="Industry")
    position = models.CharField(max_length=100, blank=True, verbose_name="Position Level")
    is_active = models.BooleanField(default=True, verbose_name="Is Active")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    last_sent = models.DateTimeField(null=True, blank=True, verbose_name="Last Sent")

    class Meta:
        verbose_name = "Job Alert"
        verbose_name_plural = "Job Alerts"
        # Optional: Add a unique_together constraint if you want to prevent duplicate alerts
        # for the exact same criteria by the same job seeker.
        # unique_together = ('job_seeker', 'keywords', 'industry', 'position')
        ordering = ['-created_at']

    def __str__(self):
        criteria = []
        if self.keywords:
            criteria.append(f"Keywords: '{self.keywords}'")
        if self.industry:
            criteria.append(f"Industry: '{self.industry}'")
        if self.position:
            criteria.append(f"Position: '{self.position}'")

        if not criteria:
            return f"Broad Alert for {self.job_seeker.first_name} {self.job_seeker.last_name}"
        return f"Alert for {self.job_seeker.first_name} {self.job_seeker.last_name}: {', '.join(criteria)}"

class ApplicationHistory(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='history', verbose_name="Application")
    old_status = models.CharField(max_length=20, blank=True, null=True, verbose_name="Old Status")
    new_status = models.CharField(max_length=20, verbose_name="New Status", choices=Application.STATUS_CHOICES)
    change_date = models.DateTimeField(auto_now_add=True, verbose_name="Change Date")
    # Optional: Add a field to track who made the change (e.g., a Company user or system)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Changed By")

    class Meta:
        verbose_name = "Application History"
        verbose_name_plural = "Application Histories"
        ordering = ['change_date'] # Order by date to show timeline

    def __str__(self):
        return f"Application {self.application.id}: Status changed from {self.old_status or 'N/A'} to {self.new_status} on {self.change_date.strftime('%Y-%m-%d %H:%M')}"

class Conversation(models.Model):
    company_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='company_conversations', verbose_name="Company Participant")
    job_seeker_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_seeker_conversations', verbose_name="Job Seeker Participant")

    subject = models.CharField(max_length=255, blank=True, null=True, verbose_name="Subject")

    started_at = models.DateTimeField(auto_now_add=True, verbose_name="Started At")
    last_message_at = models.DateTimeField(auto_now_add=True, verbose_name="Last Message At")

    is_active = models.BooleanField(default=True, verbose_name="Is Active")

    # NEW FIELD: Optional link to a Job Offer
    job_offer = models.ForeignKey('JobOffer', on_delete=models.SET_NULL, blank=True, null=True, related_name='conversations', verbose_name="Associated Job Offer")

    class Meta:
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"
        ordering = ['-last_message_at']

    def __str__(self):
        status = "(Active)" if self.is_active else "(Archived)"
        job_info = f" about {self.job_offer.title}" if self.job_offer else ""
        return f"Conversation {status} between {self.company_user.username} and {self.job_seeker_user.username}{job_info} (ID: {self.id})"

    class Meta:
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"
        # Removed: unique_together = ('company_user', 'job_seeker_user')
        ordering = ['-last_message_at'] # Show most recent conversations first
        # Consider adding a unique_together on (company_user, job_seeker_user, is_active=True)
        # if we want only ONE active conversation at a time, but for now we'll manage this in view logic.
        # For this feature, the request is that creating a NEW one makes the OLD one read-only, not preventing new ones.

    def __str__(self):
        status = "(Active)" if self.is_active else "(Archived)"
        return f"Conversation {status} between {self.company_user.username} and {self.job_seeker_user.username} (ID: {self.id})"

# NEW: Message Model
class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages', verbose_name="Conversation")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages', verbose_name="Sender")
    content = models.TextField(verbose_name="Message Content")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Timestamp")
    is_read = models.BooleanField(default=False, verbose_name="Is Read") # For read receipts (can be enhanced later)

    class Meta:
        verbose_name = "Message"
        verbose_name_plural = "Messages"
        ordering = ['timestamp'] # Order chronologically within a conversation

    def __str__(self):
        return f"Message from {self.sender.username} in {self.conversation.id} at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
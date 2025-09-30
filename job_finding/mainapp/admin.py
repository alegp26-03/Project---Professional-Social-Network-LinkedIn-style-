# job_finding/mainapp/admin.py

from django.contrib import admin
from .models import Company, JobOffer, ResponseField, JobSeeker, Application, UserProfile, SavedJob, JobAlert, \
    ApplicationHistory, Message, Conversation
import json

# Register UserProfile
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'user_type')
    list_filter = ('user_type',)
    search_fields = ('user__username', 'user__email')
    raw_id_fields = ('user',)

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'user_profile', 'website', 'industry', 'is_public') # NEW: Add 'is_public'
    list_filter = ('industry', 'is_public') # NEW: Add 'is_public' to filters
    search_fields = ('name', 'description', 'headquarters', 'industry')
    raw_id_fields = ('user_profile',) # Good practice for FKs

    # Optionally, organize fields in the admin edit form
    fieldsets = (
        (None, {
            'fields': ('user_profile', 'name', 'description', 'website')
        }),
        ('Location & Industry', {
            'fields': ('headquarters', 'industry', 'founding_date')
        }),
        ('Public Profile', { # NEW fieldset
            'fields': ('is_public',)
        }),
    )


@admin.register(JobOffer)
class JobOfferAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'industry', 'position', 'published_date', 'is_active')
    list_filter = ('industry', 'position', 'is_active', 'published_date')
    search_fields = ('title', 'description', 'company__name')
    raw_id_fields = ('company',)

@admin.register(ResponseField)
class ResponseFieldAdmin(admin.ModelAdmin):
    list_display = ('job_offer', 'field_name', 'field_type', 'is_required', 'order')
    list_filter = ('job_offer', 'field_type', 'is_required')
    search_fields = ('field_name',)
    raw_id_fields = ('job_offer',)

@admin.register(JobSeeker)
class JobSeekerAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'contact_email', 'user_profile', 'user_created_at')
    search_fields = ('first_name', 'last_name', 'contact_email', 'user_profile__user__username')
    list_filter = ('user_profile__user__date_joined',)
    raw_id_fields = ('user_profile',)

    def user_created_at(self, obj):
        return obj.user_profile.user.date_joined if obj.user_profile and obj.user_profile.user else None

    user_created_at.short_description = 'User Created At'
    user_created_at.admin_order_field = 'user_profile__user__date_joined'

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    # NEW: Added 'notes' to list_display
    list_display = ('job_offer', 'job_seeker', 'application_date', 'status', 'notes')
    list_filter = ('status', 'application_date', 'job_offer__company', 'job_offer__title')
    search_fields = ('job_seeker__first_name', 'job_seeker__last_name', 'job_offer__title', 'response_data', 'notes') # NEW: Added 'notes' to search_fields
    raw_id_fields = ('job_offer', 'job_seeker')
    readonly_fields = ('application_date',)

    def response_data_json(self, obj):
        # Safe JSON pretty printing for display in admin
        return json.dumps(obj.response_data, indent=2) if obj.response_data else None
    response_data_json.short_description = "Response Data (JSON)"

    # NEW: Added 'notes' to fields
    fields = ('job_offer', 'job_seeker', 'status', 'notes', 'response_data_json', 'application_date')

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'company_user', 'job_seeker_user', 'subject', 'started_at', 'last_message_at')
    list_filter = ('started_at', 'last_message_at')
    search_fields = ('company_user__username', 'job_seeker_user__username', 'subject')
    raw_id_fields = ('company_user', 'job_seeker_user')
    readonly_fields = ('started_at', 'last_message_at')

# NEW: Register Message model
@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'sender', 'timestamp', 'is_read', 'content_snippet')
    list_filter = ('timestamp', 'is_read', 'sender')
    search_fields = ('content', 'sender__username', 'conversation__company_user__username', 'conversation__job_seeker_user__username')
    raw_id_fields = ('conversation', 'sender')
    readonly_fields = ('timestamp',)

    def content_snippet(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_snippet.short_description = "Content Snippet"

# NEW: Register SavedJob model
@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('job_seeker', 'job_offer', 'saved_date')
    list_filter = ('saved_date', 'job_offer__company', 'job_offer__industry')
    search_fields = ('job_seeker__first_name', 'job_seeker__last_name', 'job_offer__title')
    raw_id_fields = ('job_seeker', 'job_offer')
    readonly_fields = ('saved_date',)

@admin.register(JobAlert)
class JobAlertAdmin(admin.ModelAdmin):
    list_display = ('job_seeker', 'keywords', 'industry', 'position', 'is_active', 'created_at', 'last_sent')
    list_filter = ('is_active', 'industry', 'position', 'created_at')
    search_fields = ('job_seeker__first_name', 'job_seeker__last_name', 'keywords', 'industry', 'position')
    raw_id_fields = ('job_seeker',)  # Use raw_id_fields for ForeignKey to improve performance if many job seekers
    readonly_fields = ('created_at', 'last_sent',)
    actions = ['activate_alerts', 'deactivate_alerts']

    def activate_alerts(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, "Selected job alerts activated.")

    activate_alerts.short_description = "Activate selected job alerts"

    def deactivate_alerts(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, "Selected job alerts deactivated.")

    deactivate_alerts.short_description = "Deactivate selected job alerts"

@admin.register(ApplicationHistory)
class ApplicationHistoryAdmin(admin.ModelAdmin):
    list_display = ('application', 'old_status', 'new_status', 'change_date', 'changed_by')
    list_filter = ('new_status', 'change_date', 'application__job_offer__company', 'changed_by')
    search_fields = ('application__job_offer__title', 'application__job_seeker__first_name', 'application__job_seeker__last_name')
    raw_id_fields = ('application', 'changed_by',)
    readonly_fields = ('change_date',)
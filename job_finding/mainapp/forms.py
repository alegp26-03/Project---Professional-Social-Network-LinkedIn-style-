# job_finding/mainapp/forms.py

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import JobOffer, ResponseField, JobSeeker, Company, UserProfile, JobAlert, Application, Message, \
    Conversation

# Define common Tailwind classes for inputs
COMMON_INPUT_CLASSES = "mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
COMMON_CHECKBOX_CLASSES = "h-4 w-4 text-blue-600 border-gray-300 rounded"

class JobOfferForm(forms.ModelForm):
    class Meta:
        model = JobOffer
        fields = ['company', 'title', 'industry', 'occupation', 'position', 'description']
        labels = {
            'company': 'Select Company',
            'title': 'Job Title',
            'industry': 'Industry Sector',
            'occupation': 'Specific Occupation',
            'position': 'Position Level',
            'description': 'Job Description',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 8}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Apply common Tailwind classes to all relevant fields
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()

        if self.user and hasattr(self.user, 'profile') and self.user.profile.user_type == 'company':
            if 'company' in self.fields:
                del self.fields['company']


class ResponseFieldForm(forms.ModelForm):
    class Meta:
        model = ResponseField
        fields = ['field_name', 'field_type', 'is_required', 'order']
        labels = {
            'field_name': 'Field Name (e.g., Age, Years of Experience)',
            'field_type': 'Type of Input',
            'is_required': 'Is this field required?',
            'order': 'Display Order (lower numbers first)',
        }
        widgets = {
            'field_name': forms.TextInput(attrs={'placeholder': 'e.g., Age, Education Level'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply common Tailwind classes to all relevant fields
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()


class JobSeekerForm(forms.ModelForm):
    class Meta:
        model = JobSeeker
        fields = [
            'first_name', 'last_name', 'contact_email', 'phone_number',
            'address', 'city', 'country', 'experience', 'education', 'skills',
            'resume',
            'linkedin_profile',
            'other_resume_link',
            'is_discoverable', # NEW FIELD: Add this line for discoverability
        ]
        labels = {
            'first_name': 'First Name',
            'last_name': 'Last Name',
            'contact_email': 'Contact Email',
            'phone_number': 'Phone Number',
            'address': 'Address',
            'city': 'City',
            'country': 'Country',
            'experience': 'Work Experience',
            'education': 'Education',
            'skills': 'Skills (comma-separated, e.g., Python, Django, SQL)',
            'resume': 'Upload Resume (PDF, DOCX)',
            'linkedin_profile': 'LinkedIn Profile URL',
            'other_resume_link': 'Other Online Resume/Portfolio Link',
            'is_discoverable': 'Allow companies to find my profile in searches', # NEW LABEL for discoverability
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'Enter your first name'}),
            'last_name': forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'Enter your last name'}),
            'contact_email': forms.EmailInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'your.email@example.com'}),
            'phone_number': forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'e.g., +1234567890'}),
            'address': forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'e.g., 123 Main St'}),
            'city': forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'e.g., New York'}),
            'country': forms.TextInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'e.g., USA'}),
            'experience': forms.Textarea(attrs={'class': COMMON_INPUT_CLASSES + ' h-32', 'placeholder': 'Describe your work experience...'}),
            'education': forms.Textarea(attrs={'class': COMMON_INPUT_CLASSES + ' h-32', 'placeholder': 'Describe your education...'}),
            'skills': forms.Textarea(attrs={'class': COMMON_INPUT_CLASSES + ' h-24', 'placeholder': 'List your skills, separated by commas'}),
            'linkedin_profile': forms.URLInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'https://www.linkedin.com/in/yourprofile'}),
            'other_resume_link': forms.URLInput(attrs={'class': COMMON_INPUT_CLASSES, 'placeholder': 'https://yourwebsite.com/resume'}),
            # No specific widget needed for 'is_discoverable' as it's a BooleanField; it renders as a checkbox
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                current_classes = field.widget.attrs.get('class', '')
                if field_name == 'is_discoverable':
                    field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()
                else:
                    field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()
            elif isinstance(field.widget, forms.ClearableFileInput):
                field.widget.attrs['class'] = f"{field.widget.attrs.get('class', '')} block w-full text-sm text-gray-900 border border-gray-300 rounded-lg cursor-pointer bg-gray-50 focus:outline-none file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100".strip()

        if self.user and hasattr(self.user, 'profile') and self.user.profile.user_type == 'job_seeker':
            if not self.instance or not self.instance.pk:
                self.initial['first_name'] = self.user.first_name
                self.initial['last_name'] = self.user.last_name
                self.initial['contact_email'] = self.user.email


class MyAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ['username', 'password']:
            field = self.fields[field_name]
            current_classes = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()


class JobSeekerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=100, required=True, label='First Name')
    last_name = forms.CharField(max_length=100, required=True, label='Last Name')
    email = forms.EmailField(required=True, help_text='Required. Enter a valid email address.')
    phone_number = forms.CharField(max_length=20, required=False, label='Phone Number (Optional)')
    linkedin_profile = forms.URLField(required=False, label='LinkedIn Profile URL (Optional)')
    other_resume_link = forms.URLField(required=False, label='Other Online Resume/Portfolio Link (Optional)')
    resume_file = forms.FileField(required=False, label='Upload Resume/CV File (Optional)')
    is_discoverable = forms.BooleanField(required=False, label='Allow companies to find my profile in searches') # NEW: Add is_discoverable


    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name', 'phone_number', 'linkedin_profile', 'other_resume_link', 'resume_file', 'is_discoverable',)
        widgets = {
            'password': forms.PasswordInput(),
            'password2': forms.PasswordInput(),
            'linkedin_profile': forms.URLInput(attrs={'placeholder': 'e.g., https://linkedin.com/in/yourprofile'}),
            'other_resume_link': forms.URLInput(attrs={'placeholder': 'e.g., https://yourportfolio.com/resume.pdf'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            current_classes = field.widget.attrs.get('class', '')
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()

        if 'password' in self.fields:
            self.fields['password'].widget.attrs['oncopy'] = 'return false;'
            self.fields['password'].widget.attrs['oncut'] = 'return false;'

        if 'password2' in self.fields:
            self.fields['password2'].widget.attrs['onpaste'] = 'return false;'

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with that email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile = UserProfile.objects.create(user=user, user_type='job_seeker')
            JobSeeker.objects.create(
                user_profile=profile,
                first_name=self.cleaned_data['first_name'],
                last_name=self.cleaned_data['last_name'],
                contact_email=self.cleaned_data['email'],
                phone_number=self.cleaned_data.get('phone_number'),
                linkedin_profile=self.cleaned_data.get('linkedin_profile'),
                other_resume_link=self.cleaned_data.get('other_resume_link'),
                resume=self.cleaned_data.get('resume_file'),
                is_discoverable=self.cleaned_data.get('is_discoverable', False)
            )
        return user


class CompanyRegistrationForm(UserCreationForm):
    company_name = forms.CharField(max_length=255, required=True, label='Company Name')
    company_description = forms.CharField(widget=forms.Textarea(attrs={'rows': 4}), required=False, label='Company Description')
    company_website = forms.URLField(required=False, label='Company Website')
    contact_email = forms.EmailField(required=False, label='Company Contact Email')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + (
            'email',
            'company_name',
            'company_description',
            'company_website',
            'contact_email',
        )
        widgets = {
            'password': forms.PasswordInput(),
            'password2': forms.PasswordInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            current_classes = field.widget.attrs.get('class', '')
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()

        if 'password' in self.fields:
            self.fields['password'].widget.attrs['oncopy'] = 'return false;'
            self.fields['password'].widget.attrs['oncut'] = 'return false;'

        if 'password2' in self.fields:
            self.fields['password2'].widget.attrs['onpaste'] = 'return false;'

        if 'company_description' in self.fields and isinstance(self.fields['company_description'].widget, forms.Textarea):
            self.fields['company_description'].widget.attrs['rows'] = 4

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with that email already exists.")
        return email

    def clean_company_name(self):
        company_name = self.cleaned_data['company_name']
        if Company.objects.filter(name=company_name).exists():
            raise forms.ValidationError("A company with this name already exists.")
        return company_name

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile = UserProfile.objects.create(user=user, user_type='company')
            Company.objects.create(
                user_profile=profile,
                name=self.cleaned_data['company_name'],
                description=self.cleaned_data.get('company_description'),
                website=self.cleaned_data.get('company_website'),
                contact_email=self.cleaned_data.get('contact_email')
            )
        return user

class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = [
            'name', 'description', 'website', 'headquarters', 'industry',
            'founding_date', 'is_public'
        ]
        labels = {
            'name': 'Company Name',
            'description': 'Company Description',
            'website': 'Company Website (URL)',
            'headquarters': 'Headquarters Location',
            'industry': 'Industry Sector',
            'founding_date': 'Founding Date (YYYY-MM-DD)',
            'is_public': 'Make Profile Publicly Viewable',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Provide a detailed description of your company...'}),
            'website': forms.URLInput(attrs={'placeholder': 'e.g., https://www.yourcompany.com'}),
            'headquarters': forms.TextInput(attrs={'placeholder': 'e.g., San Francisco, CA'}),
            'founding_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.URLInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()


class JobAlertForm(forms.ModelForm):
    class Meta:
        model = JobAlert
        fields = ['keywords', 'industry', 'position', 'is_active']
        labels = {
            'keywords': 'Keywords (e.g., Python, Marketing, Sales)',
            'industry': 'Industry Sector',
            'position': 'Position Level',
            'is_active': 'Activate this alert?',
        }
        widgets = {
            'keywords': forms.TextInput(attrs={'placeholder': 'Comma-separated keywords'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()

        if 'industry' in self.fields:
            self.fields['industry'].widget = forms.Select(choices=[('', 'All Industries')] + list(JobOffer.objects.values_list('industry', flat=True).distinct().order_by('industry').values_list('industry', 'industry')))
        if 'position' in self.fields:
            self.fields['position'].widget = forms.Select(choices=[('', 'All Positions')] + list(JobOffer.objects.values_list('position', flat=True).distinct().order_by('position').values_list('position', 'position')))

    def clean(self):
        cleaned_data = super().clean()
        keywords = cleaned_data.get('keywords')
        industry = cleaned_data.get('industry')
        position = cleaned_data.get('position')

        if not keywords and not industry and not position:
            raise forms.ValidationError(
                "You must provide at least one search criteria (keywords, industry, or position) for the alert."
            )
        return cleaned_data

class ApplicationUpdateForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['status', 'notes', 'rating']
        labels = {
            'status': 'Update Status',
            'notes': 'Internal Notes',
            'rating': 'Applicant Rating',
        }
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Add internal notes about this applicant...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.Textarea, forms.EmailInput, forms.NumberInput, forms.DateInput, forms.PasswordInput, forms.URLInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
            elif isinstance(field.widget, forms.CheckboxInput):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_CHECKBOX_CLASSES}".strip()

        self.fields['status'].widget = forms.Select(choices=Application.STATUS_CHOICES)
        self.fields['rating'].widget = forms.Select(choices=[('', 'Not Rated')] + list(Application.RATING_CHOICES))

class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['content']
        labels = {
            'content': ''
        }
        widgets = {
            'content': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Type your message...', 'class': COMMON_INPUT_CLASSES}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

class ConversationSubjectForm(forms.ModelForm):
    class Meta:
        model = Conversation
        fields = ['subject']
        labels = {
            'subject': 'Conversation Subject (Optional)'
        }
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'e.g., Regarding your application, Interview follow-up', 'class': COMMON_INPUT_CLASSES}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['subject'].widget.attrs['class'] += " w-full"

class ConversationFilterForm(forms.Form):
    STATUS_CHOICES = [
        ('', 'All Statuses'),
        ('active', 'Active Conversations'),
        ('archived', 'Archived Conversations'),
    ]

    SORT_CHOICES = [
        ('-last_message_at', 'Last Message (Newest First)'),
        ('last_message_at', 'Last Message (Oldest First)'),
        ('-started_at', 'Date Started (Newest First)'),
        ('started_at', 'Date Started (Oldest First)'),
        ('subject', 'Subject (A-Z)'),
        ('-subject', 'Subject (Z-A)'),
    ]

    status = forms.ChoiceField(choices=STATUS_CHOICES, required=False, label="Status",
                               widget=forms.Select(attrs={'class': COMMON_INPUT_CLASSES}))
    search_query = forms.CharField(max_length=100, required=False, label="Search (Name or Subject)",
                                   widget=forms.TextInput(attrs={'placeholder': 'Search by name or subject...', 'class': COMMON_INPUT_CLASSES}))
    job_title = forms.CharField(max_length=100, required=False, label="Filter by Job Title",
                                widget=forms.TextInput(attrs={'placeholder': 'Filter by job title...', 'class': COMMON_INPUT_CLASSES}))
    sort_by = forms.ChoiceField(choices=SORT_CHOICES, required=False, label="Sort By",
                                widget=forms.Select(attrs={'class': COMMON_INPUT_CLASSES}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Select)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()

# NEW: JobSeekerSearchForm for companies to search for job seekers
class JobSeekerSearchForm(forms.Form):
    keywords = forms.CharField(
        max_length=200,
        required=False,
        label="Keywords (Skills, Experience, Education)",
        widget=forms.TextInput(attrs={'placeholder': 'e.g., Python, Marketing, Management', 'class': COMMON_INPUT_CLASSES})
    )
    city = forms.CharField(
        max_length=100,
        required=False,
        label="City",
        widget=forms.TextInput(attrs={'placeholder': 'e.g., New York, London', 'class': COMMON_INPUT_CLASSES})
    )
    country = forms.CharField(
        max_length=100,
        required=False,
        label="Country",
        widget=forms.TextInput(attrs={'placeholder': 'e.g., USA, Canada', 'class': COMMON_INPUT_CLASSES})
    )
    min_experience_years = forms.IntegerField(
        required=False,
        label="Minimum Experience (Years)",
        min_value=0,
        widget=forms.NumberInput(attrs={'placeholder': 'e.g., 2, 5', 'class': COMMON_INPUT_CLASSES})
    )
    # Using choices for education level for consistency and easier filtering
    EDUCATION_LEVEL_CHOICES = [
        ('', 'Any Level'),
        ('high_school', 'High School'),
        ('associate', 'Associate Degree'),
        ('bachelor', 'Bachelor\'s Degree'),
        ('master', 'Master\'s Degree'),
        ('doctorate', 'Doctorate'),
        ('other', 'Other'),
    ]
    education_level = forms.ChoiceField(
        choices=EDUCATION_LEVEL_CHOICES,
        required=False,
        label="Education Level",
        widget=forms.Select(attrs={'class': COMMON_INPUT_CLASSES})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            # Apply common classes to all fields, including the new ones
            if isinstance(field.widget, (forms.TextInput, forms.Select, forms.NumberInput)):
                current_classes = field.widget.attrs.get('class', '')
                field.widget.attrs['class'] = f"{current_classes} {COMMON_INPUT_CLASSES}".strip()
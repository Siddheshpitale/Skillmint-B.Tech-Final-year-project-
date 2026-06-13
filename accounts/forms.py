from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.utils import timezone
from .models import CustomUser, DEPARTMENT_CHOICES

COLLEGE_EMAIL_DOMAIN = '@ycce.in'
COURSE_DURATION = 4


def validate_college_email(email):
    email = email.strip().lower()

    if not email.endswith(COLLEGE_EMAIL_DOMAIN):
        raise forms.ValidationError(
            f'Only YCCE college email addresses ({COLLEGE_EMAIL_DOMAIN}) are allowed.'
        )

    username_part = email.split('@')[0]

    if len(username_part) < 2 or not username_part[:2].isdigit():
        raise forms.ValidationError(
            'Invalid email format. Your email must start with your 2-digit admission year '
            '(e.g. 21070001@ycce.in for 2021 batch).'
        )

    admission_yy     = int(username_part[:2])
    admission_year   = 2000 + admission_yy
    seventh_sem_year = admission_year + 3
    eighth_sem_year  = admission_year + 4
    current_year     = timezone.now().year

    if current_year < seventh_sem_year:
        years_remaining = seventh_sem_year - current_year
        raise forms.ValidationError(
            f'Registration is only open for final year students (7th & 8th semester). '
            f'You were admitted in {admission_year}. '
            f'You will be eligible to register in {seventh_sem_year} (7th semester). '
            f'{years_remaining} year(s) remaining.'
        )

    if current_year > eighth_sem_year:
        raise forms.ValidationError(
            f'This email belongs to the {admission_year} batch which passed out in {eighth_sem_year}. '
            f'Please contact the T&P office if this is an error.'
        )

    return email, admission_year


class StudentRegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=30, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'First Name', 'class': 'form-input'})
    )
    last_name = forms.CharField(
        max_length=30, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Last Name', 'class': 'form-input'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'College Email (e.g. 21070001@ycce.in)',
            'class': 'form-input'
        })
    )
    department = forms.ChoiceField(
        choices=[('', 'Select Your Department')] + list(DEPARTMENT_CHOICES),
        required=True,
        widget=forms.Select(attrs={'class': 'form-input'})
    )
    phone = forms.CharField(
        max_length=15, required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Phone (optional)', 'class': 'form-input'})
    )

    class Meta:
        model = CustomUser
        fields = (
            'username', 'first_name', 'last_name',
            'email', 'department', 'phone',
            'password1', 'password2'
        )
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'Username', 'class': 'form-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget = forms.PasswordInput(
            attrs={'placeholder': 'Password', 'class': 'form-input'}
        )
        self.fields['password2'].widget = forms.PasswordInput(
            attrs={'placeholder': 'Confirm Password', 'class': 'form-input'}
        )
        for field in self.fields.values():
            field.help_text = None

    def clean_email(self):
        email = self.cleaned_data.get('email', '')
        validated_email, admission_year = validate_college_email(email)
        self._admission_year = admission_year
        return validated_email

    def clean_department(self):
        dept = self.cleaned_data.get('department', '')
        if not dept:
            raise forms.ValidationError('Please select your department.')
        return dept

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role           = 'student'
        user.email          = self.cleaned_data['email']
        user.phone          = self.cleaned_data.get('phone', '')
        user.department     = self.cleaned_data.get('department', '')
        user.admission_year = getattr(self, '_admission_year', None)
        if commit:
            user.save()
        return user


class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'Username', 'class': 'form-input', 'autofocus': True
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Password', 'class': 'form-input'})
    )
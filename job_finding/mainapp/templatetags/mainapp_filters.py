# job_finding/mainapp/templatetags/mainapp_filters.py

from django import template

register = template.Library()

@register.filter
def replace(value, arg):
    """
    Replaces all occurrences of a substring with another string.
    Usage: {{ value|replace:"old_string,new_string" }}
    Example: {{ "hello_world"|replace:"_, " }} becomes "hello world"
    """
    if isinstance(value, str) and isinstance(arg, str) and ',' in arg:
        parts = arg.split(',', 1) # Split only on the first comma
        old_str = parts[0]
        new_str = parts[1]
        return value.replace(old_str, new_str)
    return value # Return original value if arguments are not as expected

@register.filter
def split(value, arg):
    """
    Splits a string by a given argument and returns a list.
    Usage: {{ value|split:"/" }}
    """
    if isinstance(value, str):
        return value.split(arg)
    return value

@register.filter
def filename(value):
    """
    Extracts the filename from a FileField's name.
    Usage: {{ job_seeker.resume.name|filename }}
    Handles both forward (/) and backward (\) slashes to get the actual filename.
    """
    if value:
        # First split by forward slash, then by backward slash
        return value.split('/')[-1].split('\\')[-1]
    return ""
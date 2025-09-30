from django import template

register = template.Library()

@register.filter
def replace_underscores_with_spaces(value):
    """
    Replaces underscores with spaces in a string.
    """
    return value.replace('_', ' ')

@register.simple_tag(takes_context=True)
def remove_page_param(context): # Changed: 'url_params' argument removed
    """
    Removes the 'page' parameter from a URL query string.
    Useful for pagination links when other filters are active.
    """
    query_dict = context['request'].GET.copy()
    if 'page' in query_dict:
        del query_dict['page']
    # If there are no other parameters left, return an empty string
    # otherwise, return the URL encoded string.
    return query_dict.urlencode()

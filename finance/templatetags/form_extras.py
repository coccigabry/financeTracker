from django import template
from django.utils.html import format_html

register = template.Library()

@register.filter(name='add_class')
def add_class(field, css):
    """Add a CSS class (or classes) to a form field's widget attrs."""
    try:
        existing = field.field.widget.attrs.get('class', '')
        classes = (existing + ' ' + css).strip()
        return field.as_widget(attrs={'class': classes})
    except Exception:
        return field

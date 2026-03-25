"""
Ensure forms render with proper CSS classes.
"""
from django import forms


def add_form_css(form):
    """Add CSS classes to all form fields."""
    for field in form.fields.values():
        widget = field.widget
        current_classes = widget.attrs.get('class', '')
        if isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs['class'] = f'{current_classes} form-control'.strip()
        elif isinstance(widget, forms.CheckboxInput):
            widget.attrs['class'] = f'{current_classes} form-check-input'.strip()
        elif isinstance(widget, (forms.Textarea,)):
            widget.attrs['class'] = f'{current_classes} form-control'.strip()
        else:
            widget.attrs['class'] = f'{current_classes} form-control'.strip()
    return form

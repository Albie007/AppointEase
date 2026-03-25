"""
Custom middleware for session and cache hardening.
"""
from django.utils.cache import patch_cache_control


class DisableCacheForAuthenticatedMiddleware:
    """
    Prevent browser caching for authenticated page responses.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if getattr(request, 'user', None) is not None and request.user.is_authenticated:
            patch_cache_control(
                response,
                no_cache=True,
                no_store=True,
                must_revalidate=True,
                private=True,
                max_age=0,
            )
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'

        return response

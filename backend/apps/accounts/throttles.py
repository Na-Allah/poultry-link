from rest_framework.throttling import ScopedRateThrottle


class IdentifierScopedThrottle(ScopedRateThrottle):
    def get_cache_key(self, request, view):
        identifier = ""
        if hasattr(request, "data"):
            identifier = str(
                request.data.get("identifier")
                or request.data.get("email")
                or request.data.get("phone")
                or ""
            )
        ident = identifier.strip().lower()
        ident_scope = ident or self.get_ident(request)
        return self.cache_format % {
            "scope": getattr(view, "throttle_scope", "login"),
            "ident": ident_scope,
        }

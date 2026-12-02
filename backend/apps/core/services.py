from django.core.cache import cache

from .models import PlatformSetting

_CACHE_TTL = 60
_MISSING = object()


def get_platform_setting(key: str, default=None):
    cache_key = f"platform_setting:{key}"
    cached = cache.get(cache_key, _MISSING)
    if cached is not _MISSING:
        return cached
    value = PlatformSetting.objects.filter(key=key).values_list("value", flat=True).first()
    value = default if value is None else value
    cache.set(cache_key, value, _CACHE_TTL)
    return value


def set_platform_setting(key: str, value, *, description: str = "", is_public: bool = False):
    obj, _ = PlatformSetting.objects.update_or_create(
        key=key, defaults={"value": value, "description": description, "is_public": is_public}
    )
    cache.delete(f"platform_setting:{key}")
    return obj

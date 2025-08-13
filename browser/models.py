from django.db import models
from django.conf import settings


class BrowserBaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    modified_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


PROXY_TYPES = (
    ("none", "None"),
    ("HTTP", "HTTP"),
    ("HTTPS", "HTTPS"),
    ("Socks4", "Socks4"),
    ("Socks5", "Socks5"),
)


class BrowserTag(BrowserBaseModel):
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="name")
    slug = models.CharField(max_length=100, null=True, unique=True, verbose_name="slug")

    def __str__(self):
        return self.name


BROWSE_TYPES = (
    ('Chrome', 'Chrome'),
    ('Firefox', 'Firefox'),
)


class FingerBrowser(BrowserBaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="User")
    firebase_id = models.CharField(max_length=255, null=True, blank=True, verbose_name="Firebase id")
    proxy_type = models.CharField(max_length=20, choices=PROXY_TYPES,  null=True, blank=True, verbose_name="Proxy type")
    proxy_ip = models.CharField(max_length=50, null=True, blank=True, verbose_name="Proxy ip")
    proxy_port = models.CharField(max_length=15, null=True, blank=True, verbose_name="Proxy port")
    proxy_user = models.CharField(max_length=255, null=True, blank=True, verbose_name="Proxy user")
    proxy_pass = models.CharField(max_length=255, null=True, blank=True, verbose_name="Proxy pass")
    profile_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Profile name")
    browser_type = models.CharField(max_length=20, choices=BROWSE_TYPES, verbose_name="Browser type")
    finger_info = models.JSONField(verbose_name="Finger info")
    webgl = models.CharField(max_length=255, null=True, blank=True, verbose_name="WebGL")
    assigned_users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="finger_browser_assigned_users",
                                            verbose_name="Assigned users")
    tags = models.ManyToManyField(BrowserTag, blank=True, related_name="browser_tags", verbose_name="Tags")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")

    def __str__(self):
        return self.profile_name

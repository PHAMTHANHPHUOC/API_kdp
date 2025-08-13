from django.db import models


class ResourcesBaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    modified_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


PROXY_TYPES = (
    ("HTTP", "HTTP"),
    ("HTTPS", "HTTPS"),
    ("Socks5", "Socks5"),
)
PROXY_STATUS = (
    ("live", "Live"),
    ("die", "Die"),
)

MAIL_STATUS = (
    ("live", "Live"),
    ("die", "Die"),
    ("verifying", "Verifying"),
)


class Supplier(ResourcesBaseModel):
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="name")
    phone = models.CharField(max_length=50, null=True, blank=True, verbose_name="Phone")
    address = models.CharField(max_length=50, null=True, blank=True, verbose_name="Address")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")

    def __str__(self):
        return self.name


class ProxyService(ResourcesBaseModel):
    supplier = models.ForeignKey(Supplier, null=True, verbose_name="Supplier", on_delete=models.SET_NULL)
    ip = models.CharField(max_length=50, null=True, blank=True, verbose_name="Ip")
    port = models.CharField(max_length=15, null=True, blank=True, verbose_name="Port")
    username = models.CharField(max_length=255, null=True, blank=True, verbose_name="Username")
    password = models.CharField(max_length=255, null=True, blank=True, verbose_name="Password")
    city = models.CharField(max_length=255, null=True, blank=True, verbose_name="City")
    region = models.CharField(max_length=255, null=True, blank=True, verbose_name="Region")
    country = models.CharField(max_length=255, null=True, blank=True, verbose_name="Country")
    timezone = models.CharField(max_length=255, null=True, blank=True, verbose_name="Timezone")
    type = models.CharField(max_length=20, choices=PROXY_TYPES, null=True, blank=True, verbose_name="Type")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")
    total_kdp_account = models.PositiveIntegerField(default=0, verbose_name="Total kdp account")
    status = models.CharField(max_length=100, default="live", choices=PROXY_STATUS, verbose_name="status")
    proxy_info = models.JSONField(null=True, blank=True, verbose_name="Proxy Info")

    def __str__(self):
        return self.ip


class MailService(ResourcesBaseModel):
    supplier = models.ForeignKey(Supplier, null=True, verbose_name="Supplier", on_delete=models.SET_NULL)
    username = models.CharField(max_length=255, null=True, blank=True, verbose_name="Username")
    password = models.CharField(max_length=255, null=True, blank=True, verbose_name="Password")
    mail_2fa = models.CharField(max_length=255, null=True, blank=True, verbose_name="Mail 2FA")
    type = models.CharField(max_length=50, null=True, blank=True, verbose_name="Type")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")
    recovery = models.CharField(max_length=255, null=True, blank=True, verbose_name="Recovery")
    team = models.ForeignKey(to='kdp.KDPTEAM', null=True, blank=True, verbose_name="KDP Team",
                             on_delete=models.SET_NULL)
    kdp_account = models.ForeignKey(to='kdp.KDPAccount', null=True, blank=True, verbose_name="KDP Account",
                                    on_delete=models.SET_NULL)
    status = models.CharField(max_length=100, default="live", choices=MAIL_STATUS, verbose_name="Status")
    scan_status = models.CharField(max_length=255, null=True, blank=True, verbose_name="Scan Status")

    def __str__(self):
        return self.username


class InfoService(ResourcesBaseModel):
    supplier = models.ForeignKey(Supplier, null=True, verbose_name="Supplier", on_delete=models.SET_NULL)
    name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Name")
    city = models.CharField(max_length=255, null=True, blank=True, verbose_name="City")
    address = models.CharField(max_length=255, null=True, blank=True, verbose_name="Address")
    state = models.CharField(max_length=255, null=True, blank=True, verbose_name="State")
    zipcode = models.CharField(max_length=255, null=True, blank=True, verbose_name="zipcode")
    ssn = models.CharField(max_length=255, null=True, blank=True, verbose_name="SSN")
    phone = models.CharField(max_length=50, null=True, blank=True, verbose_name="Phone")
    dob = models.DateField(null=True, blank=True, verbose_name="DOB")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")

    def __str__(self):
        return self.ssn

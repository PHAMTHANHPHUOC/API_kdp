from django.db import models
from django.conf import settings


class FBaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    modified_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


FINANCE_PROVIDERS = (
    ("payoneer", "Payoneer"),
    ("pingpong", "Pingpong"),
    ("lian_lian", "Lian Lian")
)

FINANCE_TYPES = (
    ("active", "active"),
    ("suspend", "suspend"),
)


class FService(FBaseModel):
    email = models.CharField(max_length=100, verbose_name="Email")
    password = models.CharField(max_length=100, null=True, blank=True, verbose_name="Password")
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="Name")
    provider = models.CharField(max_length=100, choices=FINANCE_PROVIDERS, verbose_name="Provider")
    status = models.CharField(max_length=100, choices=FINANCE_TYPES, default="active", verbose_name="Status")
    configs = models.JSONField(null=True, blank=True, default=dict, verbose_name="Config")
    used_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Used by")

    def __str__(self):
        return f"{self.provider}| {self.email}"


class ReceivingBank(FBaseModel):
    service = models.ForeignKey(FService, null=True, verbose_name="Service", on_delete=models.SET_NULL)
    currency = models.CharField(max_length=50, null=True, blank=True, verbose_name="Currency")
    bank_name = models.CharField(max_length=150, null=True, blank=True, verbose_name="Bank name")
    bank_address = models.CharField(max_length=250, null=True, blank=True, verbose_name="Bank address")
    routing = models.CharField(max_length=50, null=True, blank=True, verbose_name="Routing")
    bank_number = models.CharField(max_length=50, null=True, blank=True, verbose_name="Bank number")
    bank_type = models.CharField(max_length=50, null=True, blank=True, verbose_name="Bank type")
    beneficiary_name = models.CharField(max_length=100, null=True, blank=True, verbose_name="Beneficiary Name")
    bank_country = models.CharField(max_length=100, null=True, blank=True, verbose_name="Country")
    iban = models.CharField(max_length=50, null=True, blank=True, verbose_name="IBAN")
    bic = models.CharField(max_length=50, null=True, blank=True, verbose_name="BIC")
    kdp_accounts = models.ManyToManyField(to='kdp.KDPAccount', blank=True, verbose_name="KDP accounts")
    total_kdp_account = models.SmallIntegerField(default=0, verbose_name="Total kdp account")

    def __str__(self):
        return self.bank_number


CARD_TYPES = (
    ("physical", "Physical"),
    ("virtual", "Virtual")
)


class Card(FBaseModel):
    type = models.CharField(max_length=100, choices=CARD_TYPES, verbose_name="Type")
    service = models.ForeignKey(FService, null=True, blank=True, verbose_name="Service", on_delete=models.SET_NULL)
    card_number = models.CharField(max_length=100, null=True, blank=True, verbose_name="Card number")
    expired_date = models.CharField(max_length=50, null=True, blank=True, verbose_name="Expired date")
    cvv = models.CharField(max_length=50, null=True, blank=True, verbose_name="CVV")
    name_on_card = models.CharField(max_length=150, null=True, blank=True, verbose_name="Name on card")
    state = models.CharField(max_length=50, null=True, blank=True, verbose_name="State")

    def __str__(self):
        return self.card_number


TRANSACTION_TYPES = (
    ("unknown", "Unknown"),
    ("kdp", "KDP"),
)

TRANSACTION_STATUS = (
    ("pending", "Pending"),
    ("completed", "Completed"),
    ("canceled", "Canceled"),
    ("success", "Success"),
)


class Transaction(FBaseModel):
    code = models.CharField(max_length=100, null=True, blank=True, verbose_name='Code')
    service = models.ForeignKey(FService, null=True, verbose_name="Service", on_delete=models.SET_NULL)
    bank = models.ForeignKey(ReceivingBank, null=True, verbose_name="Bank", on_delete=models.SET_NULL)
    received_at = models.DateField(verbose_name='Received at')
    description = models.CharField(max_length=255, null=True, blank=True, verbose_name='Description')
    amount = models.FloatField(verbose_name="Amount")
    currency = models.CharField(max_length=25, null=True, blank=True, verbose_name='Currency')
    status = models.CharField(max_length=100, choices=TRANSACTION_STATUS, verbose_name="Status")
    type = models.CharField(max_length=100, default="unknown", choices=TRANSACTION_TYPES, verbose_name="Type")
    kdp_account = models.ForeignKey(to='kdp.KDPAccount', null=True, blank=True, verbose_name="KDP account",
                                    on_delete=models.SET_NULL)

    def __str__(self):
        return self.code


TRANSACTION_UPLOAD_STATUS = (
    ('pending', 'Pending'),
    ('analyzed', 'Analyzed'),
    ('error', 'Error')
)


class TransactionUpload(FBaseModel):
    service = models.ForeignKey(FService, null=True, blank=True, verbose_name="Service", on_delete=models.SET_NULL)
    upload_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Upload name")
    upload_file = models.FileField(null=True, blank=True, verbose_name="Upload file")
    upload_size = models.FloatField(null=True, blank=True, verbose_name="Size")
    status = models.CharField(max_length=100, default='pending', choices=TRANSACTION_UPLOAD_STATUS,
                              verbose_name="status")
    note = models.TextField(null=True, blank=True, verbose_name="Note")

    def __str__(self):
        return str(self.pk)
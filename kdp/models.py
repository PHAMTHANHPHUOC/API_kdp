from django.db import models
from django.conf import settings
from browser.models import FingerBrowser
from finance.models import Transaction


class KDPBaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    modified_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class KDPTag(KDPBaseModel):
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="name")
    slug = models.CharField(max_length=100, null=True, blank=True, verbose_name="slug")

    def __str__(self):
        return self.name


class KDPCriteriaTag(KDPBaseModel):
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="name")
    slug = models.CharField(max_length=100, null=True, blank=True, verbose_name="slug")

    def __str__(self):
        return self.name


class KDPProductTag(KDPBaseModel):
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="name")
    slug = models.CharField(max_length=100, null=True, blank=True, verbose_name="slug")
    description = models.CharField(max_length=255, null=True, blank=True, verbose_name="Description")

    def __str__(self):
        return self.name


KDP_STATUS = (
    ("active", "Active"),
    ("verifying", "Verifying"),
    ("suspended", "Suspended"),
    ("locked", "Locked"),
    ("closed", "Closed"),
    ("terminated", "Terminated"),
)

PRODUCT_STATUS = (
    ("live", "Live"),
    ("die", "Die")
)


class KDPAccount(KDPBaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, verbose_name="User")
    browser = models.ForeignKey(FingerBrowser, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Browser")
    username = models.CharField(max_length=255, verbose_name="Username")
    password = models.CharField(max_length=255, verbose_name="Password")
    google_2fa = models.CharField(max_length=255, null=True, blank=True, verbose_name="Google 2FA")
    status = models.CharField(max_length=255, default="active", choices=KDP_STATUS,
                              verbose_name="status")
    download_sale_version = models.SmallIntegerField(default=0, verbose_name="Download sale version")
    download_sale_at = models.DateField(null=True, blank=True, verbose_name="Download Sale At")
    last_payment_at = models.DateField(null=True, blank=True, verbose_name="Last Payment At")
    last_order_at = models.DateField(null=True, blank=True, verbose_name="Last Order At")
    tags = models.ManyToManyField(KDPTag, related_name="kdp_account_tags", verbose_name="Tags")
    criteria_tags = models.ManyToManyField(KDPCriteriaTag, related_name="kdp_account_criteria_tags",
                                           verbose_name="Criteria Tags")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")
    bank_number = models.CharField(max_length=50, null=True, blank=True, verbose_name="Bank Number")
    assigned_users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="kdp_assigned_users",
                                            verbose_name="Assigned users")
    phone = models.CharField(max_length=50, null=True, blank=True, verbose_name="Phone")
    bod = models.DateField(null=True, blank=True, verbose_name="BOD")
    total_order = models.SmallIntegerField(default=0, verbose_name="Total Order")
    total_units_sold = models.SmallIntegerField(default=0, verbose_name="Total Units Sold")
    total_royalty = models.FloatField(default=0, verbose_name="Total Royalty")
    team = models.ForeignKey(to='KDPTeam', null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Team")
    auto_version = models.SmallIntegerField(default=0, verbose_name="Auto version")
    total_payment_paid = models.FloatField(null=True, blank=True, verbose_name="Payment paid")
    units_payment_paid = models.SmallIntegerField(default=0, verbose_name="Units paid")
    total_payment_pending = models.FloatField(null=True, blank=True, verbose_name="Payment pending")
    units_payment_pending = models.SmallIntegerField(default=0, verbose_name="Units pending")
    total_payment_failed = models.FloatField(null=True, blank=True, verbose_name="Payment failed")
    units_payment_failed = models.SmallIntegerField(default=0, verbose_name="Units failed")
    amazon_id = models.CharField(max_length=50, null=True, blank=True, verbose_name="Amazon ID")
    bank_country = models.CharField(max_length=150, null=True, blank=True, verbose_name="Bank country")
    bank_ending = models.CharField(max_length=10, null=True, blank=True, verbose_name="Bank ending")
    full_name = models.CharField(max_length=225, null=True, blank=True, verbose_name="Full name")
    is_care = models.BooleanField(default=False, verbose_name="Is care")
    finance_bank = models.ForeignKey(to='finance.ReceivingBank', null=True, blank=True, on_delete=models.SET_NULL,
                                     verbose_name="Finance bank")
    daily_date = models.DateField(null=True, blank=True, verbose_name="Daily Date")
    email_forward = models.CharField(max_length=150, null=True, blank=True, verbose_name="Email Forward")
    date_die = models.DateField(null=True, blank=True, verbose_name="Date Die")
    last_date_order = models.DateField(null=True, blank=True, verbose_name="Last Date Order")
    finance_status = models.CharField(max_length=255, null=True, blank=True, verbose_name="Finance Status")
    activity_status = models.JSONField(null=True, blank=True, verbose_name="Activity Status")
    total_units_sold_all_time = models.SmallIntegerField(
        null=True, blank=True, default=0, verbose_name="Total Units Sold All Time"
    )
    total_units_sold_3m = models.SmallIntegerField(
        null=True, blank=True, default=0, verbose_name="Total Units Sold 3 Months"
    )
    total_units_sold_6m = models.SmallIntegerField(
        null=True, blank=True, default=0, verbose_name="Total Units Sold 6 Months"
    )
    total_units_sold_12m = models.SmallIntegerField(
        null=True, blank=True, default=0, verbose_name="Total Units Sold 12 Months"
    )
    country = models.CharField(max_length=255, null=True, blank=True, verbose_name="Country")
    state = models.CharField(max_length=255, null=True, blank=True, verbose_name="State")
    latest_download_sale_date = models.DateTimeField(null=True, blank=True, verbose_name="Latest Download Sale Date")
    tnm_finger_info = models.JSONField(null=True, blank=True, verbose_name="TNM Finger Info")
    gpm_finger_info = models.JSONField(null=True, blank=True, verbose_name="GPM Finger Info")

    @property
    def kdpproductpublish_count(self):
        return self.kdpproductpublish_set.count()

    @property
    def latest_download_sale(self):
        return self.kdpdownloadsale_set.order_by("-created_at").first()

    def __str__(self):
        return self.username


class KDPBookType(KDPBaseModel):
    type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Type")
    sub_type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Sub Type")
    code = models.CharField(max_length=100, null=True, blank=True, verbose_name="Code")

    def __str__(self):
        return f"{self.code}"


class KDPNiche(KDPBaseModel):
    niche = models.CharField(max_length=100, null=True, blank=True, verbose_name="Niche")
    sub_niche = models.CharField(max_length=100, null=True, blank=True, verbose_name="Sub Niche")
    code = models.CharField(max_length=100, null=True, blank=True, verbose_name="Code")

    def __str__(self):
        return f"{self.code}"
    
    def save(self, *args, **kwargs):
        if not self.pk and not self.code:
            if self.niche and self.sub_niche:
                self.code = f"{self.niche}-{self.sub_niche}"
            elif self.niche:
                self.code = f"{self.niche}-{self.niche}"
        super().save(*args, **kwargs)


PRODUCT_AGES = (
    ('none', 'None'),
    ('kids', 'Kids'),
    ('teens', 'Teens'),
    ('adults', 'Adults'),
    ('all_ages', 'All Ages'),
)

TRADEMARK_LEVEL = (
    ('none', 'None'),
    ('mj', 'Artist/MJ'),
    ('ntm', 'NTM'),
    ('tm', 'TM'),
    ('htm', 'HTM'),
)


class KDPProduct(KDPBaseModel):
    title = models.CharField(max_length=255, null=True, blank=True, verbose_name="Title")
    author = models.CharField(max_length=255, null=True, blank=True, verbose_name="Author")
    asin = models.CharField(max_length=100, null=True, blank=True, verbose_name="Asin")
    isbn = models.CharField(max_length=100, null=True, blank=True, verbose_name="ISBN")
    image_url = models.URLField(max_length=1000, null=True, blank=True, verbose_name="ISBN")
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    tags = models.ManyToManyField(KDPProductTag, related_name="kdp_product_tags", verbose_name="Tags")
    total_units_sold = models.SmallIntegerField(default=0, verbose_name="Total Units Sold")
    total_royalty = models.FloatField(default=0, verbose_name="Total Royalty")
    related_users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="product_related_users",
                                           verbose_name="Related users")
    type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Type")
    publish_date = models.DateField(verbose_name="Publish Date", null=True, blank=True)
    status = models.CharField(max_length=100, default="live", choices=PRODUCT_STATUS, verbose_name="status")
    book_type = models.ForeignKey(KDPBookType, null=True, on_delete=models.SET_NULL, verbose_name="Book Type")
    niche = models.ForeignKey(KDPNiche, null=True, on_delete=models.SET_NULL, verbose_name="Niche")
    ages = models.CharField(max_length=100, default="all_ages", choices=PRODUCT_AGES, verbose_name="Ages")
    trademark_level = models.CharField(max_length=100, default="None", choices=TRADEMARK_LEVEL,
                                       verbose_name="Trademark Level")
    idea = models.CharField(max_length=255, null=True, blank=True, verbose_name="Idea")

    def __str__(self):
        return f"{self.asin} | {self.title}"


class KDPOrder(KDPBaseModel):
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    kdp_product = models.ForeignKey(KDPProduct, null=True, on_delete=models.SET_NULL, verbose_name="Product")
    ordered_at = models.DateField(verbose_name="Ordered at")
    marketplace = models.CharField(max_length=100, null=True, blank=True, verbose_name="Marketplace")
    units_sold = models.SmallIntegerField(default=0, verbose_name="Units sold")
    units_refunded = models.SmallIntegerField(default=0, verbose_name="Units refunded")
    transaction_type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Transaction type")
    listing_price = models.FloatField(verbose_name="Listing price")
    offer_price = models.FloatField(verbose_name="Offer price")
    manufacturing_cost = models.FloatField(verbose_name="Manufacturing cost")
    currency = models.CharField(max_length=20, verbose_name="Currency")
    royalty = models.FloatField(verbose_name="Royalty")
    currency_payment = models.CharField(max_length=20, verbose_name="Currency Payment", null=True, blank=True)
    rate_payment = models.FloatField(verbose_name="FX rate", null=True, blank=True)
    price_payment = models.FloatField(verbose_name="Price Payment", null=True, blank=True)
    order_number = models.CharField(max_length=50, verbose_name="Order number")  # asin + order_date + marketplace

    def __str__(self):
        return self.order_number


class KDPSale(KDPBaseModel):
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    kdp_product = models.ForeignKey(KDPProduct, null=True, on_delete=models.SET_NULL, verbose_name="Product") # Remove this later
    kdp_product_publish = models.ForeignKey(to="KDPProductPublish", null=True, on_delete=models.SET_NULL, verbose_name="Product Publish")
    ordered_at = models.DateField(verbose_name="Ordered at")
    marketplace = models.CharField(max_length=100, null=True, blank=True, verbose_name="Marketplace")
    units_sold = models.SmallIntegerField(default=0, verbose_name="Units sold")
    units_refunded = models.SmallIntegerField(default=0, verbose_name="Units refunded")
    transaction_type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Transaction type")
    listing_price = models.FloatField(verbose_name="Listing price")
    offer_price = models.FloatField(verbose_name="Offer price")
    manufacturing_cost = models.FloatField(verbose_name="Manufacturing cost")
    currency = models.CharField(max_length=20, verbose_name="Currency")
    royalty = models.FloatField(verbose_name="Royalty")
    currency_payment = models.CharField(max_length=20, verbose_name="Currency Payment", null=True, blank=True)
    rate_payment = models.FloatField(verbose_name="FX rate", null=True, blank=True)
    price_payment = models.FloatField(verbose_name="Price Payment", null=True, blank=True)
    order_number = models.CharField(max_length=50, verbose_name="Order number")  # asin + royalty_date + marketplace

    def __str__(self):
        return self.order_number


KDP_PAYMENT_STATUS = (
    ("Paid", "Paid"),
    ("Failed", "Failed"),
    ("Pending", "Pending"),
    ("Resolved", "Resolved"),
    ("Freeze", "Freeze"),
    ("Appeal", "Appeal"),
)

KDP_FINANCE_STATUS = (
    ("pending", "Pending"),
    ("approved", "Approved"),
)


class KDPPayment(KDPBaseModel):
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    payment_number = models.CharField(max_length=100, null=True, blank=True, verbose_name="Payment number")
    marketplace = models.CharField(max_length=100, null=True, blank=True, verbose_name="Marketplace")
    sale_period_start = models.DateField(verbose_name="Sale period start")
    sale_period_end = models.DateField(verbose_name="Sale period end")
    payment_date = models.DateField(verbose_name="Payment date")
    method = models.CharField(max_length=100, null=True, blank=True, verbose_name="method")
    currency = models.CharField(max_length=20, verbose_name="Currency")
    tax = models.FloatField(verbose_name="Tax")
    accrued_royalty = models.FloatField(verbose_name="Accrued Royalty")
    adjustments = models.FloatField(verbose_name="Adjustment")
    net_earnings = models.FloatField(verbose_name="Adjustment")
    source = models.CharField(max_length=100, null=True, blank=True, verbose_name="Source")
    fx_rate = models.FloatField(verbose_name="FX rate")
    currency_rate = models.CharField(max_length=20, null=True, blank=True, verbose_name="Currency Rate")
    payout_amount = models.FloatField(verbose_name="Payout amount")
    status = models.CharField(max_length=100, choices=KDP_PAYMENT_STATUS,
                              verbose_name="status")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")
    finance_status = models.CharField(max_length=100, default="pending", choices=KDP_FINANCE_STATUS,
                                      verbose_name="Finance Status")
    finance_transaction = models.ForeignKey(Transaction, null=True, blank=True, on_delete=models.SET_NULL,
                                            verbose_name="Transaction")
    is_care = models.BooleanField(default=False, verbose_name="Is care")

    def __str__(self):
        return self.payment_number


KDP_DOWNLOAD_SALE_STATUS = (
    ('pending', 'Pending'),
    ('analyzed', 'Analyzed')
)


class KDPDownloadSale(KDPBaseModel):
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    sale_csv_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Sale csv name")
    sale_csv = models.FileField(null=True, blank=True, verbose_name="Sale csv")
    payment_csv = models.FileField(null=True, blank=True, verbose_name="Payment csv")
    payment_csv_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Payment csv name")
    download_sale_version = models.IntegerField(default=0, verbose_name="Download sale version")
    status = models.CharField(max_length=100, default='pending', choices=KDP_DOWNLOAD_SALE_STATUS,
                              verbose_name="status")
    sale_json_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Sale json name")
    sale_json = models.JSONField(null=True, blank=True, verbose_name="Sale json")
    payment_json_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Payment json name")
    payment_json = models.JSONField(null=True, blank=True, verbose_name="Payment json")


KDP_DOWNLOAD_SALE_LOG_STATUS = (
    ("unknown", "Unknown"),
    ("analyze", "Analyze CSV"),
    ("Download sale", "Download sale"),
    ("get_amazon", "Get Amazon"),
    ("Change pass", "Change pass"),
    ("Get info Amazon", "Get info Amazon"),
    ("download_product", "Download Product"),
)


class KDPDownloadSaleLog(KDPBaseModel):
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    log = models.TextField(null=True, blank=True, verbose_name="Log")
    type = models.CharField(max_length=100, default='Unknown', choices=KDP_DOWNLOAD_SALE_LOG_STATUS,
                            verbose_name="type")


KDP_ACTION_HISTORY = (
    ("update", "Update"),
    ("delete", "Delete")
)

KDP_HISTORY_TYPE = (
    ("change_username", "Change Username"),
    ("change_password", "Change Password"),
    ("change_2fa", "Change 2FA"),
    ("change_banknumber", "Change BankNumber"),
    ("change_proxy", "Change Proxy"),
    ("change_phone", "Change Phone"),
    ("change_bod", "Change BOD"),
    ("change_status", "Change Status"),
    ("change_assign_user", "Change Assign User"),
    ("change_daily_date", "Change Daily Date "),
)


class KDPAccountHistory(KDPBaseModel):
    action = models.TextField(max_length=100, default='none', choices=KDP_ACTION_HISTORY, verbose_name="Action")
    edited_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                  verbose_name="Edited By")
    account_kdp = models.CharField(max_length=255, null=True, blank=True, verbose_name="Account KDP")
    type = models.TextField(max_length=100, null=True, blank=True, choices=KDP_HISTORY_TYPE, verbose_name="Type")
    value_old = models.TextField(max_length=255, null=True, blank=True, verbose_name="Value Old")
    value_new = models.TextField(max_length=255, null=True, blank=True, verbose_name="Value New")


class KDPCurrency(KDPBaseModel):
    updated = models.DateField(verbose_name="Updated")
    name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Name Currency")
    currency = models.CharField(max_length=20, null=True, blank=True, verbose_name="Currency")
    rate = models.FloatField(null=True, blank=True, verbose_name="Rate")
    symbol = models.CharField(max_length=20, null=True, blank=True, verbose_name="Symbol")


class KDPEmailForward(KDPBaseModel):
    team = models.ForeignKey(to='KDPTeam', null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Team")
    username = models.CharField(max_length=255, null=True, blank=True, verbose_name="Username")
    password = models.CharField(max_length=255, null=True, blank=True, verbose_name="Password")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")
    date_read = models.DateTimeField(verbose_name="Date Read", null=True, blank=True)
    status = models.CharField(max_length=100, null=True, blank=True, verbose_name="status")

    def __str__(self):
        return self.username


class KDPEmail(KDPBaseModel):
    date = models.DateTimeField(verbose_name="Date")
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Email Name")
    title = models.CharField(max_length=255, null=True, blank=True, verbose_name="Email Title")
    status = models.CharField(max_length=255, null=True, blank=True, verbose_name="Status")
    seen = models.BooleanField(default=False, verbose_name="Seen")
    email_forward = models.ForeignKey(KDPEmailForward, null=True, on_delete=models.SET_NULL,
                                      verbose_name="KDP Email Forward")
    content = models.TextField(null=True, blank=True, verbose_name="Content")
    email_id = models.CharField(max_length=50, null=True, blank=True, verbose_name="Email ID")
    short_content = models.CharField(max_length=255, null=True, blank=True, verbose_name="Short Content")

    def __str__(self):
        if self.email_id is None:
            return ''
        return self.email_id


class KDPTeam(KDPBaseModel):
    name = models.CharField(max_length=100, null=True, blank=True, verbose_name="Team Name")
    code = models.CharField(max_length=100, verbose_name="code")
    config = models.JSONField(null=True, blank=True, verbose_name="Team Config")
    leader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Leader")
    assigned_users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True,
                                            related_name="team_assigned_users", verbose_name="Member")
    note = models.CharField(max_length=255, null=True, blank=True, verbose_name="Note")

    def __str__(self):
        return self.name


class KDPCache(KDPBaseModel):
    name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Name")
    cache = models.TextField(null=True, blank=True, verbose_name="Cache")
    updated = models.DateField(verbose_name="Updated")

    def __str__(self):
        return self.name


class KDPPaymentHistory(KDPBaseModel):
    action = models.CharField(max_length=100, default='none', choices=KDP_ACTION_HISTORY, verbose_name="Action")
    edited_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                  verbose_name="Edited By")
    account_kdp = models.CharField(max_length=255, null=True, blank=True, verbose_name="Account KDP")
    payment_number = models.CharField(max_length=100, null=True, blank=True, verbose_name="Payment number")
    type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Type")
    value_old = models.CharField(max_length=255, null=True, blank=True, verbose_name="Value Old")
    value_new = models.CharField(max_length=255, null=True, blank=True, verbose_name="Value New")

    def __str__(self):
        return self.type


class KDPCustomerCare(KDPBaseModel):
    type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Type")
    reason = models.CharField(max_length=255, null=True, blank=True, verbose_name="Reason")
    content = models.TextField(null=True, blank=True, verbose_name="Content")
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    edited_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                  verbose_name="Edited By")

    def __str__(self):
        return self.type


PRODUCT_PUBLISH_STATUS = (
    ("In review", "In Review"),
    ("Live", "Live"),
    ("Draft", "Draft"),
    ("Blocked", "Blocked"),
    ("Publishing", "Publishing"),
    ("Draft unavailable", "Draft Unavailable"),
    ("Draft unpublished", "Draft Unpublished")
)

KDP_HISTORY_PUBLISH_TYPE = (
    ("change_status", "Change Status"),
    ("change_price", "Change Price"),
    ("change_modified", "Change Modified"),
    ("change_submitted", "Change Submitted"),
    ("change_title", "Change Title"),
)


class KDPProductPublish(KDPBaseModel):
    title = models.CharField(max_length=500, null=True, blank=True, verbose_name="Title")
    author = models.CharField(max_length=255, null=True, blank=True, verbose_name="Author")
    amazon_product_id = models.CharField(max_length=100, null=True, blank=True, verbose_name="Amazon Product ID")
    asin = models.CharField(max_length=100, null=True, blank=True, verbose_name="Asin")
    isbn = models.CharField(max_length=100, null=True, blank=True, verbose_name="ISBN")
    image_url = models.URLField(max_length=1000, null=True, blank=True, verbose_name="Image")
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    tags = models.ManyToManyField(KDPProductTag, related_name="kdp_product_publish_tags", verbose_name="Tags")
    type = models.CharField(max_length=100, null=True, blank=True, verbose_name="Type") # Remove after seeding book type
    status = models.CharField(max_length=100, choices=PRODUCT_PUBLISH_STATUS, verbose_name="Status")
    last_edit_date = models.DateField(verbose_name="Modified on", null=True, blank=True)
    release_date = models.DateField(verbose_name="Submitted on", null=True, blank=True)
    format_book = models.CharField(max_length=100, null=True, blank=True, verbose_name="Format")
    price = models.FloatField(verbose_name="Price", null=True, blank=True)
    currency = models.CharField(max_length=20, verbose_name="Currency", null=True, blank=True)
    
    # Fields from KDPProduct
    publish_date = models.DateField(verbose_name="Publish Date", null=True, blank=True)
    total_units_sold = models.SmallIntegerField(default=0, verbose_name="Total Units Sold")
    total_royalty = models.FloatField(default=0, verbose_name="Total Royalty")
    related_users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="product_publish_related_users", verbose_name="Related users")
    book_type = models.ForeignKey(KDPBookType, null=True, on_delete=models.SET_NULL, verbose_name="Book Type")
    niche = models.ForeignKey(KDPNiche, null=True, on_delete=models.SET_NULL, verbose_name="Niche")
    ages = models.CharField(max_length=100, default="all_ages", choices=PRODUCT_AGES, verbose_name="Ages")
    trademark_level = models.CharField(max_length=100, default="None", choices=TRADEMARK_LEVEL, verbose_name="Trademark Level")
    idea = models.CharField(max_length=255, null=True, blank=True, verbose_name="Idea")

    def __str__(self):
        return f"{self.amazon_product_id} | {self.asin} | {self.title}"


class KDPProductPublishHistory(KDPBaseModel):
    kdp_product_publish = models.ForeignKey(KDPProductPublish, null=True, on_delete=models.SET_NULL,
                                            verbose_name="Product Publish")
    value_old = models.CharField(max_length=255, null=True, blank=True, verbose_name="Value Old")
    value_new = models.CharField(max_length=255, null=True, blank=True, verbose_name="Value New")
    type = models.TextField(max_length=100, null=True, blank=True, choices=KDP_HISTORY_PUBLISH_TYPE,
                            verbose_name="Type")

    def __str__(self):
        return f"{self.type}|{self.value_new}"


class KDPDownloadProductPublish(KDPBaseModel):
    kdp_account = models.ForeignKey(KDPAccount, null=True, on_delete=models.SET_NULL, verbose_name="Account")
    publish_csv_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Publish csv name")
    publish_csv = models.FileField(null=True, blank=True, verbose_name="Publish csv")
    download_publish_version = models.IntegerField(default=0, verbose_name="Download publish version")
    status = models.CharField(max_length=100, default='pending', choices=KDP_DOWNLOAD_SALE_STATUS,
                              verbose_name="status")
    publish_json_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="Publish json name")
    publish_json = models.JSONField(null=True, blank=True, verbose_name="Publish json")

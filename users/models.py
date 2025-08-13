from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _
from django.urls import reverse


DEPARTMENTS = (
    ("none", "None"),
    ("lp", "LP"),
    ("kdp", "KDP"),
    ("bing", "Bing"),
    ("google", "Google"),
    ("support", "Support")
)

ROLES = (
    ("leader", "Leader"),
    ("member", "Member"),
    ("rnd", "RnD"),
    ("publisher", "Publisher"),
    ("designer", "Designer"),
    ("indexer", "Indexer"),
    ("sub_leader", "Sub Leader"),
)


class User(AbstractUser):
    name = models.CharField(_("Name of user"), max_length=255)
    department = models.CharField(max_length=20, null=True, blank=True, choices=DEPARTMENTS, default="none", verbose_name="Department")
    role = models.CharField(max_length=20, choices=ROLES, null=True, blank=True, default="member", verbose_name="Role")
    bod = models.DateField(null=True, blank=True, verbose_name="BOD")
    image = models.FileField(null=True, blank=True, verbose_name="Image")
    permission_cutoff_date = models.DateTimeField(null=True, blank=True, verbose_name="Permission Cutoff Date")

    def get_absolute_url(self):
        return reverse("users:detail", kwargs={"username": self.username})
    
    def save(self, *args, **kwargs):
        if not self.pk and not self.permission_cutoff_date:
            self.permission_cutoff_date = self.date_joined
        super().save(*args, **kwargs)


class ExternalIP(models.Model):
    mac = models.CharField(max_length=100, verbose_name="MAC Address")
    team_name = models.CharField(max_length=100, null=True, blank=True, verbose_name="Team name")
    service = models.CharField(max_length=100, null=True, blank=True, verbose_name="Service")

    def __str__(self):
        return self.mac

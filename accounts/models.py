from django.db import models
from django.contrib.auth.models import User
from farms.models import Farm

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('ADMIN', 'مدیر شرکت'),
        ('FARM_MANAGER', 'مسئول فارم'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='FARM_MANAGER')
    farms = models.ManyToManyField(Farm, blank=True, verbose_name="فارم‌های مجاز")
    phone = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_role_display()}"

    class Meta:
        verbose_name = "پروفایل کاربر"
        verbose_name_plural = "پروفایل کاربران"
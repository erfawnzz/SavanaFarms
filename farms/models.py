from django.db import models
from django.contrib.auth.models import User
import jdatetime

class Farm(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام فارم")
    manager = models.CharField(max_length=100, blank=True, verbose_name="مسئول فارم")
    location = models.CharField(max_length=200, blank=True, verbose_name="موقعیت")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "فارم"
        verbose_name_plural = "فارم‌ها"

class FlockRecord(models.Model):
    STRAIN_CHOICES = [
        ('ROss', 'راس'),
        ('Cobb', 'کاب'),
        ('Arbor', 'آربوراکرز'),
    ]
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='flocks', verbose_name="فارم")
    flock_id = models.CharField(max_length=50, unique=True, blank=True, verbose_name="شناسه دوره")
    start_date = models.DateField(verbose_name="تاریخ شروع")
    end_date = models.DateField(verbose_name="تاریخ پایان", null=True, blank=True)
    strain = models.CharField(max_length=20, choices=STRAIN_CHOICES, verbose_name="سویه")
    chicks_start = models.PositiveIntegerField(verbose_name="تعداد جوجه ریزی")
    chicks_end = models.PositiveIntegerField(verbose_name="تعداد پایان", null=True, blank=True)
    avg_weight_kg = models.FloatField(verbose_name="میانگین وزن (kg)")
    total_feed_kg = models.FloatField(verbose_name="خوراک مصرفی (kg)")
    mortality_count = models.PositiveIntegerField(verbose_name="تلفات (تعداد)")
    mortality_percent = models.FloatField(editable=False, verbose_name="تلفات (%)")
    fcr = models.FloatField(editable=False, verbose_name="ضریب تبدیل خام")
    corrected_fcr = models.FloatField(editable=False, verbose_name="ضریب تبدیل تصحیح شده")
    production_index = models.FloatField(editable=False, verbose_name="شاخص تولید")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="ثبت کننده")
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # محاسبات خودکار
        if self.chicks_start and self.mortality_count:
            self.mortality_percent = (self.mortality_count / self.chicks_start) * 100
        if self.total_feed_kg and self.avg_weight_kg and self.chicks_end:
            self.fcr = self.total_feed_kg / (self.chicks_end * self.avg_weight_kg) if (self.chicks_end and self.avg_weight_kg) else 0
            # فرمول ساده شاخص تولید
            age = (self.end_date - self.start_date).days if self.end_date else 40
            self.production_index = (self.avg_weight_kg * 100) / (self.fcr * age) * self.chicks_end/self.chicks_start if self.fcr else 0
            self.corrected_fcr = self.fcr * 0.98  # نمونه ضریب تصحیح
        if not self.flock_id:
            self.flock_id = f"{jdatetime.date.fromgregorian(date=self.start_date).strftime('%y%m%d')}-{self.farm.id:02d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.farm.name} - {self.flock_id}"

    class Meta:
        verbose_name = "دوره پرورش"
        verbose_name_plural = "دوره‌های پرورش"

class GradeRecord(models.Model):
    GRADE_CHOICES = [('A','A'), ('B','B'), ('C','C'), ('D','D')]
    flock = models.OneToOneField(FlockRecord, on_delete=models.CASCADE, related_name='grade', verbose_name="دوره")
    grade = models.CharField(max_length=1, choices=GRADE_CHOICES, verbose_name="گرید")
    score = models.FloatField(verbose_name="امتیاز")
    bonus_amount = models.BigIntegerField(default=0, verbose_name="پاداش (ریال)")
    notes = models.TextField(blank=True, verbose_name="یادداشت")
    calculated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.flock.flock_id} -> {self.grade}"

class Attachment(models.Model):
    flock = models.ForeignKey(FlockRecord, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='flock_attachments/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    description = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.flock.flock_id} - {self.file.name}"
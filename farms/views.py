from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Avg, Q
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from .models import Farm, FlockRecord, GradeRecord, Attachment
from .forms import FlockRecordForm
from .filters import FlockFilter
from .grading import update_or_create_grade
import openpyxl
import jdatetime

# ------------------------------------------------------------
# Helper: بررسی نقش ادمین
def is_admin(user):
    return user.is_authenticated and hasattr(user, 'profile') and user.profile.role == 'ADMIN'

# ------------------------------------------------------------
# داشبورد اصلی
@login_required
def dashboard(request):
    if is_admin(request.user):
        flocks = FlockRecord.objects.all().order_by('-start_date')
    else:
        allowed_farms = request.user.profile.farms.all()
        flocks = FlockRecord.objects.filter(farm__in=allowed_farms).order_by('-start_date')
    
    context = {
        'flocks': flocks,
        'is_admin': is_admin(request.user),
    }
    return render(request, 'farms/dashboard.html', context)

# ------------------------------------------------------------
# لیست دوره‌ها با فیلتر
@login_required
def flock_list(request):
    if is_admin(request.user):
        queryset = FlockRecord.objects.all()
    else:
        queryset = FlockRecord.objects.filter(farm__in=request.user.profile.farms.all())
    
    filter_obj = FlockFilter(request.GET, queryset=queryset, user=request.user)
    paginator = Paginator(filter_obj.qs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'filter': filter_obj,
        'page_obj': page_obj,
        'is_admin': is_admin(request.user),
    }
    return render(request, 'farms/flock_list.html', context)

# ------------------------------------------------------------
# جزئیات یک دوره
@login_required
def flock_detail(request, pk):
    flock = get_object_or_404(FlockRecord, pk=pk)
    if not is_admin(request.user) and flock.farm not in request.user.profile.farms.all():
        messages.error(request, 'شما دسترسی به این دوره ندارید.')
        return redirect('dashboard')
    return render(request, 'farms/flock_detail.html', {'flock': flock, 'is_admin': is_admin(request.user)})

# ------------------------------------------------------------
# ثبت دوره جدید (فقط ادمین)
@login_required
@user_passes_test(is_admin)
def flock_create(request):
    form = FlockRecordForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        flock = form.save(commit=False)
        flock.created_by = request.user
        flock.save()
        # ذخیره فایل‌های پیوست (اختیاری)
        files = request.FILES.getlist('attachments')
        for f in files:
            Attachment.objects.create(flock=flock, file=f)
        # محاسبه گرید و پاداش
        update_or_create_grade(flock)
        messages.success(request, 'دوره با موفقیت ثبت شد.')
        return redirect('flock_detail', pk=flock.pk)
    
    return render(request, 'farms/flock_form.html', {'form': form, 'is_admin': True})

# ------------------------------------------------------------
# ویرایش دوره (فقط ادمین)
@login_required
@user_passes_test(is_admin)
def flock_edit(request, pk):
    flock = get_object_or_404(FlockRecord, pk=pk)
    form = FlockRecordForm(request.POST or None, request.FILES or None, instance=flock)
    if request.method == 'POST' and form.is_valid():
        flock = form.save()
        # حذف فایل‌های قدیمی در صورت نیاز (اختیاری)
        if request.FILES.getlist('attachments'):
            for f in request.FILES.getlist('attachments'):
                Attachment.objects.create(flock=flock, file=f)
        update_or_create_grade(flock)
        messages.success(request, 'دوره با موفقیت ویرایش شد.')
        return redirect('flock_detail', pk=flock.pk)
    
    return render(request, 'farms/flock_form.html', {'form': form, 'is_admin': True})

# ------------------------------------------------------------
# صفحه تحلیل و نمودارها
@login_required
def analytics(request):
    return render(request, 'farms/analytics.html', {'is_admin': is_admin(request.user)})

# ------------------------------------------------------------
# API برای خلاصه KPI (استفاده در داشبورد)
@login_required
def api_kpi_summary(request):
    if is_admin(request.user):
        flocks = FlockRecord.objects.all()
    else:
        flocks = FlockRecord.objects.filter(farm__in=request.user.profile.farms.all())
    
    avg_weight = flocks.aggregate(Avg('avg_weight_kg'))['avg_weight_kg__avg'] or 0
    avg_fcr = flocks.aggregate(Avg('corrected_fcr'))['corrected_fcr__avg'] or 0
    avg_pi = flocks.aggregate(Avg('production_index'))['production_index__avg'] or 0
    total_loss = flocks.aggregate(Avg('mortality_percent'))['mortality_percent__avg'] or 0
    
    return JsonResponse({
        'avg_weight': round(avg_weight, 2),
        'avg_fcr': round(avg_fcr, 2),
        'avg_pi': round(avg_pi, 0),
        'total_loss_percent': round(total_loss, 1)
    })

# ------------------------------------------------------------
# خروجی اکسل از لیست دوره‌ها (همراه فیلترهای اعمال‌شده)
@login_required
def export_flocks_excel(request):
    if is_admin(request.user):
        queryset = FlockRecord.objects.all()
    else:
        queryset = FlockRecord.objects.filter(farm__in=request.user.profile.farms.all())
    
    # اعمال فیلترهای GET مشابه صفحه لیست
    filter_obj = FlockFilter(request.GET, queryset=queryset, user=request.user)
    flocks = filter_obj.qs
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "دوره‌های پرورش"
    
    headers = ['شناسه دوره', 'فارم', 'تاریخ شروع', 'تاریخ پایان', 'سویه',
               'تعداد جوجه', 'میانگین وزن (kg)', 'خوراک کل (kg)', 'تلفات (تعداد)',
               'تلفات (%)', 'FCR خام', 'FCR تصحیح شده', 'شاخص تولید', 'گرید', 'پاداش (ریال)']
    ws.append(headers)
    
    for f in flocks:
        grade_obj = getattr(f, 'grade', None)
        ws.append([
            f.flock_id,
            f.farm.name,
            f.start_date.strftime('%Y/%m/%d') if f.start_date else '',
            f.end_date.strftime('%Y/%m/%d') if f.end_date else '',
            f.get_strain_display(),
            f.chicks_start,
            f.avg_weight_kg,
            f.total_feed_kg,
            f.mortality_count,
            round(f.mortality_percent, 2) if f.mortality_percent else 0,
            round(f.fcr, 3) if f.fcr else 0,
            round(f.corrected_fcr, 3) if f.corrected_fcr else 0,
            round(f.production_index, 0) if f.production_index else 0,
            grade_obj.grade if grade_obj else '-',
            grade_obj.bonus_amount if grade_obj else 0,
        ])
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="flocks_export.xlsx"'
    wb.save(response)
    return response

# ------------------------------------------------------------
# API برای داده‌های نمودارها
@login_required
def api_chart_data(request):
    if is_admin(request.user):
        flocks = FlockRecord.objects.all().order_by('start_date')[:12]
        farms = Farm.objects.all()
    else:
        allowed_farms = request.user.profile.farms.all()
        flocks = FlockRecord.objects.filter(farm__in=allowed_farms).order_by('start_date')[:12]
        farms = allowed_farms
    
    labels = [f.flock_id for f in flocks]
    pi_values = [float(f.production_index or 0) for f in flocks]
    
    # میانگین FCR برای هر فارم (برای نمودار مقایسه‌ای)
    farm_names = []
    fcr_values = []
    for farm in farms:
        avg_fcr = FlockRecord.objects.filter(farm=farm).aggregate(Avg('corrected_fcr'))['corrected_fcr__avg']
        if avg_fcr is not None:
            farm_names.append(farm.name)
            fcr_values.append(round(avg_fcr, 2))
    
    return JsonResponse({
        'labels': labels,
        'pi_values': pi_values,
        'farm_names': farm_names,
        'fcr_values': fcr_values,
    })
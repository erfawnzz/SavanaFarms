from .models import GradeRecord, FlockRecord

def calculate_grade(flock: FlockRecord):
    """موتور گریدبندی بر اساس KPIها"""
    score = 0
    # شاخص تولید نرمال 300 -> grade A
    if flock.production_index >= 300:
        grade = 'A'
        score = 95
    elif flock.production_index >= 260:
        grade = 'B'
        score = 75
    elif flock.production_index >= 220:
        grade = 'C'
        score = 55
    else:
        grade = 'D'
        score = 35
    # پاداش بر اساس گرید
    bonus_map = {'A': 15000000, 'B': 8000000, 'C': 2000000, 'D': 0}
    bonus = bonus_map[grade]
    return grade, score, bonus

def update_or_create_grade(flock):
    grade, score, bonus = calculate_grade(flock)
    obj, created = GradeRecord.objects.update_or_create(
        flock=flock,
        defaults={'grade': grade, 'score': score, 'bonus_amount': bonus}
    )
    return obj
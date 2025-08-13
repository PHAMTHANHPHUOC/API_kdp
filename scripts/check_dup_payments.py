from kdp.models import KDPPayment
from django.db.models import Count


def run():
    # Query for payment_numbers that appear more than once
    duplicate_payment_numbers = KDPPayment.objects.values('payment_number').annotate(count_id=Count('id')).filter(count_id__gt=1).values_list('payment_number', flat=True)
    
    # Query for KDPPayment instances with payment_number in the list of duplicates
    duplicate_payments = KDPPayment.objects.filter(payment_number__in=duplicate_payment_numbers)

    count = 1
    for payment in duplicate_payments:
        print(f"{count}. {payment.payment_number} - {payment.created_at} - {payment.kdp_account.username} - {payment.kdp_account.auto_version}")
        count += 1
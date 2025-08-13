from kdp.models import KDPPayment
from django.db.models import Count


def run():
    # Query for payment_numbers that appear more than once
    duplicate_payment_numbers = KDPPayment.objects.values('payment_number').annotate(count_id=Count('id')).filter(count_id__gt=1).values_list('payment_number', flat=True)

    count = 1
    
    for payment_number in duplicate_payment_numbers:
        print(f"{count}. {payment_number}")
        duplicate_payments = KDPPayment.objects.filter(payment_number=payment_number).order_by("id")
        
        # Check if all payments are "Paid"
        all_paid = all(payment.status == "Paid" for payment in duplicate_payments)
        
        if all_paid:
            print(f"{count}. {all_paid}")
            # Keep the first payment and delete the rest
            for payment in duplicate_payments[1:]:
                payment.delete()
            
        else:
            print(f"{count}. {all_paid}")
            # Delete payments that are not "Paid"
            for payment in duplicate_payments:
                if payment.status != "Paid":
                    payment.delete()
            
        
        count += 1
                
                
        
                
    
    # # Query for KDPPayment instances with payment_number in the list of duplicates
    # duplicate_payments = KDPPayment.objects.filter(payment_number__in=duplicate_payment_numbers).order_by("id")
    
    # count = 1
    # for payment in duplicate_payments:
    #     if payment.status != "Paid":
            
    #         print(f"{count}. {payment.payment_number} - {payment.status} - {payment.kdp_account.username}")
    #         count += 1
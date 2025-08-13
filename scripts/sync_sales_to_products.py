from kdp.models import KDPProductPublish, KDPSale


def run():
    # Get all KDPSale objects with null kdp_product_publish
    sales_to_update = KDPSale.objects.filter(kdp_product_publish__isnull=True).order_by("-id")
    
    total_sales = sales_to_update.count()
    updated_count = 0
    not_found_count = 0

    for sale in sales_to_update:
        # Extract ASIN from order_number
        asin = sale.order_number.split('|')[0]
        
        try:
            # Try to find the corresponding KDPProductPublish
            product_publish = KDPProductPublish.objects.filter(asin=asin).first()
            
            # Update the sale with the found product_publish
            sale.kdp_product_publish = product_publish
            sale.save()
            
            updated_count += 1
        except KDPProductPublish.DoesNotExist:
            not_found_count += 1
        
        # Optional: Print progress
        if (updated_count + not_found_count) % 1000 == 0:
            print(f"Processed {updated_count + not_found_count} out of {total_sales} | Updated: {updated_count} | Not found: {not_found_count}")

    print(f"Update complete. {updated_count} sales updated, {not_found_count} products not found.")
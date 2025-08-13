from kdp.models import KDPAccount


def should_be_in_gpm(key, value):
    """
    Recursively check if a key/value pair should be in gpm_finger_info
    """
    if key in ["gpm", "gpm_define"]:
        return True

    if isinstance(value, dict):
        return any(should_be_in_gpm(k, v) for k, v in value.items())

    return False


def run():
    # Get all KDP accounts
    kdp_accounts = KDPAccount.objects.all()
    print(f"Found {kdp_accounts.count()} KDP accounts to process")

    # Initialize counters
    processed = 0
    no_browser = 0
    no_finger_info = 0
    with_gpm = 0

    for account in kdp_accounts:
        print(f"\nProcessing account: {account.username}")

        # Get the first associated browser
        browser = account.browser

        if not browser:
            print(f"No browser found for account {account.username}")
            account.tnm_finger_info = None
            account.gpm_finger_info = None
            account.save()
            no_browser += 1
            continue

        finger_info = browser.finger_info

        if not finger_info:
            print(f"No finger info found for account {account.username}'s browser")
            account.tnm_finger_info = None
            account.gpm_finger_info = None
            account.save()
            no_finger_info += 1
            continue

        # Initialize the two result dictionaries
        gpm_finger_info = {}
        tnm_finger_info = {}

        print(f"Processing finger info with {len(finger_info)} top-level keys")

        # Process each top-level key in finger_info
        for key, value in finger_info.items():
            if should_be_in_gpm(key, value):
                gpm_finger_info[key] = value
                print(f"Found GPM-related data in key: {key}")
            else:
                tnm_finger_info[key] = value

        # Set gpm_finger_info to None if empty
        if not gpm_finger_info:
            print("No GPM data found in finger info")
            gpm_finger_info = None
        else:
            with_gpm += 1
            print(f"Found GPM data with {len(gpm_finger_info)} keys")

        # Set tnm_finger_info to None if empty
        if not tnm_finger_info:
            print("No TNM data found in finger info")
            tnm_finger_info = None
        else:
            print(f"Found TNM data with {len(tnm_finger_info)} keys")

        # Update the account
        account.gpm_finger_info = gpm_finger_info
        account.tnm_finger_info = tnm_finger_info
        account.save()
        processed += 1

        print(f"Successfully updated account {account.username}")

    # Print final statistics
    print("\n=== Processing Complete ===")
    print(f"Total accounts processed: {processed}")
    print(f"Accounts with no browser: {no_browser}")
    print(f"Accounts with no finger info: {no_finger_info}")
    print(f"Accounts with GPM data: {with_gpm}")
    print(f"Success rate: {(processed/(kdp_accounts.count()))*100:.2f}%")

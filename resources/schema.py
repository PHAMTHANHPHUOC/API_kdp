from ninja import Schema


class ErrorResponse(Schema):
    message: str

class MailServiceTotalUnitsSoldOut(Schema):
    all_time: int = 0
    last_3_months: int = 0
    last_6_months: int = 0
    last_12_months: int = 0
    
    
class MailServiceUpdateIn(Schema):
    username: str = None
    password: str = None
    mail_2fa: str = None
    type: str = None
    note: str = None
    recovery: str = None
    status: str = None
    scan_status: str = None
    supplier: str = None
    team: str = None
    kdp_account: str = None
    

class MailServiceUpdateOut(Schema):
    username: str = None
    password: str = None
    mail_2fa: str = None
    type: str = None
    note: str = None
    recovery: str = None
    supplier: str = None
    status: str = None
    scan_status: str = None
    team: str = None
    kdp_account: str = None

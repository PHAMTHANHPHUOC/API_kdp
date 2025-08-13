from django.contrib.auth import get_user_model
import traceback
from browser.models import FingerBrowser


User = get_user_model()


assign_users = {
    "lieukk@newmoon.team": ["lieukknewmoon@gmail.com", "tnmt.buidieu@gmail.com"],
    "nhathuynguyen@newmoon.team": ["tnmt.nhathuy@gmail.com", ],
    "hiennguyen@newmoon.team": ["tnmt.hiennguyen@gmail.com", ],
    "rinnguyen@newmoon.team": ["nguyen@dinhlieu.com", "vanrin251298@gmail.com",	"nguyenvanrin11@gmail.com",	"vanrin2512@gmail.com",	"lp.rinnguyen@gmail.com"],
    "Myduyen@newmoon.team": ["tnmt.myduyen@gmail.com", ],
    "tnmt.namblue@newmoon.team": ["tnmt.namblue@newmoon.team", "tnmt.lenam@gmail.com"],
    "blake@newmoon.team": ["tnmt.blake@gmail.com", "lp.blakesmith@gmail.com"],
    "nguyetha@newmoon.team": ["tnmt.nguyetha@gmail.com", ],
    "tanchuong@newmoon.team": ["tnmt.tanchuong@gmail.com"],
    "thuyvylp@newmoon.team": ["lp.thuyvynguyen@gmail.com"],
    "lananhlp@newmoon.team": ["lp.lananhvo@gmail.com"],
    "tanthien@newmoon.team": ["tnmt.tanthien@gmail.com"],
    "chithang@newmoon.team": ["lp.chithang@gmail.com"],
    "xuandatlp@newmoon.team": ["lp.caodat24@gmail.com"],
    "diemmylp@newmoon.team": ["lp.diemmy@gmail.com"],
    "mytam@newmoon.team": ["tnmt.blake@gmail.com"],
    "anhtien@newmoon.team": ["lp.anhtien1999@gmail.com"],
    "quynhmai@newmoon.team": ["lp.quynhmainguyen@gmail.com"],
    "thanhthuan@newmoon.team": ["tnmt.thanhthuan@gmail.com", "lp.lenam12121997@gmail.com"],
    "anhthu@newmoon.team": ["tnmt.anhthu@gmail.com", "tnmt.kdpggsp@gmail.com", "tnmt.phuongthu@gmail.com"],
    "thaotrang@newmoon.team": ["3ncl@dinhlieu.com"],
    "phannguyen@newmoon.team": [],
    "thachthao@newmoon.team": [],
    "mylinh@newmoon.team": [],
    "thuytien@newmoon.team": [],
    "ngocquang@newmoon.team": [],
    "thucquyen@newmoon.team": [],
    "honghanh@newmoon.team": ["tmnt.honghanh@gmail.com", "kdp.honghanh@gmail.com"],
    "giahan@newmoon.team": ["tnmt.giahan@gmail.com"],
    "khanhlinh@newmoon.team": [],
    "quangthinh@newmoon.team": [],
    "kimhoa@newmoon.team": [],
    "ngocmy@newmoon.team": [],
    "camha@newmoon.team": [],
    "thanhphuong@newmoon.team": ["phuong_kdp@gmail.com", "tnmt.lasan@gmail.com", "lasan@gmail.com"],
    "kieumy@newmoon.team": ["tnmt.kieumy@gmail.com"],
    "baomy@newmoon.team": [],
    "quynhanh@newmoon.team": ["tnmt.vivi@gmail.com"],
    "tuankiet@newmoon.team": ["tuankiet@gmail.com"],
    "congluan@newmoon.team": [],
    "truongan@newmoon.team": [],
    "tienhanh@newmoon.team": [],
    "thaongan@newmoon.team": [],
    "congduy@newmoon.team": [],
    "anhtuan@newmoon.team": [],
}


def run():
    password = "newmoon@123"

    for email, assigns in assign_users.items():
        print(email)
        # Create user Django
        try:
            user = email.lower()
            obj_user = User.objects.create_user(user, email, password)
        except:
            print(traceback.format_exc())
            continue

        if assigns:
            for email_assign_user in assigns:
                obj_assign_user = User.objects.filter(email=email_assign_user).first()
                if obj_assign_user:
                    for obj_browser in FingerBrowser.objects.filter(user=obj_assign_user):
                        obj_browser.assigned_users.add(obj_user)
                        obj_browser.save()
                        print(f"Assinged: {obj_browser.profile_name} to {email}")

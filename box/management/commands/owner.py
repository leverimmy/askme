from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "为配置中的唯一箱主创建账号或重设密码。"

    def handle(self, *args, **options):
        name = settings.OWNER_USERNAME
        user = get_user_model().objects.filter(username=name).first()
        self.stdout.write(f"箱主用户名为 {name}")
        if user is None:
            call_command("createsuperuser", username=name, email="")
        elif user.is_superuser and user.is_active:
            call_command("changepassword", name)
        else:
            raise CommandError("同名账号没有箱主权限，请检查 OWNER_USERNAME。")

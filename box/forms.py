from io import BytesIO

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Profile, Question


class AskForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ["body"]


class AnswerForm(forms.Form):
    answer = forms.CharField(
        label="回答",
        max_length=Question._meta.get_field("answer").max_length,
        widget=forms.Textarea,
    )


class OwnerLoginForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "用户名或密码不正确。",
        "inactive": "用户名或密码不正确。",
    }


class ProfileForm(forms.ModelForm):
    photo = forms.FileField(label="更换头像", required=False)
    remove_photo = forms.BooleanField(label="恢复默认头像", required=False)

    class Meta:
        model = Profile
        fields = ["name", "bio", "prompt", "is_open"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 2})}

    def clean_photo(self):
        upload = self.cleaned_data["photo"]
        if not upload:
            return None
        if upload.size > 2 * 1024 * 1024:
            raise forms.ValidationError("头像文件不能超过 2 MB。")
        try:
            with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > 16_000_000:
                    raise forms.ValidationError("头像分辨率过高，请先缩小图片。")
                portrait = ImageOps.exif_transpose(image).convert("RGBA")
                portrait = ImageOps.fit(portrait, (192, 192), Image.Resampling.LANCZOS)
                result = BytesIO()
                portrait.save(result, format="WEBP", quality=90)
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
            raise forms.ValidationError("请选择有效的 JPG、PNG 或 WebP 图片。") from None
        return result.getvalue()

    def save(self, commit=True):
        if self.cleaned_data["remove_photo"]:
            self.instance.avatar = b""
        elif self.cleaned_data["photo"]:
            self.instance.avatar = self.cleaned_data["photo"]
        return super().save(commit)

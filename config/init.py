"""Initialize an untracked environment file without overwriting local settings."""

import secrets
from pathlib import Path

CONFIG = Path(__file__).resolve().parent


def main():
    template = (CONFIG / ".env.example").read_text(encoding="utf-8")
    settings = template.replace("SECRET_KEY=", "SECRET_KEY=" + secrets.token_urlsafe(48), 1)
    try:
        path = CONFIG / ".env"
        with path.open("x", encoding="utf-8") as file:
            path.chmod(0o600)
            file.write(settings)
    except FileExistsError:
        print("保留现有的 config/.env")
    else:
        print("已创建 config/.env")


if __name__ == "__main__":
    main()

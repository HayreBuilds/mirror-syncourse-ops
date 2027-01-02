#!/usr/bin/env python3
"""Upload external lecturer portraits to the Syncourse Cloudinary account.

Runs inside the ops workflow with Render env values injected (masked). Prints
only public Cloudinary URLs; never prints API secrets or DATABASE_URL.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

SOURCES = {
    "angela-wick": "https://www.ba-squared.com/wp-content/uploads/2015/04/Angela_Wick_010-2.jpg",
    "anne-marie-concepci-n": "https://senecadesign.com/files/6713/4868/2825/anne-marie-concepcion.jpg",
    "ayodele-aransiola": "https://res.cloudinary.com/leomiscoding/image/upload/w_600,h_600,c_fill,q_auto/v1767124000/headshots/IMG_0851.jpg",
    "brad-traversy": "https://avatars.githubusercontent.com/u/5550850?v=4",
    "eduardo-corpe-o": "https://avatars.githubusercontent.com/u/1183242?v=4",
    "eric-nordquist": "https://media.licdn.com/dms/image/v2/C4D03AQE-rTjdOr1Rug/profile-displayphoto-shrink_200_200/profile-displayphoto-shrink_200_200/0/1516534794856?e=2147483647&v=beta&t=fxHvw_lA9hEaeqeZsu_LIKl_0tc-1S9whTkKXmxHTZo",
    "for-your-english": "https://img-c.udemycdn.com/user/200_H/47745048_8c51_8.jpg",
    "jose-salvatierra": "https://avatars.githubusercontent.com/u/3788301?v=4",
    "josh-aharonoff": "https://avatars.githubusercontent.com/u/13040018?v=4",
    "katrina-ingram": "https://static.wixstatic.com/media/3d2e10_70c02cc7869b4c85a2f2b225e2a4d873~mv2.jpg",
    "lee-assam": "https://uploads.teachablecdn.com/attachments/B90sK82Qf2fiMZW7Vzlc_Visuelle+Photography-Lee+Assam-5284-Web+Res.jpg",
    "malcolm-shore": "https://alctraining.com.au/wp-content/uploads/2025/02/malcolm1-1024x1024.jpg",
    "milan-janosov": "https://avatars.githubusercontent.com/u/30074431?v=4",
    "noah-gift": "https://avatars.githubusercontent.com/u/58792?v=4",
    "rajeev-d-ratan": "https://avatars.githubusercontent.com/u/14127592?v=4",
    "ray-villalobos": "https://raybo.org/images/raybo.jpg",
    "ronnie-sheer": "https://python.org.il/img/ronnie-sheer.jpeg",
    "sam-nasr": "https://cdn.sessionize.com/image/6d6c-400o400o2-s2brKWi5bwEn9QfdnzZQtQ.jpg",
    "scott-simpson": "https://scottsimpson.net/assets/img/headshot_2026_sq.jpeg",
    "shaun-wassell": "https://avatars.githubusercontent.com/u/29283029?v=4",
    "terezija-semenski": "https://avatars.githubusercontent.com/u/23553435?v=4",
    "tib3rius": "https://avatars.githubusercontent.com/u/48113936?v=4",
}


def sql_lit(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def fetch(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = resp.read()
        ctype = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip()
        if not ctype.startswith("image/"):
            raise RuntimeError(f"unexpected content type {ctype}")
        if len(data) > 8 * 1024 * 1024:
            raise RuntimeError("image larger than 8 MB")
        return data, ctype


def cloudinary_upload(slug: str, data: bytes, ctype: str) -> str:
    cloud = os.environ["CLOUDINARY_CLOUD_NAME"]
    api_key = os.environ["CLOUDINARY_API_KEY"]
    api_secret = os.environ["CLOUDINARY_API_SECRET"]
    params = {
        "folder": "syncourse/lecturers",
        "overwrite": "true",
        "public_id": slug,
        "timestamp": str(int(time.time())),
    }
    to_sign = "&".join(f"{k}={params[k]}" for k in sorted(params))
    signature = hashlib.sha1((to_sign + api_secret).encode("utf-8")).hexdigest()
    fields = {**params, "api_key": api_key, "signature": signature}
    boundary = "----syncourse" + uuid.uuid4().hex
    parts: list[bytes] = []
    for k, v in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        )
    ext = ".png" if ctype == "image/png" else ".jpg"
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{slug}{ext}"\r\nContent-Type: {ctype}\r\n\r\n'.encode()
        + data
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.cloudinary.com/v1_1/{cloud}/image/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"Cloudinary HTTP {err.code}: {detail}") from None
    url = payload.get("secure_url")
    if not url:
        raise RuntimeError("Cloudinary response has no secure_url")
    return url


def main() -> int:
    updates: dict[str, str] = {}
    errors: list[str] = []
    for slug, source in SOURCES.items():
        try:
            data, ctype = fetch(source)
            url = cloudinary_upload(slug, data, ctype)
            updates[slug] = url
            print(f"UPLOADED {slug} -> {url}", flush=True)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{slug}: {type(exc).__name__}: {str(exc)[:200]}")
            print(f"FAILED {slug}: {type(exc).__name__}: {str(exc)[:200]}", flush=True)

    if updates:
        sql = ["BEGIN;"]
        for slug, url in sorted(updates.items()):
            sql.append(
                f'UPDATE "Lecturer" SET "photoUrl" = {sql_lit(url)} WHERE "slug" = {sql_lit(slug)};'
            )
        sql.append("COMMIT;")
        sql_path = os.path.join(tempfile.gettempdir(), "lecturer-photo-updates.sql")
        with open(sql_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(sql) + "\n")
        db_url = os.environ["DATABASE_URL"]
        res = subprocess.run(
            ["psql", db_url, "-v", "ON_ERROR_STOP=1", "-f", sql_path],
            text=True,
            capture_output=True,
        )
        if res.returncode != 0:
            print("psql update failed:", res.stderr[:500])
            return 1
        print(f"DB_UPDATED {len(updates)}")

    if errors:
        print("ERRORS", json.dumps(errors, indent=1))
        return 1
    print(f"DONE {len(updates)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Local-only photo journal builder. Inputs never enter the template directory."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import warnings

try:
    from PIL import Image, ImageDraw, ImageOps
except ImportError:
    sys.exit("缺少 Pillow。请使用已安装 Pillow 的 Python 3，或在虚拟环境安装 requirements.txt。")

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".avif", ".heic", ".heif"}
if not Image.registered_extensions().get(".heic"):
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
warnings.simplefilter("error", Image.DecompressionBombWarning)
BRANDS = {"SONY": "SONY", "PANASONIC": "LUMIX", "NIKON": "Nikon",
          "FUJIFILM": "FUJIFILM", "LEICA": "Leica", "CANON": "Canon",
          "OLYMPUS": "Olympus", "RICOH": "RICOH", "APPLE": "Apple",
          "HASSELBLAD": "Hasselblad", "LUMIX": "LUMIX"}
def require(ok, message):
    if not ok:
        raise ValueError(message)

def inside(path, directory):
    return path == directory or directory in path.parents

def safe_path(dest):
    require(not inside(dest.resolve(), ROOT), "项目和交付文件须放在 Skill 目录外。")
    require(not dest.is_symlink(), "请使用普通文件或目录。")
    return dest

def save(path, content, replace=False):
    safe_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(content)
    try:
        if replace:
            os.replace(tmp, path)
        else:
            os.link(tmp, path)
    except FileExistsError:
        raise ValueError(f"{path.name} 已存在，请换一个版本名。") from None
    finally:
        tmp.unlink(missing_ok=True)

def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2).encode() + b"\n"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def clean_text(s, maximum, field):
    require(isinstance(s, str) and len(s.strip()) <= maximum and not re.search(r'[\0-\x1f]', s),
            f"{field} 应为单行文字，最多 {maximum} 个字符。")
    return s.strip()

def config(project):
    path = project / "project.json"
    require(path.is_file() and not path.is_symlink(), "未找到普通文件 project.json。请先 init 或指向项目目录。")
    info = json.loads(path.read_text("utf-8"))
    require(info["version"] == 1 and isinstance(info["photos"], dict), "项目格式不兼容。")
    require(all(re.fullmatch(r"P[0-9]{3,}", k) for k in info["photos"]), "编号应为 P001 等。")
    return info

def asset(project, key):
    file = project / "media" / (key + ".jpg")
    require(not file.parent.is_symlink() and not file.is_symlink() and file.is_file(), key + " 缺少安全的图片副本，请检查 media。")
    return file

def natural(f):
    return tuple((0, int(x)) if x.isdigit() else (1, x.casefold()) for x in re.split(r'([0-9]+)', f.as_posix()))

def to_jpg(data, edge):
    with Image.open(io.BytesIO(data)) as im:
        require(not getattr(im, "is_animated", False), "请先选出一张静态照片")
        make = str(im.getexif().get(271, "")).strip().upper()
        brand = next((v for k, v in BRANDS.items() if make.split() and make.split()[0] == k), "")
        im.draft("RGB", (edge, edge))
        img = ImageOps.exif_transpose(im)
        img.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        if img.mode in ("RGBA", "LA") or "transparency" in img.info:
            rgba = img.convert("RGBA")
            img = Image.new("RGB", rgba.size, "white")
            img.paste(rgba, mask=rgba.getchannel("A"))
        else:
            img = img.convert("RGB")
        if im.info.get("icc_profile") and im.mode in ("RGB", "RGBA"):
            try:
                from PIL import ImageCms
                try:
                    img = ImageCms.profileToProfile(img, ImageCms.ImageCmsProfile(io.BytesIO(im.info["icc_profile"])),
                                                    ImageCms.createProfile("sRGB"), outputMode="RGB")
                except ImageCms.PyCMSError:
                    pass
            except (ImportError, OSError, ValueError):
                pass
        img.info.clear()
        out = io.BytesIO()
        img.save(out, "JPEG", quality=90, optimize=True)
        return out.getvalue(), brand, list(img.size)

def ingest(source, project, initial, edge):
    safe_path(project)
    require(source.is_dir() and not source.is_symlink(), "请指定照片目录。")
    require(not inside(project, source) and not inside(source, project), "照片和项目请用两个互不嵌套的目录。")
    if initial:
        require(not project.exists() or (project.is_dir() and not any(project.iterdir())), "项目已存在，请用 add 追加，或换空目录。")
        require(640 <= edge <= 3200, "长边需在 640–3200 之间。")
        info = {"version":1, "edge":edge, "profile":{"name":"","bio":"","contact":"","allow_contact":False},
                "window":"", "groups":[], "photos":{}, "notes":{"decided":[],"pending":[]}}
    else:
        info = config(project)
        edge = info["edge"]
    photos = info["photos"]
    seen = {p["original"]: k for k,p in photos.items()}
    num = max((int(k[1:]) for k in photos), default=0)
    before = num
    seen_copies = {p["copy"]: k for k,p in photos.items()}
    skipped, problems = 0, []
    media = safe_path(project / "media")
    require(not media.is_symlink(), "media 不能是链接。")
    for f in sorted(source.rglob("*"), key=natural):
        rel = f.relative_to(source)
        if f.is_symlink() or not f.is_file() or any(t.startswith(".") for t in rel.parts):
            continue
        if f.suffix.lower() not in EXTENSIONS:
            if f.suffix.lower() in {".arw",".cr2",".cr3",".nef",".raf",".dng",".rw2",".orf",".raw",".gif"}:
                problems.append(f"{rel} 请先导出为静态 JPEG")
            continue
        if not inside(f.resolve(), source):
            continue
        try:
            data = f.read_bytes()
            sig = digest(data)
            if sig in seen:
                print(f"重复，跳过 {rel} = {seen[sig]}")
                skipped += 1
                continue
            encoded, brand, size = to_jpg(data, edge)
            copy_sig = digest(encoded)
            if copy_sig in seen_copies:
                print(f"相同副本，跳过 {rel} = {seen_copies[copy_sig]}")
                skipped += 1
                continue
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
            problems.append(f"{rel} 无法读取（{type(exc).__name__}）")
            continue
        num += 1
        key = f"P{num:03d}"
        file = media / (key + ".jpg")
        if file.exists():
            require(not file.is_symlink() and digest(file.read_bytes()) == copy_sig,
                    f"发现未登记的 {key}，请先检查上次导入是否中断。")
        else:
            save(file, encoded)
        seen[sig] = seen_copies[copy_sig] = key
        photos[key] = {"file":str(rel), "size":size, "brand":brand, "original":sig, "copy":copy_sig}
        if initial:
            label = rel.parts[0] if len(rel.parts)>1 else "精选"
            group = next((g for g in info["groups"] if g["label"] == label), None)
            if group is None:
                group = {"label":label, "ids":[], "cover":key}
                info["groups"].append(group)
            group["ids"].append(key)
    for problem in problems:
        print("注意", problem, file=sys.stderr)
    require(photos, "没有读到可用图片。检查路径或将照片导出为 JPEG 后重试。")
    if initial:
        info["window"] = max(photos, key=lambda k: photos[k]["size"][0]/photos[k]["size"][1])
    if num > before:
        if not initial:
            save(project / "before-add.json", (project / "project.json").read_bytes(), True)
        save(project / "project.json", dump(info), not initial)
    print(f"新增 {num-before}，重复 {skipped}，跳过异常 {len(problems)}，累计 {len(photos)}。")
    if not initial and num > before:
        print("新增图处于候选区，须选进 groups 才会导出。")
    sheets(project, info)

def sheets(project, info):
    safe_path(project)
    keys = list(sorted(info["photos"], key=lambda k: int(k[1:])))
    selected = {k for g in info["groups"] for k in g["ids"]}
    covers = {g["cover"] for g in info["groups"]}
    for page in range(0, len(keys), 20):
        rows = (min(20,len(keys)-page)+3)//4
        canvas = Image.new("RGB", (1000, rows*244+24), "#f2efe8")
        draw = ImageDraw.Draw(canvas)
        for j,k in enumerate(keys[page:page+20]):
            x,y = 18+246*(j%4), 16+244*(j//4)
            with Image.open(asset(project,k)) as im:
                im.thumbnail((226,197))
                canvas.paste(im, (x+(226-im.width)//2,y+(197-im.height)//2))
            tags = ("  COVER" if k in covers else "") + ("  WINDOW" if k == info['window'] else "")
            draw.text((x+8,y+203), k+tags+("  HOLD" if k not in selected else ""), fill="#392e25",font_size=17)
        buffer = io.BytesIO()
        canvas.save(buffer, "JPEG", quality=88)
        path = project/f"sheet-{1+page//20:02d}.jpg"
        save(path, buffer.getvalue(), True)
        print(path)

def publication(project, info):
    source = info["profile"]
    profile = {k:clean_text(source.get(k,""),m,k) for k,m in (("name",20),("bio",36))}
    if source.get("allow_contact") is True:
        profile["contact"] = clean_text(source.get("contact",""),46,"contact")
    photos, groups, order, labels = info["photos"], [], [], set()
    for g in info["groups"]:
        label = clean_text(g["label"],16,"分类名")
        require(label and label.casefold() not in labels, "请避免空白或重复分类名。")
        labels.add(label.casefold())
        ids = g["ids"]
        require(isinstance(ids, list) and ids, label+" 缺少照片，请补图或移除空组。")
        require(g["cover"] in ids, label+" 的封面必须在本组内。")
        group = {"label":label, "cover":len(order)+ids.index(g["cover"]), "ids":[]}
        for k in ids:
            require(k in photos, f"{k} 不存在，请检查编号。")
            require(k not in order, f"{k} 重复入选，请只保留一次。")
            group["ids"].append(len(order))
            order.append(k)
        groups.append(group)
    require(order, "还没有入选作品。")
    require(info["window"] in order, "请将 window 指向仍在入选区的照片。")
    data = {"profile":profile, "window":order.index(info["window"]), "groups":groups, "photos":[]}
    for k in order:
        photo = photos[k]
        copy = asset(project,k).read_bytes()
        require(digest(copy)==photo["copy"], k+" 副本被改动，请重新导入。")
        with Image.open(io.BytesIO(copy)) as im:
            require(im.format == "JPEG" and not im.getexif() and not im.info.get("comment"),
                    k+" 检出元数据或格式异常，请重新导入。")
            size = list(im.size)
            im.verify()
        focus = photo.get("focus",[50,50])
        require(isinstance(focus,list) and len(focus)==2 and all(type(v) is int and 0<=v<=100 for v in focus),
                k+" 的 focus 须是两个 0–100 的整数。")
        data["photos"].append({"brand":clean_text(photo.get("brand",""),20,k+" 品牌"),
                               "size":size, "focus":focus, "src":uri(copy)})
    return data

def uri(data):
    return "data:image/jpeg;base64," + base64.b64encode(data).decode()

def render(data):
    read = lambda name: (ASSETS/name).read_text("utf-8")
    css = "\n".join(read(f+".css") for f in ("cover","film","journal"))
    parts = {"STYLE":css.replace("@@DESK@@",uri((ASSETS/"desk.jpg").read_bytes())),
             "COVER":read("cover.html"),"CAN":read("cartridge.html"),"SCRIPT":read("journal.js"),
             "LICENSE":read("OFL.txt").replace("--","—"),
             "DATA":json.dumps(data, ensure_ascii=True, separators=(",",":"), allow_nan=False).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")}
    return re.sub(r"@@([A-Z]+)@@",lambda m:parts[m[1]],read("journal.html")).encode()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    for verb in ["init","add","sheet","check","build","verify"]:
        p = cmds.add_parser(verb)
        if verb in ("init","add"):
            p.add_argument("source", type=Path)
        p.add_argument("project", type=Path, help="project.json 所在目录")
        if verb == "init":
            p.add_argument("--edge",type=int,default=1920)
        if verb in ("build","verify"):
            p.add_argument("output",type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    cmd = args.command
    if cmd in ("init","add"):
        return ingest(args.source.resolve(),project,cmd=="init", getattr(args,"edge",1920))
    info = config(project)
    if cmd == "sheet":
        return sheets(project,info)
    data = publication(project,info)
    print(" / ".join(f'{g["label"]} {len(g["ids"])}' for g in data["groups"]),
          f'。全卷 {len(data["photos"])}，候选 {len(info["photos"])-len(data["photos"])}，',
          "含已授权联系项" if data["profile"].get("contact") else "不含联系项")
    if cmd == "check":
        return
    output = args.output.absolute()
    require(output.suffix.lower()==".html", "交付文件扩展名须为 .html。")
    content = render(data)
    if cmd == "build":
        save(output,content)
    require(output.read_bytes() == content, "网页与当前项目不一致，请检查版本。")
    print("已核对",output, f"{len(content)/1048576:.1f} MiB")
    if len(content)>40*1048576:
        print("较大的单文件可能影响手机体验，建议减少照片或在新项目用 --edge 1440。")

if __name__ == "__main__":
    try:
        main()
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,Image.DecompressionBombError,Image.DecompressionBombWarning) as e:
        sys.exit(f"未完成 · {e}")


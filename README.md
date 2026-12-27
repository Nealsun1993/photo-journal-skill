# Photo Journal · 胶卷摄影手帐

把一组照片装进一本可以翻开、抽拉、回卷的手帐。交付一份 HTML 文件，浏览器打开就能看，断网也能用。

翻开透明封皮，点相卡看一组，拉黄色胶卷看全部。点开照片可以看完整构图，白边下方只印已知的相机品牌。滑到最后一张，再往左滑一次，胶片就收回卷筒。

## 用照片开始

把仓库里的 [photo-journal](photo-journal) 整个目录放到项目的 `.agents/skills/` 下，保留里面的子目录。生成工具需要 Python 3.9+ 和 Pillow 10.1+。在支持本地执行的 Codex 项目里，给出照片或指定一个文件夹，然后说：

> 用 $photo-journal 把这些照片做成一本手帐。我还没分组，先给我看封面候选，暂时不放联系方式。

| 你手上的材料 | 接下来会看到什么 |
| --- | --- |
| 只有参考截图 | 先确认可展示的照片，参考图单独留作装帧参考。 |
| 散图或分好的文件夹 | 带固定编号的缩略图、分组建议，以及适合做分类封面和横向小窗的照片。 |
| 已选过的项目 | 沿用已确认的分组、排序和署名，只处理这次的改动。 |

可以只回照片编号，也可以说「你来定」。每次只需要决定一件事。想继续修改，保留本地项目目录，告诉助手从哪里接着做。

> 把第二组的封面换成 P007，组内顺序不变。新发的两张先放候选，另存一版。

## 直接用命令行

在仓库根目录执行。把原片放在仓库外的 `../photos` 里，按需建立分类子目录。下面以 macOS 或 Linux 为例。

```sh
python3 -m venv ../journal-env
source ../journal-env/bin/activate
python3 -m pip install -r photo-journal/requirements.txt

J=photo-journal/scripts/journal.py
python3 "$J" init ../photos ../journal-local
```

首次导入会将解码成功的照片去重后全部列入初稿。第一层目录名会作为分类名，散图归入「精选」。打开 `../journal-local/sheet-01.jpg` 及后续各页，核对分组和公开范围。需要调整时按[项目字段](photo-journal/references/project.md)编辑 `project.json`，也可以让助手按编号修改。命令行只按文件夹分组，按画面选片由助手完成。

```sh
python3 "$J" sheet ../journal-local
python3 "$J" check ../journal-local
python3 "$J" build ../journal-local ../journal-v1.html
python3 "$J" verify ../journal-local ../journal-v1.html
```

- 追加时使用 `python3 "$J" add ../new-photos ../journal-local`。新图进入候选区，选入分组后才会导出。再次生成时给网页换个文件名，保留上一版。
- JPEG、PNG 和 WebP 适合直接导入。HEIC 可另装 `pillow-heif`，RAW 请先导出 JPEG。默认长边 1920 像素，照片多时可在首次导入命令末尾加 `--edge 1440`。
- 本地测试用 `python3 photo-journal/scripts/test_journal.py`。生成后按[浏览器检查单](photo-journal/references/acceptance.md)试一次抽拉、翻页、看大图和回卷。键盘可用左右键切片、Esc 逐层返回。

## 分享前

只把选定的 HTML 分享给观众。它内嵌可提取的照片副本和页面上展示的资料。生成时移除照片 EXIF，默认不输出联系方式。照片画面里的水印和人脸仍然可见，请自行确认展示授权。

原片、缩略图、`media/`、项目清单和备份留在本地，均无需上传。仓库只提供空白模板、引导流程、生成工具与测试。手写字体 Caveat 的授权见 [OFL.txt](photo-journal/assets/OFL.txt)。

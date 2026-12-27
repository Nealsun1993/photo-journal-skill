# Photo Journal · 胶卷摄影手帐

把一组照片装进一本可以翻开、抽拉、回卷的手帐。交付一份 HTML 文件，浏览器打开就能看，断网也能用。

<p align="center">
  <img src="demo/journal.gif" width="100%" alt="十秒演示，翻开手帐，向右抽出黄色胶卷，左滑浏览海边、列车、海鸥和灯塔，再收回胶卷">
</p>

**[下载海边手帐，亲手拉一卷](https://github.com/Nealsun1993/photo-journal-skill/raw/refs/heads/main/demo/seaside.html)** · 单个 HTML，约 3.9 MB。保存后用浏览器打开，无需安装。

翻开封皮，点相卡看一组，向右拖动 **PULL** 看全卷。向左滑动切换照片，点照片看大图。最后一张再左滑一次，胶片就收回卷筒。

<details>
<summary>查看四张高清细节图</summary>

| 手写封面与取景窗 | 翻开后的分类相卡 |
|:---:|:---:|
| ![手写署名与透明封套](demo/cover.jpg) | ![展开的手帐、黄色胶卷和四张相卡](demo/spread.jpg) |
| **抽拉胶卷** | **白边大图** |
| ![抽出胶卷查看全卷](demo/film.jpg) | ![点开海鸥照片查看完整构图](demo/print.jpg) |

</details>

示例中的海边图像由 AI 生成，Mori 为虚构署名。示例未标注相机品牌，导入有品牌信息的原片后，品牌会印在大图的白边上。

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

原片、缩略图、`media/`、项目清单和备份留在本地，均无需上传。演示画面与离线示例放在 [demo/](demo/)，安装时只需复制空白的 [photo-journal/](photo-journal/) 目录。手写字体 Caveat 的授权见 [OFL.txt](photo-journal/assets/OFL.txt)。

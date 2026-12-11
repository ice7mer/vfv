"""Tiny translation layer: the English text is the key, Arabic is the translation.

tr("Text")            -> Arabic when the language is "ar", otherwise the English text
tr("Skip {n} sec", n=5) -> same, with the {n} placeholder filled in
The language is stored in the vfv settings (key "language"); the default is Arabic.
"""
from PyQt5.QtCore import QSettings

LANG = str(QSettings("MediaPlayerExtras", "MediaPlayer").value("language", "ar"))

AR = {
    # main window
    "File": "ملف", "Open File": "فتح ملف", "Open Video": "فتح فيديو", "Media files": "ملفات الوسائط",
    "All files": "كل الملفات", "Play Now": "تشغيل الآن", "Remove": "حذف",
    "Remove Item from Playlist": "حذف العنصر من قائمة التشغيل",
    "Playlist": "قائمة التشغيل", "Show Playlist": "إظهار قائمة التشغيل",
    "Prev": "السابق", "Next": "التالي", "Previous": "السابق",
    "Skip {n} sec backward": "رجوع {n} ثوانٍ", "Skip {n} sec forward": "تقدّم {n} ثوانٍ",
    "Play/Pause": "تشغيل / إيقاف مؤقت", "Stop": "إيقاف", "Playback Mode": "وضع التشغيل",
    "Playback Speed": "سرعة التشغيل", "Aspect Ratio": "نسبة العرض إلى الارتفاع", "Mute": "كتم الصوت",
    "Volume": "مستوى الصوت", "Normal": "عادية",
    "Playlist: no repeat": "قائمة التشغيل: بدون تكرار", "Playlist: repeat all": "قائمة التشغيل: تكرار الكل",
    "Repeat current item": "تكرار العنصر الحالي", "Playlist: shuffle": "قائمة التشغيل: عشوائي",
    # messages
    "Playback error": "خطأ في التشغيل", "No multimedia backend": "لا يوجد محرك وسائط",
    "Qt could not load a media backend, so no video can play.\n"
    "In a packaged build this usually means the Qt 'mediaservice' plugins "
    "were not included (Windows) or GStreamer is missing (Linux).":
        "تعذّر على Qt تحميل محرك الوسائط، لذلك لا يمكن تشغيل أي فيديو.\n"
        "في النسخة المُحزَّمة يعني هذا غالباً أن إضافات 'mediaservice' الخاصة بـ Qt لم تُضمَّن (ويندوز) "
        "أو أن GStreamer غير مثبّت (لينكس).",
    "No video": "لا يوجد فيديو", "Open a local video file first.": "افتح ملف فيديو محلياً أولاً.",
    "ffmpeg not found": "ffmpeg غير موجود",
    "Screenshot (full size), Split and GIF need ffmpeg.\n\nInstall it "
    "(Windows: winget install ffmpeg, Linux: sudo apt install ffmpeg) or run:\n"
    "    pip install imageio-ffmpeg":
        "لقطة الشاشة (بالحجم الكامل) والتقسيم وGIF تحتاج إلى ffmpeg.\n\nثبّته "
        "(ويندوز: winget install ffmpeg ، لينكس: sudo apt install ffmpeg) أو نفّذ:\n"
        "    pip install imageio-ffmpeg",
    "ffmpeg error": "خطأ في ffmpeg", "Cancelled": "أُلغيت العملية",
    "OpenGL is not available on this computer": "OpenGL غير متاح على هذا الكمبيوتر",
    "Added {n} file(s)": "تمت إضافة {n} ملف", "Open a video first": "افتح فيديو أولاً",
    "Unsupported file": "ملف غير مدعوم", "Speed": "السرعة",
    # menus
    "Playback": "التشغيل", "Faster": "أسرع", "Slower": "أبطأ", "Normal speed": "السرعة العادية",
    "View": "عرض", "Theme": "الثيم", "Tools": "أدوات",
    "Screenshot...": "لقطة شاشة...", "Split Video...": "تقسيم الفيديو...", "Create GIF...": "إنشاء GIF...",
    "Subtitles": "الترجمة", "Load Subtitle File...": "تحميل ملف ترجمة...", "Remove Subtitles": "إزالة الترجمة",
    "Show Later (+0.5 s)": "تأخير الترجمة (+0.5 ث)", "Show Earlier (-0.5 s)": "تقديم الترجمة (-0.5 ث)",
    "Reset Timing": "إعادة ضبط التوقيت", "Larger Text": "تكبير الخط", "Smaller Text": "تصغير الخط",
    "Encoding": "الترميز", "Settings": "الإعدادات", "Preferences...": "التفضيلات...", "About vfv": "عن vfv",
    "Dark": "داكن", "Light": "فاتح", "Midnight Blue": "أزرق منتصف الليل", "Purple Night": "ليل بنفسجي",
    "Forest": "غابة", "Sunset": "غروب", "High Contrast": "تباين عالٍ",
    "Auto": "تلقائي", "UTF-8": "UTF-8", "Arabic (Windows-1256)": "عربي (Windows-1256)",
    "Western (Windows-1252)": "غربي (Windows-1252)", "Cyrillic (Windows-1251)": "سيريلي (Windows-1251)",
    "Turkish (Windows-1254)": "تركي (Windows-1254)",
    # about
    "Video and audio player": "مشغّل فيديو وصوت", "Version": "الإصدار", "Developer": "المطوّر",
    # screenshot, GIF, split
    "No picture": "لا توجد صورة", "The current file has no video.": "الملف الحالي لا يحتوي على فيديو.",
    "Save screenshot": "حفظ لقطة الشاشة", "Saved: {name}": "تم الحفظ: {name}",
    "Could not save the screenshot": "تعذّر حفظ لقطة الشاشة",
    "Current position": "الموضع الحالي", " sec": " ث", "OK": "موافق", "Cancel": "إلغاء",
    "Start": "البداية", "End": "النهاية", "Frames per second": "عدد الإطارات في الثانية", "Width": "العرض",
    "Create GIF": "إنشاء GIF", "End must be after Start.": "يجب أن تكون النهاية بعد البداية.",
    "GIFs longer than {n} s get very large. Continue?":
        "ملفات GIF الأطول من {n} ثانية يصبح حجمها كبيراً جداً. هل تريد المتابعة؟",
    "Save GIF": "حفظ GIF", "Creating GIF...": "جارٍ إنشاء GIF...",
    "Split Video": "تقسيم الفيديو",
    "Two parts, cut at the current position ({t})": "قسمان، القطع عند الموضع الحالي ({t})",
    "Equal parts of": "أجزاء متساوية، كل جزء", "Extract one segment": "استخراج مقطع واحد",
    "seconds": "ثانية", "minutes": "دقيقة",
    "Accurate cuts (re-encodes to MP4, slower)": "قطع دقيق (إعادة ترميز إلى MP4، أبطأ)",
    "Off = fast copy, cuts snap to the nearest keyframe": "عند الإيقاف: نسخ سريع، ويقع القطع عند أقرب إطار مفتاحي",
    "Move the video to the point where you want to cut.": "حرّك الفيديو إلى النقطة التي تريد القطع عندها.",
    "Save the parts in": "احفظ الأجزاء في",
    "Files from an earlier split exist in that folder. Overwrite them?":
        "توجد في هذا المجلد ملفات من تقسيم سابق. هل تريد استبدالها؟",
    "Done. Saved in {folder}": "تم. الحفظ في {folder}", "Splitting video...": "جارٍ تقسيم الفيديو...",
    # subtitles
    "Open Subtitle": "فتح ملف ترجمة", "No subtitles found in that file.": "لا توجد ترجمة في هذا الملف.",
    "Subtitle timing": "توقيت الترجمة",
    # settings dialog
    "Video & Audio": "الفيديو والصوت", "Cut, GIF & Screenshot": "التقطيع وGIF ولقطة الشاشة",
    "Language": "اللغة", "Playback speed": "سرعة التشغيل", "Performance": "الأداء", "About": "حول",
    "Apply": "تطبيق", "Restore defaults": "استعادة الافتراضي", "Default": "افتراضي",
    "Choose a color": "اختر لوناً", "Choose a folder": "اختر مجلداً", "Browse...": "استعراض...",
    "Navigation": "التنقل", "Picture": "الصورة", "Audio player": "المشغّل الصوتي",
    "Split video": "تقسيم الفيديو", "GIF": "GIF", "Screenshot": "لقطة الشاشة", "Appearance": "المظهر",
    "Remember the last volume": "تذكّر آخر مستوى صوت", "Startup volume": "مستوى الصوت عند التشغيل",
    "Start muted": "البدء بكتم الصوت", "Volume step (+ and - keys)": "خطوة تغيير الصوت (مفتاحا + و -)",
    "Skip step (buttons and A / D keys)": "خطوة التقديم والتأخير (الأزرار ومفتاحا A / D)",
    "Keep the video's aspect ratio": "الحفاظ على نسبة أبعاد الفيديو",
    "Show the spinning cassette when an audio file plays": "إظهار الكاسيت الدوّار عند تشغيل ملف صوتي",
    "Spin the cassette while playing": "تدوير الكاسيت أثناء التشغيل",
    "Two parts at the current position": "قسمان عند الموضع الحالي", "Equal parts": "أجزاء متساوية",
    "Ask every time": "اسأل كل مرة", "Same folder as the video": "نفس مجلد الفيديو",
    "A fixed folder": "مجلد ثابت", "Pictures folder": "مجلد الصور", "Default mode": "الوضع الافتراضي",
    "Save the parts": "حفظ الأجزاء", "Folder": "المجلد", "Default length": "المدة الافتراضية",
    "Warn when longer than": "تنبيه عند تجاوز", "Loop forever": "تكرار لا نهائي", "Format": "الصيغة",
    "JPEG quality": "جودة JPEG", "Save the picture": "حفظ الصورة",
    " px": " بكسل", " ms": " م.ث", " %": " %",
    "Color theme": "الثيم", "Custom accent color": "لون التمييز المخصص",
    "The language changes immediately; menus and dialogs switch direction automatically.":
        "تتغير اللغة فوراً، وتتبدّل القوائم والنوافذ إلى الاتجاه المناسب تلقائياً.",
    "Interface language": "لغة الواجهة",
    "Load a subtitle file with the same name automatically": "تحميل ملف الترجمة المطابق للاسم تلقائياً",
    "Default encoding": "الترميز الافتراضي", "Text size": "حجم الخط", "Text color": "لون الخط",
    "Bold text": "خط عريض", "Background opacity": "عتامة الخلفية", "Distance from the bottom": "المسافة من الأسفل",
    "Default speed": "السرعة الافتراضية",
    "Keep the chosen speed for the next files": "الاحتفاظ بالسرعة المختارة للملفات التالية",
    "Step for the [ and ] keys": "خطوة تغيير السرعة (مفتاحا [ و ])",
    "Optimized video rendering (recommended)": "عرض فيديو محسّن (موصى به)",
    "Use OpenGL (graphics card) rendering": "استخدام OpenGL (كرت الشاشة) في العرض",
    "Time and position update interval": "فاصل تحديث الوقت والموضع",
    "If playback is slow or choppy, keep optimized rendering on. "
    "OpenGL moves drawing to the graphics card; turn it off again if the picture turns black.":
        "إذا كان التشغيل بطيئاً أو متقطعاً فأبقِ العرض المحسّن مفعّلاً. "
        "ينقل OpenGL الرسم إلى كرت الشاشة؛ أوقفه إذا ظهرت الصورة سوداء.",
    # shortcut list
    "Play / pause": "تشغيل / إيقاف مؤقت", "Skip back / forward": "رجوع / تقدّم", "Previous / next": "السابق / التالي",
    "Aspect ratio": "نسبة العرض", "Slower / faster": "أبطأ / أسرع", "Load subtitles": "تحميل الترجمة",
    "Subtitles later / earlier": "تأخير / تقديم الترجمة",
    # timeline cut, save path & shortcuts
    "Set from timeline": "تحديد من الخط الزمني",
    "Timeline position": "موضع الخط الزمني",
    "Saved to: {path}": "تم الحفظ في: {path}",
    "Shortcuts": "الاختصارات",
    "Keyboard shortcuts": "اختصارات لوحة المفاتيح",
    "Press a key combination...": "اضغط على اختصار لوحة المفاتيح...",
    "Clear": "مسح",
    "Reset shortcut": "افتراضي",
    "Shortcut in use": "الاختصار مستخدم",
    "This shortcut is already used by \"{action}\". Replace it?":
        "هذا الاختصار مستخدم مسبقاً مع \"{action}\". هل تريد استبداله؟",
    "Play / Pause": "تشغيل / إيقاف مؤقت",
    "Stop playback": "إيقاف التشغيل",
    "Skip backward": "رجوع للخلف",
    "Skip forward": "تقدّم للأمام",
    "Volume up": "رفع الصوت",
    "Volume down": "خفض الصوت",
    "Toggle mute": "كتم / إلغاء كتم الصوت",
    "Toggle playlist": "إظهار / إخفاء قائمة التشغيل",
    "Previous track": "المقطع السابق",
    "Next track": "المقطع التالي",
    "Keep aspect ratio": "الحفاظ على نسبة الأبعاد",
    "Stretch aspect ratio": "تمديد نسبة الأبعاد",
    "Speed up": "زيادة السرعة",
    "Slow down": "تقليل السرعة",
    "Reset speed": "السرعة الافتراضية",
    "Screenshot": "لقطة شاشة",
    "Split video": "تقسيم الفيديو",
    "Open settings": "فتح الإعدادات",
}


def set_language(code):
    global LANG
    LANG = code if code in ("ar", "en") else "en"


def is_rtl():
    return LANG == "ar"


def tr(text, **kw):
    out = AR.get(text, text) if LANG == "ar" else text
    return out.format(**kw) if kw else out

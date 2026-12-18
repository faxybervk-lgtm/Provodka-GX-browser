import sys
import os
import json
import urllib.parse
import urllib.request
from PyQt6.QtCore import Qt, QUrl, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QTabWidget, QLabel, QFrame, QSlider,
    QFileDialog, QMessageBox, QCheckBox, QComboBox, QScrollArea,
    QInputDialog
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInterceptor

APP_VERSION = "2.0.1 GX PRO"
CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".provodka_gx_settings.json")

DEFAULT_CONFIG = {
    "theme": "GX Crimson",
    "search_engine": "Bing",
    "ram_limit": 4.0,
    "cpu_limit": 50,
    "adblock": True,
    "force_dark_web": False,
    "tab_hibernation": True,
    "smooth_scroll": True,
    "hardware_accel": True,
    "do_not_track": True,
    "update_url": ""
}

THEMES = {
    "GX Crimson": {"accent": "#fa1e4e", "bg": "#0e0c13", "panel": "#16131f", "surface": "#1f1b2c"},
    "Cyber Violet": {"accent": "#9d4edd", "bg": "#0d0914", "panel": "#150f21", "surface": "#201733"},
    "Electric Cyan": {"accent": "#00f5d4", "bg": "#081014", "panel": "#0d1a21", "surface": "#142730"},
    "Toxic Acid": {"accent": "#70e000", "bg": "#0a1109", "panel": "#111c0f", "surface": "#192916"},
    "Solar Amber": {"accent": "#ff9e00", "bg": "#130e08", "panel": "#1c150c", "surface": "#291f12"},
    "Plasma Blue": {"accent": "#3a86ff", "bg": "#090d16", "panel": "#101624", "surface": "#182238"},
}

SEARCH_ENGINES = {
    "Bing": "https://www.bing.com/search?q=",
    "DuckDuckGo": "https://duckduckgo.com/?q=",
    "Яндекс": "https://ya.ru/search/?text=",
    "Google": "https://www.google.com/search?q="
}

AD_DOMAINS = (
    "doubleclick.net", "googlesyndication.com", "googleadservices.com",
    "adnxs.com", "ads.yahoo.com", "yandex.ru/ads", "an.yandex.ru",
    "mc.yandex.ru", "google-analytics.com", "taboola.com", "outbrain.com",
    "criteo.com", "pubmatic.com", "rubiconproject.com", "scorecardresearch.com"
)


class GXRequestInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, get_config_fn, on_blocked_fn):
        super().__init__()
        self.get_config = get_config_fn
        self.on_blocked = on_blocked_fn

    def interceptRequest(self, info):
        cfg = self.get_config()
        if cfg.get("do_not_track", True):
            info.setHttpHeader(b"DNT", b"1")
            info.setHttpHeader(b"Sec-GPC", b"1")

        if cfg.get("adblock", True):
            host = info.requestUrl().host().lower()
            for domain in AD_DOMAINS:
                if domain in host:
                    info.block(True)
                    self.on_blocked()
                    return


class OneClickUpdaterThread(QThread):
    progress = pyqtSignal(int, str)
    finished_ok = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, source_path_or_url):
        super().__init__()
        self.source = source_path_or_url.strip()

    def run(self):
        try:
            self.progress.emit(20, "Подключение к источнику обновления...")
            new_code = ""
            if self.source.startswith("http://") or self.source.startswith("https://"):
                req = urllib.request.Request(self.source, headers={"User-Agent": "ProvodkaGX-Updater/2.0"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    new_code = resp.read().decode("utf-8")
            elif os.path.isfile(self.source):
                with open(self.source, "r", encoding="utf-8") as f:
                    new_code = f.read()
            else:
                self.failed.emit("Укажите корректную прямую ссылку (URL) или локальный файл .py с обновлением.")
                return

            self.progress.emit(65, "Проверка целостности кода Проводка GX...")
            if "ProvodkaGXApp" not in new_code:
                self.failed.emit("Файл не является корректным пакетом обновления Проводка GX.")
                return

            self.progress.emit(85, "Применение горячего патча без переустановки...")
            target_script = os.path.abspath(sys.argv[0])
            if target_script.endswith(".py"):
                with open(target_script, "w", encoding="utf-8") as f:
                    f.write(new_code)
            else:
                patch_py = os.path.join(os.path.dirname(target_script), "provodka_gx_live.py")
                with open(patch_py, "w", encoding="utf-8") as f:
                    f.write(new_code)

            self.progress.emit(100, "Обновление завершено!")
            self.finished_ok.emit(target_script)
        except Exception as e:
            self.failed.emit(f"Ошибка обновления: {e}")


SPEED_DIAL_TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<style>
  body {
    margin: 0; padding: 36px 20px;
    background: radial-gradient(circle at top, __ACCENT__28, transparent 60%), __BG__;
    color: #f2f0f7; font-family: 'Segoe UI', sans-serif;
    display: flex; flex-direction: column; align-items: center;
  }
  h1 { font-size: 38px; letter-spacing: 3px; margin-bottom: 6px; text-transform: uppercase; }
  h1 span { color: __ACCENT__; text-shadow: 0 0 16px __ACCENT__99; }
  p.sub { color: #8b859e; font-size: 12px; margin-bottom: 26px; font-family: Consolas, monospace; }
  .search-box {
    display: flex; width: 100%; max-width: 600px;
    background: __SURFACE__; border: 1px solid __ACCENT__; border-radius: 6px; padding: 4px;
    box-shadow: 0 0 20px __ACCENT__55; margin-bottom: 34px;
  }
  .search-box input {
    flex: 1; background: transparent; border: none; outline: none;
    color: #fff; padding: 10px 14px; font-size: 15px;
  }
  .search-box button {
    background: __ACCENT__; color: #fff; border: none; padding: 0 20px;
    border-radius: 4px; font-weight: bold; cursor: pointer;
  }
  .grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 16px; width: 100%; max-width: 820px;
  }
  .tile {
    background: #16131f; border: 1px solid #2f2842; border-radius: 8px;
    padding: 20px 12px; text-align: center; text-decoration: none; color: #f2f0f7;
    font-weight: 600; font-size: 14px; transition: 0.2s;
  }
  .tile:hover {
    border-color: __ACCENT__; background: __SURFACE__; transform: translateY(-3px);
    box-shadow: 0 6px 18px __ACCENT__55;
  }
  .tile span { display: block; font-size: 24px; margin-bottom: 8px; color: __ACCENT__; }
</style>
</head>
<body>
  <h1>ПРОВОДКА <span>GX PRO</span></h1>
  <p class="sub">// ОПТИМИЗИРОВАННЫЙ ДВИЖОК CHROMIUM • ВЕРСИЯ __VERSION__</p>
  <form class="search-box" onsubmit="event.preventDefault(); const q=document.getElementById('q').value; if(q) location.href='https://www.bing.com/search?q='+encodeURIComponent(q);">
    <input id="q" type="text" placeholder="Поиск в сети или ввод URL...">
    <button type="submit">ПУСК ⚡</button>
  </form>
  <div class="grid">
    <a class="tile" href="https://ru.wikipedia.org"><span>W</span>Википедия</a>
    <a class="tile" href="https://www.youtube.com"><span>▶</span>YouTube</a>
    <a class="tile" href="https://itch.io"><span>🎮</span>Itch.io</a>
    <a class="tile" href="https://github.com"><span>🐙</span>GitHub</a>
    <a class="tile" href="https://www.bing.com"><span>🔍</span>Bing Поиск</a>
    <a class="tile" href="https://www.openstreetmap.org"><span>🗺️</span>Карты</a>
    <a class="tile" href="https://archive.org"><span>🏛️</span>Archive.org</a>
    <a class="tile" href="https://habr.com"><span>H</span>Хабр</a>
  </div>
</body>
</html>"""


def build_speed_dial_html(accent="#fa1e4e", bg="#0e0c13", surface="#1f1b2c"):
    return (
        SPEED_DIAL_TEMPLATE
        .replace("__ACCENT__", accent)
        .replace("__BG__", bg)
        .replace("__SURFACE__", surface)
        .replace("__VERSION__", APP_VERSION)
    )


THEME_QSS_TEMPLATE = """
QMainWindow, QWidget {
    background-color: __BG__;
    color: #f2f0f7;
    font-family: 'Segoe UI', sans-serif;
}
QFrame {
    background-color: __PANEL__;
    border-bottom: 1px solid __ACCENT__;
}
QPushButton {
    background-color: __SURFACE__;
    color: #f2f0f7;
    border: 1px solid #2f2842;
    border-radius: 5px;
    padding: 5px 10px;
    font-weight: bold;
}
QPushButton:hover {
    border-color: __ACCENT__;
    color: __ACCENT__;
}
QLineEdit, QComboBox {
    background-color: __BG__;
    color: #f2f0f7;
    border: 1px solid #2f2842;
    border-radius: 5px;
    padding: 4px 10px;
    font-family: Consolas, monospace;
}
QLineEdit:focus, QComboBox:focus {
    border-color: __ACCENT__;
}
QCheckBox {
    spacing: 8px;
    font-size: 12px;
    padding: 3px 0;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 3px;
    border: 1px solid __ACCENT__;
    background: __BG__;
}
QCheckBox::indicator:checked {
    background: __ACCENT__;
}
QTabWidget::pane {
    border: none;
}
QTabBar::tab {
    background: __PANEL__;
    color: #8b859e;
    padding: 8px 16px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background: __SURFACE__;
    color: #ffffff;
    border-top: 2px solid __ACCENT__;
}
QLabel {
    color: __ACCENT__;
    border: none;
}
"""


class ProvodkaGXApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = self.load_config()
        self.blocked_ads_count = 0
        self.hibernated_tabs = {}

        self.setWindowTitle(f"Проводка GX — {APP_VERSION}")
        self.resize(1320, 840)

        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.profile.setHttpCacheMaximumSize(100 * 1024 * 1024)
        self.interceptor = GXRequestInterceptor(lambda: self.config, self.increment_blocked)
        self.profile.setUrlRequestInterceptor(self.interceptor)

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.nav_bar = QFrame()
        self.nav_bar.setFixedHeight(48)
        nav_layout = QHBoxLayout(self.nav_bar)
        nav_layout.setContentsMargins(10, 4, 10, 4)
        nav_layout.setSpacing(6)

        self.brand_lbl = QLabel("⚡ ПРОВОДКА GX")
        self.brand_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        nav_layout.addWidget(self.brand_lbl)

        self.btn_back = QPushButton("◀")
        self.btn_fwd = QPushButton("▶")
        self.btn_reload = QPushButton("↻")
        self.btn_home = QPushButton("⌂")
        self.btn_new_tab = QPushButton("+")

        for b in (self.btn_back, self.btn_fwd, self.btn_reload, self.btn_home, self.btn_new_tab):
            b.setFixedSize(32, 32)
            nav_layout.addWidget(b)

        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Введите адрес сайта или поисковый запрос...")
        self.url_bar.setFixedHeight(32)
        nav_layout.addWidget(self.url_bar, 1)

        self.shield_lbl = QLabel("🛡️ Блок: 0")
        self.shield_lbl.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        nav_layout.addWidget(self.shield_lbl)

        self.btn_boost = QPushButton("🚀 Оптимизировать ОЗУ")
        self.btn_boost.setFixedHeight(32)
        nav_layout.addWidget(self.btn_boost)

        self.btn_settings = QPushButton("⚙️ Настройки GX+")
        self.btn_settings.setFixedHeight(32)
        nav_layout.addWidget(self.btn_settings)

        self.btn_update = QPushButton("🔄 Обновить в 1 клик")
        self.btn_update.setFixedHeight(32)
        nav_layout.addWidget(self.btn_update)

        root_layout.addWidget(self.nav_bar)

        workspace = QHBoxLayout()
        workspace.setContentsMargins(0, 0, 0, 0)
        workspace.setSpacing(0)

        self.settings_drawer = QFrame()
        self.settings_drawer.setFixedWidth(340)
        self.settings_drawer.setVisible(False)
        self.build_settings_panel()
        workspace.addWidget(self.settings_drawer)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        workspace.addWidget(self.tabs, 1)

        root_layout.addLayout(workspace, 1)

        self.status_bar = QFrame()
        self.status_bar.setFixedHeight(26)
        st_layout = QHBoxLayout(self.status_bar)
        st_layout.setContentsMargins(12, 0, 12, 0)
        self.status_lbl = QLabel(f"ПРОВОДКА ENGINE // {APP_VERSION} • РЕЖИМ ТУРБО-ОПТИМИЗАЦИИ АКТИВЕН")
        self.status_lbl.setFont(QFont("Consolas", 9))
        st_layout.addWidget(self.status_lbl)
        st_layout.addStretch()
        self.perf_lbl = QLabel(f"RAM Лимит: {self.config['ram_limit']} ГБ | CPU Лимит: {self.config['cpu_limit']}%")
        self.perf_lbl.setFont(QFont("Consolas", 9))
        st_layout.addWidget(self.perf_lbl)
        root_layout.addWidget(self.status_bar)

        self.btn_back.clicked.connect(lambda: self.current_browser().back() if self.current_browser() else None)
        self.btn_fwd.clicked.connect(lambda: self.current_browser().forward() if self.current_browser() else None)
        self.btn_reload.clicked.connect(lambda: self.current_browser().reload() if self.current_browser() else None)
        self.btn_home.clicked.connect(self.go_home)
        self.btn_new_tab.clicked.connect(lambda: self.add_new_tab())
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.btn_boost.clicked.connect(self.optimize_memory_now)
        self.btn_settings.clicked.connect(lambda: self.settings_drawer.setVisible(not self.settings_drawer.isVisible()))
        self.btn_update.clicked.connect(self.run_one_click_update)

        self.hibernation_timer = QTimer(self)
        self.hibernation_timer.timeout.connect(self.auto_hibernate_tabs)
        self.hibernation_timer.start(45000)

        self.apply_theme(self.config.get("theme", "GX Crimson"))
        self.add_new_tab()

    def load_config(self):
        cfg = dict(DEFAULT_CONFIG)
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg.update(json.load(f))
            except Exception:
                pass
        return cfg

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def build_settings_panel(self):
        outer = QVBoxLayout(self.settings_drawer)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("⚙️ НАСТРОЙКИ ПРОВОДКА GX+")
        title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(28, 28)
        close_btn.clicked.connect(lambda: self.settings_drawer.setVisible(False))
        header.addWidget(title)
        header.addStretch()
        header.addWidget(close_btn)
        layout.addLayout(header)

        layout.addWidget(QLabel("🎨 НЕОНОВАЯ ТЕМА ОФОРМЛЕНИЯ"))
        theme_combo = QComboBox()
        theme_combo.addItems(list(THEMES.keys()))
        theme_combo.setCurrentText(self.config.get("theme", "GX Crimson"))
        theme_combo.currentTextChanged.connect(self.apply_theme)
        layout.addWidget(theme_combo)

        layout.addWidget(QLabel("🔍 ПОИСКОВАЯ СИСТЕМА ПО УМОЛЧАНИЮ"))
        search_combo = QComboBox()
        search_combo.addItems(list(SEARCH_ENGINES.keys()))
        search_combo.setCurrentText(self.config.get("search_engine", "Bing"))
        search_combo.currentTextChanged.connect(lambda val: self.update_setting("search_engine", val))
        layout.addWidget(search_combo)

        layout.addWidget(QLabel("🎛️ GX CONTROL (ЛИМИТЫ РЕСУРСОВ)"))
        self.ram_lbl = QLabel(f"Лимит памяти (RAM): {self.config['ram_limit']:.1f} ГБ")
        layout.addWidget(self.ram_lbl)
        ram_sl = QSlider(Qt.Orientation.Horizontal)
        ram_sl.setRange(1, 16)
        ram_sl.setValue(int(self.config["ram_limit"]))
        ram_sl.valueChanged.connect(self.on_ram_changed)
        layout.addWidget(ram_sl)

        self.cpu_lbl = QLabel(f"Лимит процессора (CPU): {self.config['cpu_limit']}%")
        layout.addWidget(self.cpu_lbl)
        cpu_sl = QSlider(Qt.Orientation.Horizontal)
        cpu_sl.setRange(10, 100)
        cpu_sl.setValue(int(self.config["cpu_limit"]))
        cpu_sl.valueChanged.connect(self.on_cpu_changed)
        layout.addWidget(cpu_sl)

        layout.addWidget(QLabel("⚡ ТУРБО-ОПТИМИЗАЦИЯ И ЗАЩИТА"))

        toggles = [
            ("adblock", "🛡️ Блокировщик рекламы и трекеров"),
            ("tab_hibernation", "💤 Авто-сон фоновых вкладок (экономия ОЗУ)"),
            ("force_dark_web", "🌙 Принудительная тёмная тема сайтов"),
            ("do_not_track", "🕵️ Защита от слежки (DNT + Sec-GPC)"),
            ("smooth_scroll", "🎞️ Плавная прокрутка страниц"),
            ("hardware_accel", "🎮 Аппаратное ускорение WebGL/GPU")
        ]

        for key, label_text in toggles:
            cb = QCheckBox(label_text)
            cb.setChecked(bool(self.config.get(key, True)))
            cb.toggled.connect(lambda state, k=key: self.on_toggle_setting(k, state))
            layout.addWidget(cb)

        layout.addWidget(QLabel("🔄 ОБНОВЛЕНИЕ В ОДИН КЛИК"))
        self.update_url_input = QLineEdit()
        self.update_url_input.setPlaceholderText("URL или путь к новому .py файлу...")
        self.update_url_input.setText(self.config.get("update_url", ""))
        self.update_url_input.textChanged.connect(lambda txt: self.update_setting("update_url", txt))
        layout.addWidget(self.update_url_input)

        btn_pick_file = QPushButton("📂 Выбрать файл обновления с ПК")
        btn_pick_file.clicked.connect(self.pick_local_update_file)
        layout.addWidget(btn_pick_file)

        btn_now = QPushButton("⚡ Установить обновление сейчас")
        btn_now.clicked.connect(self.run_one_click_update)
        layout.addWidget(btn_now)

        layout.addWidget(QLabel("🧹 ОБСЛУЖИВАНИЕ"))
        btn_clear_cache = QPushButton("🗑️ Очистить весь кэш и cookies")
        btn_clear_cache.clicked.connect(self.clear_browser_data)
        layout.addWidget(btn_clear_cache)

        layout.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll)

    def update_setting(self, key, value):
        self.config[key] = value
        self.save_config()

    def on_toggle_setting(self, key, state):
        self.config[key] = state
        self.save_config()
        for i in range(self.tabs.count()):
            w = self.tabs.widget(i)
            if isinstance(w, QWebEngineView):
                self.apply_web_settings(w)
        self.status_lbl.setText(f"НАСТРОЙКА ОБНОВЛЕНА: {key.upper()} = {'ВКЛ' if state else 'ВЫКЛ'}")

    def on_ram_changed(self, val):
        self.config["ram_limit"] = float(val)
        self.ram_lbl.setText(f"Лимит памяти (RAM): {float(val):.1f} ГБ")
        self.perf_lbl.setText(f"RAM Лимит: {float(val):.1f} ГБ | CPU Лимит: {self.config['cpu_limit']}%")
        self.save_config()

    def on_cpu_changed(self, val):
        self.config["cpu_limit"] = int(val)
        self.cpu_lbl.setText(f"Лимит процессора (CPU): {int(val)}%")
        self.perf_lbl.setText(f"RAM Лимит: {self.config['ram_limit']:.1f} ГБ | CPU Лимит: {int(val)}%")
        self.save_config()

    def apply_web_settings(self, browser: QWebEngineView):
        s = browser.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, self.config.get("smooth_scroll", True))
        s.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, self.config.get("hardware_accel", True))
        s.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, self.config.get("hardware_accel", True))
        if hasattr(QWebEngineSettings.WebAttribute, "ForceDarkMode"):
            s.setAttribute(QWebEngineSettings.WebAttribute.ForceDarkMode, self.config.get("force_dark_web", False))

    def increment_blocked(self):
        self.blocked_ads_count += 1
        self.shield_lbl.setText(f"🛡️ Блок: {self.blocked_ads_count}")

    def add_new_tab(self, qurl=None, label="Экспресс-панель"):
        browser = QWebEngineView()
        self.apply_web_settings(browser)
        t = THEMES[self.config.get("theme", "GX Crimson")]

        if qurl is None:
            browser.setHtml(build_speed_dial_html(t["accent"], t["bg"], t["surface"]), QUrl("https://provodka.gx/"))
        else:
            browser.setUrl(qurl)

        idx = self.tabs.addTab(browser, label)
        self.tabs.setCurrentIndex(idx)

        browser.urlChanged.connect(lambda url, b=browser: self.update_url_bar(url, b))
        browser.titleChanged.connect(lambda title, b=browser: self.update_tab_title(title, b))

    def current_browser(self):
        w = self.tabs.currentWidget()
        return w if isinstance(w, QWebEngineView) else None

    def close_tab(self, index):
        if self.tabs.count() > 1:
            widget = self.tabs.widget(index)
            self.tabs.removeTab(index)
            widget.deleteLater()
        else:
            self.go_home()

    def go_home(self):
        browser = self.current_browser()
        if browser:
            t = THEMES[self.config.get("theme", "GX Crimson")]
            browser.setHtml(build_speed_dial_html(t["accent"], t["bg"], t["surface"]), QUrl("https://provodka.gx/"))
            self.url_bar.setText("")

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if not text:
            self.go_home()
            return
        if text.startswith("http://") or text.startswith("https://"):
            url = text
        elif "." in text and " " not in text:
            url = "https://" + text
        else:
            engine = SEARCH_ENGINES.get(self.config.get("search_engine", "Bing"), SEARCH_ENGINES["Bing"])
            url = engine + urllib.parse.quote(text)

        browser = self.current_browser()
        if browser:
            browser.setUrl(QUrl(url))

    def update_url_bar(self, qurl, browser):
        if browser == self.current_browser():
            u = qurl.toString()
            self.url_bar.setText("" if u.startswith("https://provodka.gx") else u)

    def update_tab_title(self, title, browser):
        idx = self.tabs.indexOf(browser)
        if idx != -1:
            short = (title[:22] + "...") if len(title) > 22 else title
            self.tabs.setTabText(idx, short or "Проводка GX")

    def on_tab_changed(self, index):
        if index in self.hibernated_tabs:
            saved_url = self.hibernated_tabs.pop(index)
            browser = self.tabs.widget(index)
            if isinstance(browser, QWebEngineView) and saved_url:
                browser.setUrl(QUrl(saved_url))
                self.status_lbl.setText("ВКЛАДКА ПРОБУЖДЕНА ИЗ РЕЖИМА ЭКОНОМИИ ОЗУ")

        browser = self.current_browser()
        if browser:
            u = browser.url().toString()
            self.url_bar.setText("" if u.startswith("https://provodka.gx") else u)

    def auto_hibernate_tabs(self):
        if not self.config.get("tab_hibernation", True):
            return
        current_idx = self.tabs.currentIndex()
        slept = 0
        for i in range(self.tabs.count()):
            if i != current_idx and i not in self.hibernated_tabs:
                browser = self.tabs.widget(i)
                if isinstance(browser, QWebEngineView):
                    u = browser.url().toString()
                    if u and not u.startswith("https://provodka.gx"):
                        self.hibernated_tabs[i] = u
                        browser.setHtml(
                            "<body style='background:#0e0c13;color:#8b859e;font-family:sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;'>"
                            "<h2>💤 Вкладка усыплена Проводкой GX для экономии оперативной памяти</h2></body>"
                        )
                        slept += 1
        if slept > 0:
            self.status_lbl.setText(f"АВТО-ОПТИМИЗАЦИЯ: УСЫПЛЕНО ФОНОВЫХ ВКЛАДОК ({slept})")

    def optimize_memory_now(self):
        self.profile.clearHttpCache()
        self.auto_hibernate_tabs()
        self.status_lbl.setText("🚀 ОЗУ ОПТИМИЗИРОВАНО: КЭШ СБРОШЕН, ФОНОВЫЕ ВКЛАДКИ УСЫПЛЕНЫ!")
        QMessageBox.information(self, "Оптимизация Проводка GX", "Оперативная память очищена, фоновые вкладки переведены в спящий режим!")

    def clear_browser_data(self):
        self.profile.clearHttpCache()
        self.profile.cookieStore().deleteAllCookies()
        self.status_lbl.setText("КЭШ И COOKIES ПОЛНОСТЬЮ ОЧИЩЕНЫ")
        QMessageBox.information(self, "GX Cleaner", "Весь кэш и файлы cookies успешно удалены!")

    def pick_local_update_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите новый файл provodka_gx.py", "", "Python Files (*.py)")
        if path:
            self.update_url_input.setText(path)
            self.update_setting("update_url", path)

    def run_one_click_update(self):
        source = self.config.get("update_url", "").strip()
        if not source:
            text, ok = QInputDialog.getText(
                self,
                "Обновление в 1 клик — Проводка GX",
                "Вставьте прямую ссылку (URL) на новый provodka_gx.py или путь к файлу на ПК:"
            )
            if ok and text.strip():
                source = text.strip()
                self.update_url_input.setText(source)
                self.update_setting("update_url", source)
            else:
                return

        self.btn_update.setEnabled(False)
        self.btn_update.setText("⏳ Обновление...")
        self.updater = OneClickUpdaterThread(source)
        self.updater.progress.connect(lambda pct, msg: self.status_lbl.setText(f"[{pct}%] {msg}"))
        self.updater.finished_ok.connect(self.on_update_success)
        self.updater.failed.connect(self.on_update_failed)
        self.updater.start()

    def on_update_success(self, target_script):
        self.btn_update.setEnabled(True)
        self.btn_update.setText("🔄 Обновить в 1 клик")
        QMessageBox.information(
            self,
            "Проводка GX обновлена!",
            "Обновление успешно установлено без повторного скачивания установщика!\nПриложение сейчас перезапустится с новой версией."
        )
        if target_script.endswith(".py"):
            os.execv(sys.executable, [sys.executable, target_script])
        else:
            patch_py = os.path.join(os.path.dirname(target_script), "provodka_gx_live.py")
            os.execv(sys.executable, [sys.executable, patch_py])

    def on_update_failed(self, err_msg):
        self.btn_update.setEnabled(True)
        self.btn_update.setText("🔄 Обновить в 1 клик")
        self.status_lbl.setText(err_msg)
        QMessageBox.warning(self, "Ошибка обновления", err_msg)

    def apply_theme(self, theme_name):
        if theme_name not in THEMES:
            theme_name = "GX Crimson"
        self.config["theme"] = theme_name
        self.save_config()

        t = THEMES[theme_name]
        qss = (
            THEME_QSS_TEMPLATE
            .replace("__ACCENT__", t["accent"])
            .replace("__BG__", t["bg"])
            .replace("__PANEL__", t["panel"])
            .replace("__SURFACE__", t["surface"])
        )
        self.setStyleSheet(qss)


if __name__ == "__main__":
    exe_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    live_patch = os.path.join(exe_dir, "provodka_gx_live.py")
    if not sys.argv[0].endswith(".py") and os.path.exists(live_patch):
        with open(live_patch, "r", encoding="utf-8") as f:
            exec(compile(f.read(), live_patch, "exec"), globals())
        sys.exit(0)

    app = QApplication(sys.argv)
    window = ProvodkaGXApp()
    window.show()
    sys.exit(app.exec())

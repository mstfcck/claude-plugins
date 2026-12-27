"""Selectors for Gemini Web (gemini.google.com/app).

The Turkish labels are data, not text of ours: Gemini shows them to an account set to Turkish.
"""

from __future__ import annotations

GEMINI_BASE_URL = "https://gemini.google.com"
GEMINI_APP_URL = "https://gemini.google.com/app"

PROMPT_INPUT_SELECTORS = [
    'rich-textarea div[contenteditable="true"]',
    'div.ql-editor[contenteditable="true"]',
    'div[role="textbox"][contenteditable="true"]',
    'textarea[aria-label*="Gemini" i]',
    'div[contenteditable="true"][aria-label*="prompt" i]',
    'div[contenteditable="true"][aria-label*="Gemini" i]',
    'div[contenteditable="true"][data-placeholder*="Gemini" i]',
]

SEND_BUTTON_SELECTORS = [
    'button[aria-label*="Send" i]',
    'button[aria-label*="Gönder" i]',
    'button.send-button',
    'button[data-test-id="send-button"]',
    'button[mattooltip*="Send" i]',
]

STOP_BUTTON_SELECTORS = [
    'button[aria-label*="Stop" i]',
    'button[aria-label*="Durdur" i]',
    'button[aria-label*="Cancel" i]',
    'button[aria-label*="İptal" i]',
    'button.stop-button',
]

PLUS_MENU_SELECTORS = [
    'button[aria-label*="Open upload" i]',
    'button[aria-label*="Add files" i]',
    'button[aria-label*="Upload" i]',
    'button[aria-label*="Tools" i]',
    'button[aria-label*="Araçlar" i]',
    'button[aria-label*="Dosya" i]',
    'button[aria-label*="Ekle" i]',
    'button[aria-label*="More" i][aria-haspopup="menu"]',
    'uploader button',
    'input-area-v2 button[aria-expanded]',
    'button.upload-card-button',
]

MODEL_PICKER_SELECTORS = [
    'bard-mode-switcher button',
    'button[data-test-id="bard-mode-menu-button"]',
    'button[aria-label*="model" i]',
    'button[aria-label*="mode" i]',
    'input-area-v2 button[aria-haspopup="menu"]:has-text("High")',
    'input-area-v2 button[aria-haspopup="menu"]:has-text("Pro")',
    'input-area-v2 button[aria-haspopup="menu"]:has-text("Flash")',
    'input-area-v2 button[aria-haspopup="menu"]:has-text("Thinking")',
    'input-area-v2 button[aria-haspopup="listbox"]',
]

RESPONSE_CONTAINER_SELECTORS = [
    "model-response",
    "message-content.model-response-text",
    '[data-test-id="model-response"]',
]

RESPONSE_TEXT_SELECTORS = [
    "model-response message-content",
    "model-response .markdown",
    "message-content",
]

USER_MESSAGE_SELECTORS = [
    "user-query .query-text",
    "user-query",
    '[data-test-id="user-query"]',
]

AUTO_MODEL_LABELS = ["Auto", "Otomatik"]

# The submenu at the end of the model menu. The picker shows the level after the model's name, but not Low.
THINKING_LEVEL_MENU_SELECTOR = 'gem-menu-item[role="menuitem"][aria-haspopup="true"]'
THINKING_LEVEL_LABELS = {"low": ["Low", "Düşük"], "medium": ["Medium", "Orta"], "high": ["High", "Yüksek"]}

CANVAS_PANEL_SELECTORS = [
    'immersive-entry-chip mat-button-toggle[value="code"]',
    "immersive-entry-chip .monaco-editor",
    "immersive-editor",
    "code-immersive-panel",
    "response-element immersive-panel",
    '[data-test-id="canvas-panel"]',
    ".immersive-artifact-container",
    ".canvas-container",
]

CANVAS_CONTENT_SELECTORS = [
    "immersive-editor .cm-content",
    "immersive-editor .monaco-editor .view-lines",
    "immersive-editor [contenteditable='true']",
    "immersive-editor pre",
    "code-immersive-panel pre",
    "code-immersive-panel .cm-content",
    '[data-test-id="canvas-content"]',
    ".immersive-artifact-container .markdown",
    ".immersive-artifact-container pre",
]

TOOL_MODE_LABELS: dict[str, list[str]] = {
    "search_google": ["Search Google", "Google'da ara", "Google Arama"],
    "create_image": ["Create image", "Create images", "Görsel oluştur", "Resim oluştur"],
    "create_video": ["Create video", "Video oluştur"],
    "create_music": ["Create music", "Müzik oluştur"],
    "canvas": ["Canvas", "Tuval"],
    "deep_research": ["Deep research", "Deep Research", "Derin araştırma", "Derin Araştırma"],
    "guided_learning": ["Guided learning", "Rehberli öğrenme"],
}

UPLOAD_MENU_LABELS: dict[str, list[str]] = {
    "upload_files": ["Upload files", "Upload file", "Dosya yükle", "Dosyaları yükle"],
    "add_from_drive": ["Add from Drive", "Drive'dan ekle", "Google Drive"],
    "more_uploads": ["More uploads", "Daha fazla yükleme", "Diğer yüklemeler"],
}

UPLOAD_PROGRESS_SELECTORS = ["uploader-file-preview mat-spinner", 'uploader-file-preview [role="progressbar"]']

SIDEBAR_SECTIONS: dict[str, dict[str, object]] = {
    "new_chat": {"labels": ["New chat", "Yeni sohbet"], "url": f"{GEMINI_APP_URL}"},
    "library": {"labels": ["Library", "Kitaplık", "Kütüphane"], "url": f"{GEMINI_BASE_URL}/mylibrary"},
    "images": {"labels": ["Images", "Görseller", "Resimler"], "url": None},
    "scheduled": {"labels": ["Scheduled", "Planlanmış", "Zamanlanmış"], "url": f"{GEMINI_BASE_URL}/scheduled"},
    "customize": {"labels": ["Customize", "Özelleştir", "Gems", "Gem yöneticisi"], "url": f"{GEMINI_BASE_URL}/gems/view"},
    "videos": {"labels": ["Videos", "Videolar"], "url": None},
    "activity": {"labels": ["Activity", "Etkinlik"], "url": None},
    "new_notebook": {"labels": ["New notebook", "Yeni not defteri"], "url": None},
    "all_notebooks": {"labels": ["All notebooks", "Tüm not defterleri"], "url": None},
}

DEEP_RESEARCH_START_LABELS = ["Start research", "Araştırmayı başlat", "Begin research"]
DEEP_RESEARCH_EXPORT_LABELS = ["Export to Docs", "Google Dokümanlar'a aktar", "Dokümanlar'a aktar"]

SIDEBAR_CLOSED_SELECTOR = 'button[data-test-id="side-nav-sparkle-button"][aria-expanded="false"]'

SIDEBAR_TOGGLE_SELECTORS = [
    'button[aria-label*="Main menu" i]',
    'button[aria-label*="Ana menü" i]',
    'button[aria-label*="Expand menu" i]',
    'button[aria-label*="navigation" i]',
    'button[data-test-id="side-nav-menu-button"]',
]

TEMP_CHAT_SELECTORS = [
    'button[aria-label*="Temporary chat" i]',
    'button[aria-label*="Geçici sohbet" i]',
    'a[aria-label*="Temporary chat" i]',
]

SEARCH_CHAT_SELECTORS = [
    'button[aria-label*="Search" i]',
    'button[aria-label*="Ara" i]',
    'input[placeholder*="Search" i]',
    'input[placeholder*="Ara" i]',
]

RESPONSE_ACTION_LABELS: dict[str, list[str]] = {
    "copy": ["Copy", "Kopyala", "Copy response", "Yanıtı kopyala"],
    "export_docs": ["Export to Docs", "Google Dokümanlar'a aktar", "Dokümanlar'a aktar"],
    "draft_gmail": ["Draft in Gmail", "Gmail'de taslak oluştur"],
    "share": ["Share & export", "Paylaş ve dışa aktar", "Share", "Paylaş"],
    "more": ["More", "Daha fazla"],
    "modify": ["Modify response", "Yanıtı değiştir"],
    "good": ["Good response", "İyi yanıt"],
    "bad": ["Bad response", "Kötü yanıt"],
}

# Gemini also runs signed out, on the same URL. These links do not depend on the page language.
SIGNED_IN_SELECTOR = 'a[href*="accounts.google.com/SignOutOptions"]'
SIGNED_OUT_SELECTOR = 'a[href*="accounts.google.com/ServiceLogin"]'
SIGNED_OUT_NOTE = (
    "Nobody is signed in to Google in this Chrome window. Tell the user what works now: plain prompts with the "
    "default model, and reading the answer. These need a sign-in: other models, tools such as image, video, music, "
    "Canvas and Deep research, file and Drive uploads, saved chats, notebooks, Gems and scheduled actions. "
    "The user signs in in that window themselves."
)

# A dialog that covers the page, such as Google's cookie choice.
DIALOG_SELECTORS = ["mat-dialog-container", '[role="dialog"][aria-modal="true"]']

MODEL_OPTION_SELECTOR = '[role="menuitemradio"], [role="option"], [data-test-id^="bard-mode-option"]'
MENU_ITEM_SELECTOR = '[role="menuitem"], [role="menuitemcheckbox"], [role="menuitemradio"], [role="option"]'

DESELECT_TOOL_SELECTORS = [
    'button[aria-label^="Deselect" i]',
    'button[aria-label*="Seçimi kaldır" i]',
    'button[aria-label^="Remove" i]',
    'button[aria-label*="Kaldır" i]',
]

LOGIN_URL_FRAGMENTS = ["accounts.google.com", "ServiceLogin", "signin"]

# Below the prompt box when Create image is on.
IMAGE_OPTION_CHIPS = "input-companion-chip button"
IMAGE_OPTION_ITEMS = 'input-companion-item[role="menuitemradio"]'
ASPECT_RATIOS = ["1:1", "9:16", "3:4", "4:3", "16:9"]
IMAGE_FORMAT_LABELS = {"image": ["Image", "Görsel", "Resim"], "gif": ["GIF"]}

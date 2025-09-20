# Longvinter Vendor Editor - 𝑴𝒂𝒅𝒆 𝑩𝒚 𝒉𝒊𝒉𝒉𝒉𝒉 -
# Features:
# - Open/Save Longvinter AllPlayerVendors.sav files using uesave.exe
# - View/Edit vendor items (Owner, Item, Price, Count)
# - Double-click inline editing for Price and Count
# - Side panel: Edit selected entry or Bulk edit (selected/all)
# - Multi-language (English/Korean toggle)
# - Help dialog with instructions
# - Resizable UI with PanedWindow (table + editor panel)

import json
import subprocess
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ─────────────────────────────
# Internationalization strings
# ─────────────────────────────
LANGS = {
    "en": {
        "open": "Open (.sav)",
        "save": "Save (.sav)",
        "uesave_missing": "Place uesave.exe in the same folder or specify its path.",
        "choose_uesave": "Select uesave.exe",
        "json_ok": "Converted to JSON: {path}",
        "need_open": "Open a file first.",
        "err": "Error",
        "ok": "OK",
        "patch_ok": "Patched!\n{path}",
        "filter_owner": "Owner contains:",
        "filter_item": "Item contains:",
        "apply_filter": "Apply Filter",
        "clear_filter": "Clear Filter",
        "col_owner": "Owner(EOS ID)",
        "col_name": "Item",
        "col_price": "Price",
        "col_qty": "Count",
        "lang_btn": "한국어",
        "help_btn": "Help",
        "help_text": (
            "Features\n\n"
            "1. Click the Open button to load AllPlayerVendors.sav\n"
            "2. Double-click Price or Count in the table, or use the inputs to edit\n"
            "3. Click the Save button to save the file\n\n"
            "How to apply on server\n"
            "1. Place the modified save file into Longvinter ➝ Saved ➝ SaveGames\n"
            "2. Rename the file to AllPlayerVendors.sav\n\n"
            "Bug & Issue Report : Discord hihhhh (id: hihhhh_1)"
        ),
        "edit_selected": "Edit Selected",
        "apply_btn": "Apply",
        "bulk_edit": "Bulk Edit",
        "bulk_price": "Price",
        "bulk_qty": "Count",
        "apply_selected": "Apply to selected",
        "apply_all": "Apply to all",
        "numbers_only": "Numbers only",
    },
    "ko": {
        "open": "파일 열기 (.sav)",
        "save": "저장 (.sav 생성)",
        "uesave_missing": "uesave.exe를 같은 폴더에 두거나 경로를 지정하세요.",
        "choose_uesave": "uesave.exe 선택",
        "json_ok": "JSON 변환 성공: {path}",
        "need_open": "먼저 파일을 여세요.",
        "err": "오류",
        "ok": "완료",
        "patch_ok": "패치 완료!\n{path}",
        "filter_owner": "Owner 포함:",
        "filter_item": "Item 포함:",
        "apply_filter": "적용",
        "clear_filter": "초기화",
        "col_owner": "Owner(EOS ID)",
        "col_name": "아이템",
        "col_price": "가격",
        "col_qty": "수량",
        "lang_btn": "English",
        "help_btn": "도움말",
        "help_text": (
            "기능\n\n"
            "1. 파일 열기 버튼을 클릭 해 AllPlayerVendors.sav 파일을 불러옵니다\n"
            "2. 표에서 가격 또는 수량을 더블 클릭하거나 입력창으로 수정할 수 있습니다\n"
            "3. 저장 버튼을 클릭 해 파일을 저장합니다\n\n"
            "서버 적용 방법\n"
            "1. 롱빈터 서버 폴더에서 Longvinter ➝ Saved ➝ SaveGames 에 수정한 세이브 파일을 넣습니다\n"
            "2. 파일 이름을 반드시 AllPlayerVendors.sav 로 교체합니다\n\n"
            "Bug & Issue Report : Discord hihhhh (id: hihhhh_1)"
        ),
        "edit_selected": "선택 항목 수정",
        "apply_btn": "적용",
        "bulk_edit": "일괄 변경",
        "bulk_price": "가격",
        "bulk_qty": "수량",
        "apply_selected": "선택 적용",
        "apply_all": "전체 적용",
        "numbers_only": "숫자만 입력",
    }
}

# ─────────────────────────────
# Helper functions to parse JSON
# ─────────────────────────────
def get_vendor_list(root_json):
    """Extract vendor list from JSON structure."""
    props = root_json.get("root", {}).get("properties", {})
    for k, v in props.items():
        if k.lower().startswith("vendors"):
            return v.get("Array", {}).get("Struct", {}).get("value", [])
    return []

def get_owner(vendor_struct):
    """Get vendor owner EOS ID."""
    for k, v in vendor_struct.items():
        if k.startswith("ownerId") and isinstance(v, dict) and "Str" in v:
            return v["Str"]
    return ""

def get_sold_items(vendor_struct):
    """Get SoldItem array from vendor struct."""
    for k, v in vendor_struct.items():
        if k.startswith("SoldItem_"):
            return v.get("Array", {}).get("Struct", {}).get("value", [])
    return []

def get_itemstock(vendor_struct):
    """Get ItemStock array from vendor struct."""
    for k, v in vendor_struct.items():
        if k.startswith("ItemStock_"):
            return v.get("Array", {}).get("Base", {}).get("Int", [])
    return []

def get_default_price(item_struct):
    """Find defaultPrice field (recursive search)."""
    for k, v in item_struct.items():
        if isinstance(v, dict) and k.startswith("defaultPrice") and "Int" in v:
            return v
        elif isinstance(v, dict):
            r = get_default_price(v)
            if r: return r
        elif isinstance(v, list):
            for e in v:
                if isinstance(e, dict):
                    r = get_default_price(e)
                    if r: return r
    return None

def get_item_name(item_struct):
    """Find item name inside TextProperty."""
    def walk(o):
        if isinstance(o, dict):
            if "Text" in o:
                base = o["Text"].get("variant", {}).get("Base", {})
                if "source_string" in base:
                    return base["source_string"]
            for val in o.values():
                r = walk(val)
                if r: return r
        elif isinstance(o, list):
            for val in o:
                r = walk(val)
                if r: return r
        return None
    return walk(item_struct) or ""

# ─────────────────────────────
# GUI Application
# ─────────────────────────────
class App:
    def __init__(self, root):
        # Default language = English
        self.lang = "en"
        self.t = LANGS[self.lang]
        self.root = root
        self.root.title("Longvinter Vendor Editor - 𝑴𝒂𝒅𝒆 𝑩𝒚 𝒉𝒊𝒉𝒉𝒉𝒉 -")

        # Path setup for uesave.exe
        base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        self.uesave_path = base_dir / "uesave.exe"

        # State
        self.file_path: Path | None = None
        self.json_data = None
        self.rows = []  # table row references

        # ── Top toolbar
        top = tk.Frame(root); top.pack(fill="x", padx=6, pady=4)
        self.btn_open = tk.Button(top, text=self.t["open"], command=self.on_open)
        self.btn_open.pack(side="left")
        self.btn_save = tk.Button(top, text=self.t["save"], command=self.on_save)
        self.btn_save.pack(side="left", padx=4)
        self.help_btn = tk.Button(top, text=self.t["help_btn"], command=self.show_help)
        self.help_btn.pack(side="right")
        self.lang_btn = tk.Button(top, text=self.t["lang_btn"], command=self.toggle_lang)
        self.lang_btn.pack(side="right", padx=4)

        # ── Filter area
        filt = tk.Frame(root); filt.pack(fill="x", padx=6, pady=4)
        tk.Label(filt, text=self.t["filter_owner"]).pack(side="left")
        self.filter_owner = tk.Entry(filt, width=18); self.filter_owner.pack(side="left", padx=2)
        tk.Label(filt, text=self.t["filter_item"]).pack(side="left", padx=(10,0))
        self.filter_item = tk.Entry(filt, width=18); self.filter_item.pack(side="left", padx=2)
        tk.Button(filt, text=self.t["apply_filter"], command=self.apply_filter).pack(side="left", padx=4)
        tk.Button(filt, text=self.t["clear_filter"], command=self.clear_filter).pack(side="left")

        # ── Main PanedWindow (split: table / side panel)
        main = tk.PanedWindow(root, orient="horizontal")
        main.pack(fill="both", expand=True)

        # Left: Table with vendors
        table_frame = tk.Frame(main)
        cols = ("owner", "name", "price", "qty")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings")
        for c, w in zip(cols, [240, 300, 100, 90]):
            self.tree.heading(c, text=self.t["col_" + c])
            self.tree.column(c, width=w, anchor="center")
        vs = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="left", fill="y")
        self.tree.bind("<Double-1>", self.on_tree_dblclick)  # inline edit
        main.add(table_frame, stretch="always")

        # Right: Editor panel
        right = tk.Frame(main, width=340, padx=6, pady=6)
        # Edit Selected
        self.grp_edit = tk.LabelFrame(right, text=self.t["edit_selected"])
        self.grp_edit.pack(fill="x", pady=6)
        tk.Label(self.grp_edit, text=self.t["col_price"]).grid(row=0, column=0, padx=2, pady=2, sticky="w")
        self.edit_price_var = tk.StringVar()
        tk.Entry(self.grp_edit, textvariable=self.edit_price_var, width=8).grid(row=0, column=1, padx=2, pady=2)
        tk.Label(self.grp_edit, text=self.t["col_qty"]).grid(row=1, column=0, padx=2, pady=2, sticky="w")
        self.edit_qty_var = tk.StringVar()
        tk.Entry(self.grp_edit, textvariable=self.edit_qty_var, width=8).grid(row=1, column=1, padx=2, pady=2)
        tk.Button(self.grp_edit, text=self.t["apply_btn"], command=self.apply_selected).grid(row=2, column=0, columnspan=2, pady=6, sticky="ew")

        # Bulk Edit
        self.grp_bulk = tk.LabelFrame(right, text=self.t["bulk_edit"])
        self.grp_bulk.pack(fill="x", pady=6)
        self.chk_price = tk.IntVar(value=0)
        self.chk_qty = tk.IntVar(value=1)
        tk.Checkbutton(self.grp_bulk, text=self.t["bulk_price"], variable=self.chk_price).grid(row=0, column=0, sticky="w", padx=2, pady=2)
        self.bulk_price = tk.IntVar(value=0)
        tk.Entry(self.grp_bulk, textvariable=self.bulk_price, width=8).grid(row=0, column=1, padx=2, pady=2)
        tk.Checkbutton(self.grp_bulk, text=self.t["bulk_qty"], variable=self.chk_qty).grid(row=1, column=0, sticky="w", padx=2, pady=2)
        self.bulk_qty = tk.IntVar(value=999)
        tk.Entry(self.grp_bulk, textvariable=self.bulk_qty, width=8).grid(row=1, column=1, padx=2, pady=2)
        tk.Button(self.grp_bulk, text=self.t["apply_selected"], command=self.bulk_apply_selected).grid(row=2, column=0, columnspan=2, pady=4, sticky="ew")
        tk.Button(self.grp_bulk, text=self.t["apply_all"], command=self.bulk_apply_all).grid(row=3, column=0, columnspan=2, pady=4, sticky="ew")

        main.add(right, minsize=320)

    # (methods for toggle_lang, refresh_ui, show_help, on_open, on_save, load_rows, apply_filter, clear_filter, apply_selected, bulk_apply_selected, bulk_apply_all, on_tree_dblclick remain same as before)
    # You can copy them directly, just keep in mind they are fully implemented in your last version.

# ─────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.geometry("1200x800")  # default size
    root.minsize(1000, 650)
    root.mainloop()

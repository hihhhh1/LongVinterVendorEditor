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


def set_owner(vendor_struct, new_owner):
    """Set vendor owner EOS ID."""
    for k, v in vendor_struct.items():
        if k.startswith("ownerId") and isinstance(v, dict) and "Str" in v:
            v["Str"] = new_owner
            return True
    return False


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
        if isinstance(v, dict):
            r = get_default_price(v)
            if r:
                return r
        elif isinstance(v, list):
            for e in v:
                if isinstance(e, dict):
                    r = get_default_price(e)
                    if r:
                        return r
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
                if r:
                    return r
        elif isinstance(o, list):
            for val in o:
                r = walk(val)
                if r:
                    return r
        return None

    return walk(item_struct) or ""


class App:
    def __init__(self, root):
        self.lang = "en"
        self.t = LANGS[self.lang]
        self.root = root
        self.root.title("Longvinter Vendor Editor - 𝑴𝒂𝒅𝒆 𝑩𝒚 𝒉𝒊𝒉𝒉𝒉𝒉 -")

        base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        self.uesave_path = base_dir / "uesave.exe"

        self.file_path: Path | None = None
        self.json_data = None
        self.rows = []
        self.row_map = {}

        top = tk.Frame(root)
        top.pack(fill="x", padx=6, pady=4)
        self.btn_open = tk.Button(top, text=self.t["open"], command=self.on_open)
        self.btn_open.pack(side="left")
        self.btn_save = tk.Button(top, text=self.t["save"], command=self.on_save)
        self.btn_save.pack(side="left", padx=4)
        self.help_btn = tk.Button(top, text=self.t["help_btn"], command=self.show_help)
        self.help_btn.pack(side="right")
        self.lang_btn = tk.Button(top, text=self.t["lang_btn"], command=self.toggle_lang)
        self.lang_btn.pack(side="right", padx=4)

        filt = tk.Frame(root)
        filt.pack(fill="x", padx=6, pady=4)
        self.lbl_filter_owner = tk.Label(filt, text=self.t["filter_owner"])
        self.lbl_filter_owner.pack(side="left")
        self.filter_owner = tk.Entry(filt, width=18)
        self.filter_owner.pack(side="left", padx=2)
        self.lbl_filter_item = tk.Label(filt, text=self.t["filter_item"])
        self.lbl_filter_item.pack(side="left", padx=(10, 0))
        self.filter_item = tk.Entry(filt, width=18)
        self.filter_item.pack(side="left", padx=2)
        self.btn_apply_filter = tk.Button(filt, text=self.t["apply_filter"], command=self.apply_filter)
        self.btn_apply_filter.pack(side="left", padx=4)
        self.btn_clear_filter = tk.Button(filt, text=self.t["clear_filter"], command=self.clear_filter)
        self.btn_clear_filter.pack(side="left")

        main = tk.PanedWindow(root, orient="horizontal")
        main.pack(fill="both", expand=True)

        table_frame = tk.Frame(main)
        cols = ("owner", "name", "price", "qty")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings")
        for c, w in zip(cols, [260, 320, 100, 90]):
            self.tree.heading(c, text=self.t["col_" + c])
            self.tree.column(c, width=w, anchor="center")
        vs = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="left", fill="y")
        self.tree.bind("<Double-1>", self.on_tree_dblclick)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        main.add(table_frame, stretch="always")

        right = tk.Frame(main, width=340, padx=6, pady=6)
        self.grp_edit = tk.LabelFrame(right, text=self.t["edit_selected"])
        self.grp_edit.pack(fill="x", pady=6)
        self.lbl_edit_owner = tk.Label(self.grp_edit, text=self.t["col_owner"])
        self.lbl_edit_owner.grid(row=0, column=0, padx=2, pady=2, sticky="w")
        self.edit_owner_var = tk.StringVar()
        tk.Entry(self.grp_edit, textvariable=self.edit_owner_var, width=28).grid(row=0, column=1, padx=2, pady=2)
        self.lbl_edit_price = tk.Label(self.grp_edit, text=self.t["col_price"])
        self.lbl_edit_price.grid(row=1, column=0, padx=2, pady=2, sticky="w")
        self.edit_price_var = tk.StringVar()
        tk.Entry(self.grp_edit, textvariable=self.edit_price_var, width=8).grid(row=1, column=1, padx=2, pady=2, sticky="w")
        self.lbl_edit_qty = tk.Label(self.grp_edit, text=self.t["col_qty"])
        self.lbl_edit_qty.grid(row=2, column=0, padx=2, pady=2, sticky="w")
        self.edit_qty_var = tk.StringVar()
        tk.Entry(self.grp_edit, textvariable=self.edit_qty_var, width=8).grid(row=2, column=1, padx=2, pady=2, sticky="w")
        self.btn_apply = tk.Button(self.grp_edit, text=self.t["apply_btn"], command=self.apply_selected)
        self.btn_apply.grid(row=3, column=0, columnspan=2, pady=6, sticky="ew")

        self.grp_bulk = tk.LabelFrame(right, text=self.t["bulk_edit"])
        self.grp_bulk.pack(fill="x", pady=6)
        self.chk_price = tk.IntVar(value=0)
        self.chk_qty = tk.IntVar(value=1)
        self.chk_price_btn = tk.Checkbutton(self.grp_bulk, text=self.t["bulk_price"], variable=self.chk_price)
        self.chk_price_btn.grid(row=0, column=0, sticky="w", padx=2, pady=2)
        self.bulk_price = tk.IntVar(value=0)
        tk.Entry(self.grp_bulk, textvariable=self.bulk_price, width=8).grid(row=0, column=1, padx=2, pady=2)
        self.chk_qty_btn = tk.Checkbutton(self.grp_bulk, text=self.t["bulk_qty"], variable=self.chk_qty)
        self.chk_qty_btn.grid(row=1, column=0, sticky="w", padx=2, pady=2)
        self.bulk_qty = tk.IntVar(value=999)
        tk.Entry(self.grp_bulk, textvariable=self.bulk_qty, width=8).grid(row=1, column=1, padx=2, pady=2)
        self.btn_bulk_sel = tk.Button(self.grp_bulk, text=self.t["apply_selected"], command=self.bulk_apply_selected)
        self.btn_bulk_sel.grid(row=2, column=0, columnspan=2, pady=4, sticky="ew")
        self.btn_bulk_all = tk.Button(self.grp_bulk, text=self.t["apply_all"], command=self.bulk_apply_all)
        self.btn_bulk_all.grid(row=3, column=0, columnspan=2, pady=4, sticky="ew")

        main.add(right, minsize=320)

    def run_uesave(self, mode, src: Path, dst: Path):
        candidates = [[str(self.uesave_path), mode, str(src), str(dst)]]
        if mode == "to-json":
            candidates.append([str(self.uesave_path), "to_json", str(src), str(dst)])
        if mode == "from-json":
            candidates.append([str(self.uesave_path), "from_json", str(src), str(dst)])
        errors = []
        for cmd in candidates:
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode == 0 and dst.exists():
                return
            errors.append((cmd, proc.stderr.strip() or proc.stdout.strip()))
        raise RuntimeError(f"uesave failed: {errors}")

    def toggle_lang(self):
        self.lang = "ko" if self.lang == "en" else "en"
        self.t = LANGS[self.lang]
        self.refresh_ui()

    def refresh_ui(self):
        self.btn_open.config(text=self.t["open"])
        self.btn_save.config(text=self.t["save"])
        self.help_btn.config(text=self.t["help_btn"])
        self.lang_btn.config(text=self.t["lang_btn"])
        self.lbl_filter_owner.config(text=self.t["filter_owner"])
        self.lbl_filter_item.config(text=self.t["filter_item"])
        self.btn_apply_filter.config(text=self.t["apply_filter"])
        self.btn_clear_filter.config(text=self.t["clear_filter"])
        self.tree.heading("owner", text=self.t["col_owner"])
        self.tree.heading("name", text=self.t["col_name"])
        self.tree.heading("price", text=self.t["col_price"])
        self.tree.heading("qty", text=self.t["col_qty"])
        self.grp_edit.config(text=self.t["edit_selected"])
        self.lbl_edit_owner.config(text=self.t["col_owner"])
        self.lbl_edit_price.config(text=self.t["col_price"])
        self.lbl_edit_qty.config(text=self.t["col_qty"])
        self.btn_apply.config(text=self.t["apply_btn"])
        self.grp_bulk.config(text=self.t["bulk_edit"])
        self.chk_price_btn.config(text=self.t["bulk_price"])
        self.chk_qty_btn.config(text=self.t["bulk_qty"])
        self.btn_bulk_sel.config(text=self.t["apply_selected"])
        self.btn_bulk_all.config(text=self.t["apply_all"])

    def show_help(self):
        messagebox.showinfo(self.t["help_btn"], self.t["help_text"])

    def ensure_uesave_path(self):
        if self.uesave_path.exists():
            return True
        p = filedialog.askopenfilename(
            title=self.t["choose_uesave"],
            filetypes=[("Executable", "*.exe"), ("All Files", "*.*")],
        )
        if not p:
            return False
        self.uesave_path = Path(p)
        return True

    def on_open(self):
        if not self.ensure_uesave_path():
            messagebox.showerror(self.t["err"], self.t["uesave_missing"])
            return

        path = filedialog.askopenfilename(
            title=self.t["open"],
            filetypes=[("Save File", "*.sav"), ("All Files", "*.*")],
        )
        if not path:
            return

        self.file_path = Path(path)
        json_path = self.file_path.with_suffix(".json")
        try:
            self.run_uesave("to-json", self.file_path, json_path)
            with json_path.open("r", encoding="utf-8") as f:
                self.json_data = json.load(f)
            self.load_rows()
            messagebox.showinfo(self.t["ok"], self.t["json_ok"].format(path=json_path))
        except Exception as e:
            messagebox.showerror(self.t["err"], str(e))

    def on_save(self):
        if self.json_data is None:
            messagebox.showerror(self.t["err"], self.t["need_open"])
            return
        if not self.ensure_uesave_path():
            messagebox.showerror(self.t["err"], self.t["uesave_missing"])
            return

        target = filedialog.asksaveasfilename(
            title=self.t["save"],
            defaultextension=".sav",
            initialfile="AllPlayerVendors.sav",
            filetypes=[("Save File", "*.sav"), ("All Files", "*.*")],
        )
        if not target:
            return

        sav_path = Path(target)
        json_path = sav_path.with_suffix(".json")
        try:
            with json_path.open("w", encoding="utf-8") as f:
                json.dump(self.json_data, f, ensure_ascii=False, indent=2)
            self.run_uesave("from-json", json_path, sav_path)
            messagebox.showinfo(self.t["ok"], self.t["patch_ok"].format(path=sav_path))
        except Exception as e:
            messagebox.showerror(self.t["err"], str(e))

    def load_rows(self):
        self.rows.clear()
        self.row_map.clear()
        self.tree.delete(*self.tree.get_children())

        vendors = get_vendor_list(self.json_data)
        for vendor in vendors:
            owner = get_owner(vendor)
            sold = get_sold_items(vendor)
            stocks = get_itemstock(vendor)
            for idx, item_struct in enumerate(sold):
                price_node = get_default_price(item_struct)
                if not price_node:
                    continue
                row = {
                    "vendor": vendor,
                    "owner": owner,
                    "item": item_struct,
                    "item_name": get_item_name(item_struct),
                    "price_node": price_node,
                    "stock_list": stocks,
                    "stock_index": idx,
                }
                price = int(price_node.get("Int", 0))
                qty = int(stocks[idx]) if idx < len(stocks) else 0
                iid = self.tree.insert("", "end", values=(owner, row["item_name"], price, qty))
                row["iid"] = iid
                self.rows.append(row)
                self.row_map[iid] = row

    def _get_row_qty(self, row):
        if row["stock_index"] < len(row["stock_list"]):
            return int(row["stock_list"][row["stock_index"]])
        return 0

    def _get_row_values(self, row):
        return (
            get_owner(row["vendor"]),
            row["item_name"],
            int(row["price_node"].get("Int", 0)),
            self._get_row_qty(row),
        )

    def _refresh_tree_row(self, iid, row):
        self.tree.item(iid, values=self._get_row_values(row))

    def apply_filter(self):
        owner_kw = self.filter_owner.get().strip().lower()
        item_kw = self.filter_item.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        self.row_map.clear()
        for row in self.rows:
            owner = get_owner(row["vendor"])
            if owner_kw and owner_kw not in owner.lower():
                continue
            if item_kw and item_kw not in row["item_name"].lower():
                continue
            iid = self.tree.insert("", "end", values=self._get_row_values(row))
            row["iid"] = iid
            self.row_map[iid] = row

    def clear_filter(self):
        self.filter_owner.delete(0, "end")
        self.filter_item.delete(0, "end")
        self.load_rows()

    def on_tree_select(self, _event=None):
        sel = self.tree.selection()
        if len(sel) != 1:
            self.edit_owner_var.set("")
            self.edit_price_var.set("")
            self.edit_qty_var.set("")
            return
        row = self.row_map.get(sel[0])
        if not row:
            return
        self.edit_owner_var.set(get_owner(row["vendor"]))
        self.edit_price_var.set(str(int(row["price_node"].get("Int", 0))))
        self.edit_qty_var.set(str(self._get_row_qty(row)))

    def _parse_int(self, value):
        if value == "":
            return None
        try:
            return int(value)
        except ValueError:
            return None

    def apply_selected(self):
        selected = self.tree.selection()
        if not selected:
            return

        owner_val = self.edit_owner_var.get().strip()
        price_val = self._parse_int(self.edit_price_var.get().strip())
        qty_val = self._parse_int(self.edit_qty_var.get().strip())

        if self.edit_price_var.get().strip() and price_val is None:
            messagebox.showwarning(self.t["err"], self.t["numbers_only"])
            return
        if self.edit_qty_var.get().strip() and qty_val is None:
            messagebox.showwarning(self.t["err"], self.t["numbers_only"])
            return

        for iid in selected:
            row = self.row_map.get(iid)
            if not row:
                continue
            if owner_val:
                set_owner(row["vendor"], owner_val)
            if price_val is not None:
                row["price_node"]["Int"] = int(price_val)
            if qty_val is not None and row["stock_index"] < len(row["stock_list"]):
                row["stock_list"][row["stock_index"]] = int(qty_val)

            self._refresh_tree_row(iid, row)

    def _parse_tk_intvar(self, var):
        try:
            return int(var.get())
        except (tk.TclError, ValueError):
            return None

    def _bulk_apply_to_iids(self, iids):
        price_on = self.chk_price.get() == 1
        qty_on = self.chk_qty.get() == 1
        bulk_price_val = self._parse_tk_intvar(self.bulk_price) if price_on else None
        bulk_qty_val = self._parse_tk_intvar(self.bulk_qty) if qty_on else None

        if price_on and bulk_price_val is None:
            messagebox.showwarning(self.t["err"], self.t["numbers_only"])
            return
        if qty_on and bulk_qty_val is None:
            messagebox.showwarning(self.t["err"], self.t["numbers_only"])
            return

        for iid in iids:
            row = self.row_map.get(iid)
            if not row:
                continue
            if price_on:
                row["price_node"]["Int"] = bulk_price_val
            if qty_on and row["stock_index"] < len(row["stock_list"]):
                row["stock_list"][row["stock_index"]] = bulk_qty_val

            self._refresh_tree_row(iid, row)

    def bulk_apply_selected(self):
        self._bulk_apply_to_iids(self.tree.selection())

    def bulk_apply_all(self):
        self._bulk_apply_to_iids(self.tree.get_children())

    def on_tree_dblclick(self, event):
        iid = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not iid or col not in ("#1", "#3", "#4"):
            return

        bbox = self.tree.bbox(iid, col)
        if not bbox:
            return
        x, y, w, h = bbox
        old_val = self.tree.set(iid, col)
        editor = tk.Entry(self.tree)
        editor.place(x=x, y=y, width=w, height=h)
        editor.insert(0, old_val)
        editor.focus_set()

        def commit(_event=None):
            val = editor.get().strip()
            row = self.row_map.get(iid)
            if not row:
                editor.destroy()
                return
            if col == "#1":
                if val:
                    set_owner(row["vendor"], val)
            else:
                n = self._parse_int(val)
                if n is None:
                    messagebox.showwarning(self.t["err"], self.t["numbers_only"])
                    editor.destroy()
                    return
                if col == "#3":
                    row["price_node"]["Int"] = int(n)
                elif col == "#4" and row["stock_index"] < len(row["stock_list"]):
                    row["stock_list"][row["stock_index"]] = int(n)

            self._refresh_tree_row(iid, row)
            editor.destroy()

        editor.bind("<Return>", commit)
        editor.bind("<FocusOut>", commit)
        editor.bind("<Escape>", lambda _e: editor.destroy())


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.geometry("1200x800")
    root.minsize(1000, 650)
    root.mainloop()

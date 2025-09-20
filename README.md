# Longvinter Vendor Editor  
𝑴𝒂𝒅𝒆 𝑩𝒚 𝒉𝒊𝒉𝒉𝒉𝒉

A graphical tool to edit **AllPlayerVendors.sav** files for the game **Longvinter**.  
This editor allows you to view and modify vendor data such as **Owner (EOS ID)**, **Item**, **Price**, and **Count**.  
It uses `uesave.exe` internally to convert `.sav` ↔ `.json`.

---

## ✨ Features
- Open and edit `AllPlayerVendors.sav`
- Display vendor items in a table
- Double-click inline editing for **Price** and **Count**
- Side panel:
  - Edit selected rows
  - Bulk edit (selected rows or all rows)
- Multi-language support (**English / Korean toggle**)
- Help dialog with usage instructions
- Save As... support (choose output file and path)
- Resizable UI (table + side panel)

---

## 📦 Requirements
- Python **3.10+** (tested on 3.13)
- Dependencies:
  ```bash
  pip install pillow

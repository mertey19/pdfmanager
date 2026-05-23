# Build PDF Toolkit Pro as a Windows Executable

This project supports PyInstaller builds for a portable Windows `.exe`.

## 1. Install Dependencies

From the project root:

```powershell
git clone https://github.com/mertey19/pdfmanager.git
cd pdfmanager
python -m pip install -r requirements.txt
```

If PyInstaller is not installed yet:

```powershell
python -m pip install pyinstaller
```

## 2. Build Command

For Windows:

```powershell
python -m PyInstaller --noconfirm --clean --windowed --name "PDF Toolkit Pro" --icon "assets\icons\pdf_toolkit_pro.ico" --add-data "data;data" --add-data "assets;assets" app\main.py
```

For macOS/Linux, use `:` instead of `;` in `--add-data`:

```bash
python -m PyInstaller --noconfirm --clean --windowed --name "PDF Toolkit Pro" --icon "assets/icons/pdf_toolkit_pro.ico" --add-data "data:data" --add-data "assets:assets" app/main.py
```

## 3. Output Folder

PyInstaller creates:

```text
dist/
  PDF Toolkit Pro/
    PDF Toolkit Pro.exe
    data/
    assets/
```

Run the app from:

```powershell
.\dist\"PDF Toolkit Pro"\"PDF Toolkit Pro.exe"
```

The executable creates and updates writable files in its local `data/` folder:

- `settings.json`
- `recent_files.json`
- `app.log`

## 4. Common Build Issues

- `customtkinter` not found: reinstall dependencies with `python -m pip install -r requirements.txt`.
- Missing data files: confirm both `--add-data "data;data"` and `--add-data "assets;assets"` are present.
- Antivirus warning: unsigned local executables can be flagged. Build from a trusted environment and sign the executable for distribution.
- Console window appears: keep `--windowed` in the command.
- One-file builds: possible, but a one-folder build is easier for writable `data/` files and support troubleshooting.

## 5. Rebuild Cleanly

```powershell
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
Remove-Item -Force *.spec -ErrorAction SilentlyContinue
python -m PyInstaller --noconfirm --clean --windowed --name "PDF Toolkit Pro" --icon "assets\icons\pdf_toolkit_pro.ico" --add-data "data;data" --add-data "assets;assets" app\main.py
```

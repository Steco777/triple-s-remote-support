#!/usr/bin/env python3
"""Turn the official RustDesk source into Triple S Remote / Triple S Viewer.

usage: brand.py SOURCE_FOLDER remote|viewer

Every edit must find exactly the text it expects. If RustDesk changes that text in
a later version, this stops with an error instead of building something half branded.
Licence: AGPL-3.0, the same as RustDesk.
"""
import json, os, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
SRC, VAR = Path(sys.argv[1]), sys.argv[2]
V = C["variants"][VAR]
SOURCE = os.environ.get("SOURCE_URL") or C["source"]
INCOMING = VAR == "remote"


def edit(path, *pairs):
    f = SRC / path
    s = f.read_bytes().decode("utf-8")
    crlf = "\r\n" in s
    s = s.replace("\r\n", "\n")
    for old, new, count in pairs:
        n = s.count(old)
        if n != count:
            sys.exit(f"STOP {path}: expected {count}x, found {n}x: {old[:70]!r}")
        s = s.replace(old, new)
    f.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    print("edited", path)


# ---- server address and key: compiled in --------------------------------
edit("libs/hbb_common/src/config.rs",
     ('RwLock::new("RustDesk".to_owned())', f'RwLock::new("{V["app"]}".to_owned())', 1),
     ('&["rs-ny.rustdesk.com"]', f'&["{C["host"]}"]', 1),
     ('"OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="', f'"{C["key"]}"', 1))

overwrite = {
    "custom-rendezvous-server": C["host"], "relay-server": C["host"],
    "key": C["key"], "api-server": C["api"],
    "allow-insecure-tls-fallback": "N", "direct-server": "N",
    "allow-auto-update": "N",  # an update would replace this with the official program
}
if not INCOMING:
    # Staff PCs can only be entered after someone there clicks Accept (needed for switching sides).
    overwrite["approve-mode"] = "click"
builtin = {"hide-server-settings": "Y", "hide-network-settings": "Y",
           "hide-proxy-settings": "Y", "hide-powered-by-me": "Y"}
hard = {"conn-type": "incoming"} if INCOMING else {}
rows = lambda d: "".join(f'        ("{k}", "{v}"),\n' for k, v in d.items())
(SRC / "src/triples.rs").write_text(f'''// Triple S build settings. Written by brand.py - do not edit here.
use hbb_common::config;

pub const TITLE: &str = "{V["title"]}";

/// Fixed settings. They win over the settings screen, config files and the command line.
pub fn apply() {{
    *config::APP_NAME.write().unwrap() = "{V["app"]}".to_owned();
    *config::PROD_RENDEZVOUS_SERVER.write().unwrap() = "{C["host"]}".to_owned();
    let mut m = config::OVERWRITE_SETTINGS.write().unwrap();
    for (k, v) in [
{rows(overwrite)}    ] {{
        m.insert(k.to_owned(), v.to_owned());
    }}
    drop(m);
    let mut m = config::BUILTIN_SETTINGS.write().unwrap();
    for (k, v) in [
{rows(builtin)}    ] {{
        m.insert(k.to_owned(), v.to_owned());
    }}
''' + (f'''    drop(m);
    let mut m = config::HARD_SETTINGS.write().unwrap();
    for (k, v) in [
{rows(hard)}    ] {{
        m.insert(k.to_owned(), v.to_owned());
    }}
''' if hard else "") + "}\n", encoding="utf-8")

edit("src/lib.rs", ("mod keyboard;", "mod keyboard;\npub mod triples;", 1))
edit("src/common.rs",
     ("pub fn load_custom_client() {\n",
      "pub fn load_custom_client() {\n    crate::triples::apply();\n}\n\n"
      "#[allow(dead_code)]\nfn load_custom_client_upstream() {\n", 1))
# Renaming the exe must not change the server.
edit("src/platform/windows.rs",
     ("pub fn get_license_from_exe_name() -> ResultType<CustomServer> {\n",
      "pub fn get_license_from_exe_name() -> ResultType<CustomServer> {\n"
      "    if crate::is_custom_client() {\n        bail!(\"server is fixed in this build\");\n    }\n", 1))

# ---- names people see ----------------------------------------------------
edit("src/lang.rs", ("let app_name = crate::get_app_name();",
                     "let app_name = crate::triples::TITLE.to_owned();", 1))
edit("flutter/lib/desktop/widgets/tabbar_widget.dart",
     ('"RustDesk",', f'"{V["title"]}",', 1))
edit("flutter/lib/common.dart",
     ("https://rustdesk.com'", C["website"] + "'", 1),
     ("Color(0xFF0071FF)", "Color(0xFF0484D4)", 1),
     ("Color(0x770071FF)", "Color(0x770484D4)", 1),
     ("Color(0xAA0071FF)", "Color(0xAA0484D4)", 1),
     ("static const Color button = Color(0xFF2C8CFF);", "static const Color button = Color(0xFF0484D4);", 1))
edit("flutter/lib/desktop/pages/install_page.dart",
     ("https://rustdesk.com/privacy.html", C["website"], 2),
     ("label: 'Install {$appName} Printer'", f"label: 'Install {{{V['title']}}} Printer'", 1))
# "Installed apps" list in Windows
edit("src/platform/windows.rs",
     ('/v DisplayName /t REG_SZ /d \\"{app_name}\\"', '/v DisplayName /t REG_SZ /d \\"' + V["title"] + '\\"', 1),
     ('/v Publisher /t REG_SZ /d \\"{app_name}\\"', '/v Publisher /t REG_SZ /d \\"' + C["company"] + '\\"', 1))
edit("flutter/lib/desktop/pages/desktop_setting_page.dart",
     ("launchUrlString('https://rustdesk.com/privacy.html');", f"launchUrlString('{C['website']}');", 1),
     ("launchUrlString('https://rustdesk.com');", f"launchUrlString('{C['website']}');", 1),
     ("translate('Slogan_tip'),",
      f"'{V['title']} by {C['company']}. Based on RustDesk, changed by {C['company']}. "
      f"Licence: AGPL-3.0. Source code: {SOURCE}',", 1))

# ---- file details shown by Windows ---------------------------------------
edit("flutter/windows/runner/Runner.rc",
     ('"CompanyName", "Purslane Tech Pte. Ltd."', f'"CompanyName", "{C["company"]}"', 1),
     ('"FileDescription", "RustDesk Remote Desktop"', f'"FileDescription", "{V["description"]}"', 1),
     ('"ProductName", "RustDesk"', f'"ProductName", "{V["title"]}"', 1),
     ('"OriginalFilename", "rustdesk.exe"', f'"OriginalFilename", "{V["exe"]}"', 1))
for p in ("Cargo.toml", "libs/portable/Cargo.toml"):
    edit(p, ('ProductName = "RustDesk"', f'ProductName = "{V["title"]}"', 1),
         ('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{V["description"]}"', 1),
         ('OriginalFilename = "rustdesk.exe"', f'OriginalFilename = "{V["exe"]}"', 1))
# Separate unpacking folder, so remote.exe and viewer.exe can run on the same PC.
edit("libs/portable/src/main.rs",
     ('const APP_PREFIX: &str = "rustdesk";', f'const APP_PREFIX: &str = "{V["app"].lower()}";', 1))

# ---- logo ----------------------------------------------------------------
A = HERE / "assets"
for dst, src in {
    "res/icon.ico": "icon.ico", "res/tray-icon.ico": "icon.ico",
    "flutter/windows/runner/resources/app_icon.ico": "icon.ico",
    "res/icon.png": "icon-1024.png", "res/32x32.png": "icon-32.png",
    "res/64x64.png": "icon-64.png", "res/128x128.png": "icon-128.png",
    "res/128x128@2x.png": "icon-256.png", "flutter/assets/icon.svg": "icon.svg",
    "flutter/assets/icon.png": "icon-256.png", "flutter/assets/icon.ico": "icon.ico",
    "flutter/assets/logo_light.png": "logo-light.png", "flutter/assets/logo_dark.png": "logo-dark.png",
}.items():
    shutil.copyfile(A / src, SRC / dst)
print(f"done: {V['title']} -> {C['host']}")

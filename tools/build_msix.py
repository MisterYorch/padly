"""Build the Microsoft Store package: dist/Padly.msix (run tools/build_exe.py first).

The Store signs the package itself, so this one is unsigned: upload it in Partner Center.
Needs makeappx.exe (Windows SDK, or the Microsoft.Windows.SDK.BuildTools NuGet package):
    py tools\\build_msix.py C:\\path\\to\\makeappx.exe
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
# one version for the exe and the package (build_exe.py builds on import, so read it as text)
VERSION = re.search(r'^VERSION = "([\d.]+)"', (ROOT / "tools" / "build_exe.py").read_text(encoding="utf-8"), re.M)[1]

# From Partner Center -> Padly -> Product identity
IDENTITY = "Mr.Yorch.Padly"
PUBLISHER = "CN=ABE0C22B-B8DA-478B-8F55-5DDB17C7F99D"
PUBLISHER_NAME = "Mr. Yorch"
PORT = 8765

MANIFEST = f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:desktop2="http://schemas.microsoft.com/appx/manifest/desktop/windows10/2"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap desktop2 rescap">
  <Identity Name="{IDENTITY}" Publisher="{PUBLISHER}" Version="{VERSION}.0" ProcessorArchitecture="x64"/>
  <Properties>
    <DisplayName>Padly</DisplayName>
    <PublisherDisplayName>{PUBLISHER_NAME}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
    <Description>Usa tu teléfono como trackpad y teclado de tu PC por Wi-Fi.</Description>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0"/>
  </Dependencies>
  <Resources>
    <Resource Language="es"/>
  </Resources>
  <Applications>
    <Application Id="Padly" Executable="Padly.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Padly" Description="Tu teléfono como trackpad y teclado de tu PC"
                          BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" ShortName="Padly"/>
      </uap:VisualElements>
    </Application>
  </Applications>
  <Extensions>
    <desktop2:Extension Category="windows.firewallRules">
      <desktop2:FirewallRules Executable="Padly.exe">
        <desktop2:Rule Direction="in" IPProtocol="TCP" LocalPortMin="{PORT}" LocalPortMax="{PORT}" Profile="domainAndPrivate"/>
      </desktop2:FirewallRules>
    </desktop2:Extension>
  </Extensions>
  <Capabilities>
    <Capability Name="privateNetworkClientServer"/>
    <rescap:Capability Name="runFullTrust"/>
  </Capabilities>
</Package>
"""


def square(src, size, out):
    Image.open(src).convert("RGBA").resize((size, size), Image.LANCZOS).save(out)


def wide(src, out, w=310, h=150, logo=110):
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    icon = Image.open(src).convert("RGBA").resize((logo, logo), Image.LANCZOS)
    canvas.alpha_composite(icon, ((w - logo) // 2, (h - logo) // 2))
    canvas.save(out)


def main():
    makeappx = sys.argv[1] if len(sys.argv) > 1 else "makeappx.exe"
    exe = ROOT / "dist" / "Padly.exe"
    if not exe.exists():
        sys.exit("Falta dist/Padly.exe: ejecuta antes tools/build_exe.py")
    stage = ROOT / "build" / "msix"
    shutil.rmtree(stage, ignore_errors=True)
    (stage / "Assets").mkdir(parents=True)
    shutil.copy2(exe, stage / "Padly.exe")
    src = ROOT / "app" / "icon-512.png"
    square(src, 50, stage / "Assets" / "StoreLogo.png")
    square(src, 44, stage / "Assets" / "Square44x44Logo.png")
    square(src, 150, stage / "Assets" / "Square150x150Logo.png")
    wide(src, stage / "Assets" / "Wide310x150Logo.png")
    (stage / "AppxManifest.xml").write_text(MANIFEST, encoding="utf-8")
    out = ROOT / "dist" / "Padly.msix"
    out.unlink(missing_ok=True)
    subprocess.run([makeappx, "pack", "/d", str(stage), "/p", str(out), "/o"], check=True)
    print(f"\nListo: {out}  ({out.stat().st_size / 1e6:.1f} MB) - súbelo en Partner Center")


if __name__ == "__main__":
    main()

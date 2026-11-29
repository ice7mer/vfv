[Setup]
AppName=vfv
AppVersion=1.0
DefaultDirName={autopf}\vfv
DefaultGroupName=vfv
OutputDir=Output
OutputBaseFilename=vfv-setup
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\vfv\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\vfv"; Filename: "{app}\vfv.exe"
Name: "{autodesktop}\vfv"; Filename: "{app}\vfv.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop icon"; GroupDescription: "Additional icons:"; Flags: unchecked

[Run]
Filename: "{app}\vfv.exe"; Description: "Launch vfv"; Flags: nowait postinstall skipifsilent

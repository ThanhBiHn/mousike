; Installer cho Mousike. Can Inno Setup 6.3 tro len.
;
; DUNG goi ISCC thang vao file nay. Chay scripts/dong_goi_installer.py:
; script do loc bo data/ va music/ ra khoi ban dong goi truoc khi goi ISCC.
; data/config.json chua khoa YouTube API va token cua tien ich - dong goi
; nham la phat tan ca hai.

#define TenApp "Mousike"
#define ExeApp "Mousike.exe"
#define MoTa "Trinh phat nhac offline"

#ifndef PhienBan
  #define PhienBan "1.0.0"
#endif
#ifndef ThuMucNguon
  #define ThuMucNguon "..\build\installer-staging"
#endif
#ifndef ThuMucRa
  #define ThuMucRa "..\dist"
#endif
#ifndef FileIcon
  #define FileIcon "..\build\mousike.ico"
#endif

[Setup]
AppId={{93286455-5C11-4009-BC68-E0894E30317F}
AppName={#TenApp}
AppVersion={#PhienBan}
AppVerName={#TenApp} {#PhienBan}
AppPublisher=Viet Hung
AppComments={#MoTa}

; PrivilegesRequired=lowest keo {autopf} ve %LOCALAPPDATA%\Programs, nen khong
; hien UAC. Cai vao Program Files can quyen admin ma app khong loi gi: no ghi
; du lieu vao %APPDATA% chu khong ghi canh exe.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#TenApp}
DefaultGroupName={#TenApp}
DisableProgramGroupPage=yes

OutputDir={#ThuMucRa}
OutputBaseFilename=MousikeSetup
SetupIconFile={#FileIcon}
UninstallDisplayIcon={app}\{#ExeApp}
WizardStyle=modern

Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

; Mousike dang chay thi exe va cac .dll bi khoa, ghi de len se that bai giua
; chung. Restart Manager phat hien va xin phep dong app truoc.
CloseApplications=yes
CloseApplicationsFilter=*.exe,*.dll,*.pyd

[Languages]
; Chi mot ngon ngu: co tu hai tro len la Inno chen them mot hop thoai chon
; ngon ngu truoc khi cai, thua mot buoc bam.
;
; Vietnamese.isl de trong repo chu khong lay tu thu muc cai Inno: no la ban
; dich khong chinh thuc, khong di kem Inno, va may khac dung goi se khong co.
Name: "vi"; MessagesFile: "Vietnamese.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo lối tắt ngoài màn hình nền"; GroupDescription: "Lối tắt:"

[Files]
Source: "{#ThuMucNguon}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#TenApp}"; Filename: "{app}\{#ExeApp}"; Comment: "{#MoTa}"
Name: "{autodesktop}\{#TenApp}"; Filename: "{app}\{#ExeApp}"; Comment: "{#MoTa}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeApp}"; Description: "Mở Mousike ngay"; Flags: nowait postinstall skipifsilent

[Code]
// Go cai dat KHONG duoc dung toi %APPDATA%\Mousike: ca thu vien lan nhac tai
// ve deu nam trong do. Chi noi cho biet no nam dau roi de nguoi dung tu quyet.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ThuMucDuLieu: String;
begin
  // UninstallSilent: go ngam (vi du tu script) thi khong duoc dung mot hop
  // thoai cho nguoi bam - khong ai o do bam ca, va lenh go treo mai.
  if (CurUninstallStep = usPostUninstall) and (not UninstallSilent) then
  begin
    ThuMucDuLieu := ExpandConstant('{userappdata}\{#TenApp}');
    if DirExists(ThuMucDuLieu) then
      MsgBox('Đã gỡ Mousike.'#13#10#13#10
             'Nhạc và thư viện của bạn vẫn còn nguyên ở:'#13#10
             + ThuMucDuLieu + #13#10#13#10
             'Xoá thư mục đó nếu bạn muốn xoá hẳn.',
             mbInformation, MB_OK);
  end;
end;

// Immediate Windows Installer actions. File writes and rollback belong to MSI.
#define UNICODE
#define _UNICODE
#define _WIN32_MSI 500
#include <windows.h>
#include <msi.h>
#include <msiquery.h>
#include <shlobj.h>
#include <tlhelp32.h>
#include <bcrypt.h>
#include <wchar.h>
#include <stdio.h>
#include <wctype.h>
#include "folder.h"
#include "manifest.h"
#define API __declspec(dllexport) UINT __stdcall
#define N 1024
#define BIN L"\\Polaris\\Binaries\\Win64"
#define MOD L"ue4ss\\Mods\\GhostStageShuffle"
#define GAME L"Polaris-Win64-Shipping.exe"
static void get(MSIHANDLE h,LPCWSTR prop,WCHAR *out){
    DWORD len=N;
    if(MsiGetPropertyW(h,prop,out,&len)!=ERROR_SUCCESS) *out=0;
}
static int present(MSIHANDLE h,LPCWSTR prop){
    WCHAR v[N];get(h,prop,v);return *v!=0;
}
static int CALLBACK select_initial(HWND hwnd,UINT msg,LPARAM unused,LPARAM initial){
    (void)unused;
    if(msg==BFFM_INITIALIZED && initial && *(LPCWSTR)initial)
        SendMessageW(hwnd,BFFM_SETSELECTIONW,TRUE,initial);
    return 0;
}
static void browse(HWND owner){
    WCHAR initial[N],path[MAX_PATH];
    GetDlgItemTextW(owner,IDC_FOLDER,initial,N);
    HRESULT hr=CoInitializeEx(NULL,COINIT_APARTMENTTHREADED);
    BROWSEINFOW bi={0};
    bi.hwndOwner=owner;
    bi.lpszTitle=L"选择游戏根目录  /  Select the TEKKEN 8 folder";
    bi.ulFlags=BIF_RETURNONLYFSDIRS|BIF_USENEWUI;
    bi.lpfn=select_initial;
    bi.lParam=(LPARAM)initial;
    PIDLIST_ABSOLUTE id=SHBrowseForFolderW(&bi);
    if(id&&SHGetPathFromIDListW(id,path)) SetDlgItemTextW(owner,IDC_FOLDER,path);
    CoTaskMemFree(id);
    if(SUCCEEDED(hr)) CoUninitialize();
}
static int busy(void){
    HANDLE list=CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS,0);
    if(list==INVALID_HANDLE_VALUE)return 0;
    PROCESSENTRY32W proc={.dwSize=sizeof(proc)};
    int found=0;
    if(Process32FirstW(list,&proc)) do{
        if(!_wcsicmp(proc.szExeFile,GAME)||!_wcsicmp(proc.szExeFile,L"TEKKEN 8.exe")){found=1;break;}
    }while(Process32NextW(list,&proc));
    CloseHandle(list);
    return found;
}
static int matches(LPCWSTR path,const unsigned char *expected){
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,NULL);
    if(f==INVALID_HANDLE_VALUE)return 0;
    BCRYPT_ALG_HANDLE alg=NULL;
    BCRYPT_HASH_HANDLE hash=NULL;
    UCHAR buf[65536],digest[32];
    DWORD n;
    int ok=0;
    if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,NULL,0)<0||
       BCryptCreateHash(alg,&hash,NULL,0,NULL,0,0)<0)goto done;
    for(;;){
        if(!ReadFile(f,buf,sizeof(buf),&n,NULL))goto done;
        if(!n)break;
        if(BCryptHashData(hash,buf,n,0)<0)goto done;
    }
    ok=BCryptFinishHash(hash,digest,32,0)>=0&&!memcmp(digest,expected,32);
done:
    if(hash)BCryptDestroyHash(hash);
    if(alg)BCryptCloseAlgorithmProvider(alg,0);
    CloseHandle(f);
    return ok;
}
static void join(WCHAR *p,LPCWSTR base,LPCWSTR name){swprintf(p,N,L"%ls\\%ls",base,name);}
static int exists(LPCWSTR base,LPCWSTR name){
    WCHAR p[N];join(p,base,name);return GetFileAttributesW(p)!=INVALID_FILE_ATTRIBUTES;
}
static int linked(LPCWSTR path){
    DWORD a=GetFileAttributesW(path);
    return a!=INVALID_FILE_ATTRIBUTES&&(a&FILE_ATTRIBUTE_REPARSE_POINT);
}
static int extras(LPCWSTR bin,LPCWSTR dir,LPCWSTR a,LPCWSTR b){
    WIN32_FIND_DATAW d;
    WCHAR p[N];join(p,bin,dir);wcscat(p,L"\\*");
    HANDLE f=FindFirstFileW(p,&d);
    if(f==INVALID_HANDLE_VALUE)return 0;
    int found=0;
    do{
        if(wcscmp(d.cFileName,L".")&&wcscmp(d.cFileName,L"..")&&
            _wcsicmp(d.cFileName,a)&&_wcsicmp(d.cFileName,b)){found=1;break;}
    }while(FindNextFileW(f,&d));
    FindClose(f);return found;
}
static int disabled(LPCWSTR file){
    FILE *fp=_wfopen(file,L"rb");
    if(!fp)return 0;
    char line[1024],word[128];int value,off=0;
    while(fgets(line,sizeof(line),fp)){
        char *s=line;
        if(!strncmp(line,"\xef\xbb\xbf",3))s+=3;
        if(sscanf(s," %127[^: \t] : %d",word,&value)==2&&!_stricmp(word,"GhostStageShuffle")&&!value){off=1;break;}
    }
    fclose(fp);return off;
}
// Suppress a protected file in THIS transaction only. The cached MSI and its
// registry-keyed components remain intact, so MSI can unregister them normally.
static int keep(MSIHANDLE h,LPCWSTR key){
    MSIHANDLE db=MsiGetActiveDatabase(h),view=0;
    WCHAR sql[160];swprintf(sql,160,L"DELETE FROM `File` WHERE `File` = '%ls'",key);
    int ok=db&&MsiDatabaseOpenViewW(db,sql,&view)==ERROR_SUCCESS&&MsiViewExecute(view,0)==ERROR_SUCCESS;
    if(view){MsiViewClose(view);MsiCloseHandle(view);}
    if(db)MsiCloseHandle(db);
    return ok;
}
#define BADPATH L"请选择包含 Polaris 文件夹的 TEKKEN 8 目录。 / Choose the TEKKEN 8 folder containing Polaris."
#define CONFLICT L"检测到不同版本或已修改的文件，已保留原件。 / Conflicting files were left unchanged."
#define INTERNAL L"无法安全确定安装位置。 / Could not verify the installation path."
static LPCWSTR plan(MSIHANDLE h,int execute,int verify){
    WCHAR root[N],path[N],bin[N],raw[N],remove[N],prior[N];
    int installed=present(h,L"Installed");
    get(h,L"REMOVE",remove);
    int uninstall=!_wcsicmp(remove,L"ALL")||!_wcsicmp(remove,L"Shuffle");
    if(busy())return L"请先退出铁拳 8。 / Close TEKKEN 8 first.";
    get(h,L"GAMEFOLDER",raw);
    get(h,L"PREVIOUSPATH",prior);
    if(installed){
        if(!*prior)return INTERNAL;
        wcscpy(raw,prior);
    }
    DWORD length=GetFullPathNameW(raw,N,root,NULL);
    if(!*raw||!length||length>165||root[1]!=L':'||root[2]!=L'\\')return BADPATH;
    while(length>3&&root[length-1]==L'\\')root[--length]=0;
    if(length<=3)return BADPATH;
    if(execute&&!verify){
        MsiSetPropertyW(h,L"GssRoot",root);
        MsiSetPropertyW(h,L"ARPINSTALLLOCATION",root);
    }
    wcscpy(bin,root);wcscat(bin,BIN);
    LPCWSTR dirs[]={L"Polaris",L"Polaris\\Binaries",L"Polaris\\Binaries\\Win64",
        L"Polaris\\Binaries\\Win64\\ue4ss",L"Polaris\\Binaries\\Win64\\ue4ss\\Mods",
        L"Polaris\\Binaries\\Win64\\" MOD,L"Polaris\\Binaries\\Win64\\" MOD L"\\Scripts"};
    for(unsigned i=0;i<ARRAYSIZE(dirs);++i){
        join(path,root,dirs[i]);if(linked(path))return INTERNAL;
    }
    if(!uninstall&&!verify){
        join(path,bin,GAME);
        if(!exists(bin,GAME))return BADPATH;
        if(linked(path)||!matches(path,gameHash))
            return L"游戏版本不匹配，仅支持 Steam " GSS_BUILD L"。 / Unsupported TEKKEN 8 build.";
    }
    int state[ARRAYSIZE(files)],shared=extras(bin,L"ue4ss\\Mods",L"GhostStageShuffle",L"mods.txt");
    for(unsigned i=0;i<ARRAYSIZE(files);++i){
        join(path,bin,files[i].path);
        state[i]=linked(path)?-1:!exists(bin,files[i].path)?0:matches(path,files[i].sha)?1:-1;
        if(state[i]<0)shared=1;
    }
    int own=installed?present(h,L"PREVIOUSLOADER"):!(state[PROXY]==1&&state[RUNTIME]==1);
    if(verify)own=present(h,L"GssLoader");
    LPCWSTR incompatible[]={L"override.txt",L"UE4SS.dll",L"version.dll",L"winmm.dll",L"ue4ss\\override.txt"};
    for(unsigned i=0;i<ARRAYSIZE(incompatible);++i)if(exists(bin,incompatible[i])){
        if(!uninstall)return CONFLICT;
        shared=1;
    }
    if(uninstall){
        if(exists(bin,L"ue4ss\\CustomGameConfigs")||exists(bin,L"ue4ss\\UE4SS_Signatures")||
           exists(bin,L"ue4ss\\UE4SS_SDK_Backends"))shared=1;
        for(unsigned i=0;i<ARRAYSIZE(files);++i){
            if((state[i]<0||(files[i].loader&&(shared||!own)))&&!keep(h,files[i].key))return INTERNAL;
        }
        return NULL;
    }
    if(!installed&&!verify){
        int same=state[PROXY]==1&&state[RUNTIME]==1&&state[SETTINGS]!=0;
        for(unsigned i=0;i<ARRAYSIZE(files);i++)
            if(!files[i].loader&&state[i]!=1)same=0;
        if(same)return L"已安装相同版本，无需重复安装。 / This version of Ghost Stage Shuffle is already installed.";
        if(exists(bin,L"ue4ss\\GhostStageShuffle.install")||extras(bin,MOD,L"",L""))
            return L"已有同名插件。请先用原方式卸载，再使用 MSI。 / Remove the existing Ghost Stage Shuffle installation first.";
        if(own&&(state[PROXY]||extras(bin,L"ue4ss",L"UE4SS.log",L"Mods")||
           extras(bin,L"ue4ss\\Mods",L"",L"")||exists(bin,L"Mods")))return CONFLICT;
    }
    if(!own&&(state[PROXY]!=1||state[RUNTIME]!=1||!state[SETTINGS]))return CONFLICT;
    join(path,bin,L"ue4ss\\Mods\\mods.txt");
    if(linked(path)||disabled(path))return L"mods.txt 已禁用 GhostStageShuffle。 / GhostStageShuffle is disabled in mods.txt.";
    if(execute&&!verify)MsiSetPropertyW(h,L"GssLoader",own?L"1":L"");
    for(unsigned i=0;i<ARRAYSIZE(files);++i){
        if(files[i].loader&&!own)continue;
        if(state[i]<0){
            if(installed&&(i==SETTINGS||i==MODLIST)){
                if(execute&&!verify&&!keep(h,files[i].key))return INTERNAL;
                continue;
            }
            return CONFLICT;
        }
        if(verify&&!state[i])return L"安装文件不完整。 / Missing installed file.";
    }
    return NULL;
}
// Keep one source of truth while editing. Only commit the visible path on Install.
typedef struct {MSIHANDLE session; HFONT title; int error;} FolderDialog;
static int folder_text(HWND dlg,WCHAR *path){
    int len=GetDlgItemTextW(dlg,IDC_FOLDER,path,N);
    while(len>0&&iswspace(path[len-1]))path[--len]=0;
    int start=0;
    while(start<len&&iswspace(path[start]))++start;
    if(start)memmove(path,path+start,(len-start+1)*sizeof(WCHAR));
    return len>start;
}
static void edited(HWND dlg,FolderDialog *state){
    WCHAR path[N];
    int ready=folder_text(dlg,path);
    EnableWindow(GetDlgItem(dlg,IDOK),ready);
    state->error=0;
    SetDlgItemTextW(dlg,IDC_STATUS,ready?
        L"内含 UE4SS 4.0.0。更换幽灵时随机换场，再战保留场地。\r\nIncludes UE4SS 4.0.0. New ghosts shuffle stages. Rematches keep the stage.":
        L"请选择包含 TEKKEN 8.exe 的文件夹。\r\nChoose the folder containing TEKKEN 8.exe.");
}
static INT_PTR CALLBACK folder_proc(HWND dlg,UINT msg,WPARAM wp,LPARAM lp){
    FolderDialog *s=(FolderDialog *)GetWindowLongPtrW(dlg,DWLP_USER);
    WCHAR path[N];
    if(msg==WM_INITDIALOG){
        s=(FolderDialog *)lp;
        SetWindowLongPtrW(dlg,DWLP_USER,lp);
        LOGFONTW font={0};
        if(GetObjectW((HFONT)SendMessageW(dlg,WM_GETFONT,0,0),sizeof(font),&font)){
            font.lfHeight=MulDiv(font.lfHeight,16,9);
            font.lfWeight=FW_BOLD;
            wcscpy(font.lfFaceName,L"Segoe UI");
            s->title=CreateFontIndirectW(&font);
            if(s->title)SendDlgItemMessageW(dlg,IDC_BRAND,WM_SETFONT,(WPARAM)s->title,TRUE);
        }
        SetDlgItemTextW(dlg,IDC_VERSION,L"TEKKEN 8    /    SUPER GHOST BATTLE    |    " GSS_VERSION L"    |    Steam " GSS_BUILD);
        SendDlgItemMessageW(dlg,IDC_FOLDER,EM_SETLIMITTEXT,N-1,0);
        get(s->session,L"GAMEFOLDER",path);
        SetDlgItemTextW(dlg,IDC_FOLDER,path);
        edited(dlg,s);
        SetFocus(GetDlgItem(dlg,*path?IDOK:IDC_FOLDER));
        return FALSE;
    }
    if(!s)return FALSE;
    if(msg==WM_CTLCOLORSTATIC){
        int id=GetDlgCtrlID((HWND)lp);
        if(id==IDC_LABEL||id==IDC_BRAND||id==IDC_STATUS){
            SetTextColor((HDC)wp,id==IDC_LABEL?RGB(0,94,86):id==IDC_STATUS&&s->error?RGB(160,39,24):RGB(20,40,60));
            SetBkMode((HDC)wp,TRANSPARENT);
            return (INT_PTR)GetSysColorBrush(COLOR_3DFACE);
        }
    }
    if(msg==WM_CLOSE){EndDialog(dlg,IDCANCEL);return TRUE;}
    if(msg!=WM_COMMAND)return FALSE;
    switch(LOWORD(wp)){
    case IDC_FOLDER:
        if(HIWORD(wp)==EN_CHANGE)edited(dlg,s);
        return TRUE;
    case IDC_BROWSE:
        browse(dlg);
        return TRUE;
    case IDCANCEL:
        EndDialog(dlg,IDCANCEL);
        return TRUE;
    case IDOK:{
        if(!folder_text(dlg,path))return TRUE;
        LPCWSTR err=MsiSetPropertyW(s->session,L"GAMEFOLDER",path)==ERROR_SUCCESS?plan(s->session,0,0):INTERNAL;
        if(err){
            s->error=1;
            SetDlgItemTextW(dlg,IDC_STATUS,err);
        }else EndDialog(dlg,IDOK);
        return TRUE;
    }
    }
    return FALSE;
}
API ChooseGame(MSIHANDLE h){
    FolderDialog s={.session=h};
    HMODULE module;
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           (LPCWSTR)&folder_proc,&module))return ERROR_INSTALL_FAILURE;
    INT_PTR result=DialogBoxParamW(module,MAKEINTRESOURCEW(IDD_FOLDER),NULL,folder_proc,(LPARAM)&s);
    if(s.title)DeleteObject(s.title);
    return result==IDOK?ERROR_SUCCESS:result==IDCANCEL?ERROR_INSTALL_USEREXIT:ERROR_INSTALL_FAILURE;
}
static UINT fail(MSIHANDLE h,LPCWSTR err){
    if(!err)return ERROR_SUCCESS;
    MSIHANDLE rec=MsiCreateRecord(0);
    MsiRecordSetStringW(rec,0,err);
    MsiProcessMessage(h,INSTALLMESSAGE_ERROR,rec);
    MsiCloseHandle(rec);
    return ERROR_INSTALL_FAILURE;
}
API PrepareGame(MSIHANDLE h){return fail(h,plan(h,1,0));}
API VerifyGame(MSIHANDLE h){return fail(h,plan(h,1,1));}
